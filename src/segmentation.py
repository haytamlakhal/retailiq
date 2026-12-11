import os
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans

# 1. CONNEXION
load_dotenv()
url = (f"postgresql+psycopg2://{os.getenv('POSTGRES_USER')}:{os.getenv('POSTGRES_PASSWORD')}"
       f"@{os.getenv('POSTGRES_HOST')}:{os.getenv('POSTGRES_PORT')}/{os.getenv('POSTGRES_DB')}")
engine = create_engine(url)

# 2. CALCUL RFM par client (agregation en SQL)
sql = """
    SELECT id_client,
           MAX("date") AS derniere_achat,
           COUNT(DISTINCT facture) AS frequence,
           SUM(montant) AS montant
    FROM fact_ventes
    WHERE id_client IS NOT NULL
    GROUP BY id_client
"""
rfm = pd.read_sql(sql, engine)
rfm["derniere_achat"] = pd.to_datetime(rfm["derniere_achat"])

# Recence = nombre de jours depuis le dernier achat
date_ref = rfm["derniere_achat"].max() + pd.Timedelta(days=1)
rfm["recence"] = (date_ref - rfm["derniere_achat"]).dt.days
print(f"Nombre de clients analyses : {len(rfm):,}")

# 3. STANDARDISATION (indispensable pour K-means)

features = ["recence", "frequence", "montant"]
X = StandardScaler().fit_transform(rfm[features])

# 4. K-MEANS : 4 segments
kmeans = KMeans(n_clusters=4, random_state=42, n_init=10)
rfm["segment"] = kmeans.fit_predict(X)

# 5. PROFIL de chaque segment (moyennes RFM)
profil = rfm.groupby("segment").agg(
    nb_clients=("id_client", "size"),
    recence_moy=("recence", "mean"),
    frequence_moy=("frequence", "mean"),
    montant_moy=("montant", "mean"),
).round(1)
print("\n--- PROFIL DES SEGMENTS ---")
print(profil)

# 6. SAUVEGARDE dans PostgreSQL
rfm_out = rfm[["id_client", "recence", "frequence", "montant", "segment"]]
rfm_out.to_sql("segment_client", engine, if_exists="replace", index=False)
print("\nTable 'segment_client' enregistree dans PostgreSQL.")