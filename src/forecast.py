import os
from pathlib import Path
import numpy as np
import pandas as pd
import joblib
from dotenv import load_dotenv
from sqlalchemy import create_engine
from xgboost import XGBRegressor
from sklearn.metrics import mean_absolute_percentage_error, mean_absolute_error

# 1. CONNEXION + serie hebdomadaire du CA depuis PostgreSQL
load_dotenv()
url = (f"postgresql+psycopg2://{os.getenv('POSTGRES_USER')}:{os.getenv('POSTGRES_PASSWORD')}"
       f"@{os.getenv('POSTGRES_HOST')}:{os.getenv('POSTGRES_PORT')}/{os.getenv('POSTGRES_DB')}")
engine = create_engine(url)

sql = """
    SELECT date_trunc('week', "date")::date AS semaine, SUM(montant) AS ca
    FROM fact_ventes
    GROUP BY 1
    ORDER BY 1
"""
serie = pd.read_sql(sql, engine)
serie["semaine"] = pd.to_datetime(serie["semaine"])

# On retire la 1ere et la derniere semaine (partielles -> fausseraient la tendance)
serie = serie.iloc[1:-1].reset_index(drop=True)
print(f"Nombre de semaines analysees : {len(serie)}")

# 2. FEATURES
s = serie.copy()
s["mois"] = s["semaine"].dt.month

s["semaine_annee"] = s["semaine"].dt.isocalendar().week.astype(int)
s["tendance"] = np.arange(len(s))            # index temporel (croissance)
s["ca_lag1"] = s["ca"].shift(1)              # CA de la semaine precedente
s["ca_lag2"] = s["ca"].shift(2)
s["ca_lag4"] = s["ca"].shift(4)              # CA d'il y a 4 semaines
s["ca_roll4"] = s["ca"].shift(1).rolling(4).mean()  # moyenne mobile 4 semaines
s = s.dropna().reset_index(drop=True)        # on enleve le debut (lags manquants)

features = ["mois", "semaine_annee", "tendance", "ca_lag1", "ca_lag2", "ca_lag4", "ca_roll4"]
X, y = s[features], s["ca"]

# 3. SPLIT TEMPOREL : les 12 dernieres semaines servent de test
n_test = 12
X_train, X_test = X.iloc[:-n_test], X.iloc[-n_test:]
y_train, y_test = y.iloc[:-n_test], y.iloc[-n_test:]

# 4. ENTRAINEMENT
model = XGBRegressor(n_estimators=200, max_depth=3, learning_rate=0.05,
                     subsample=0.9, colsample_bytree=0.9, random_state=42)
model.fit(X_train, y_train)

# 5. EVALUATION sur les 12 semaines de test
pred = model.predict(X_test)
mape = mean_absolute_percentage_error(y_test, pred) * 100
mae = mean_absolute_error(y_test, pred)
print(f"\n--- PERFORMANCE DU MODELE ---")
print(f"MAPE (erreur moyenne %) sur 12 semaines : {mape:.2f}%")
print(f"MAE  (erreur moyenne en GBP)            : {mae:,.0f} GBP")

# 6. SAUVEGARDE du modele + des previsions (pour le dashboard)
Path("models").mkdir(exist_ok=True)
joblib.dump(model, "models/forecast_xgb.pkl")


resultats = s.iloc[-n_test:][["semaine", "ca"]].copy()
resultats["prevision"] = pred
resultats.to_parquet("data/processed/prevision_test.parquet", index=False)
print("\nModele enregistre dans models/ et previsions dans data/processed/")