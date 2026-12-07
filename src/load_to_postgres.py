from pathlib import Path
import os
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

# 1. Identifiants depuis .env
load_dotenv()
USER = os.getenv("POSTGRES_USER")
PASSWORD = os.getenv("POSTGRES_PASSWORD")
HOST = os.getenv("POSTGRES_HOST")
PORT = os.getenv("POSTGRES_PORT")
DB = os.getenv("POSTGRES_DB")

# 2. Connexion SQLAlchemy vers PostgreSQL
url = f"postgresql+psycopg2://{USER}:{PASSWORD}@{HOST}:{PORT}/{DB}"
engine = create_engine(url)

PROCESSED_DIR = Path("data/processed")

# 3. Renommage des colonnes en snake_case (noms propres pour le SQL)
renommages = {
    "fact_ventes": {
        "Invoice": "facture", "StockCode": "code_produit", "Customer ID": "id_client",
        "Date": "date", "Country": "pays", "Quantity": "quantite",
        "Price": "prix", "Montant": "montant",
    },
    "dim_produit": {"StockCode": "code_produit", "Description": "description"},
    "dim_client": {"Customer ID": "id_client", "Country": "pays"},
    "dim_pays": {"Country": "pays"},
    "dim_date": {
        "Date": "date", "Annee": "annee", "Mois": "mois",

        "NomMois": "nom_mois", "Trimestre": "trimestre", "JourSemaine": "jour_semaine",
    },
}

# 4. Charger chaque table dans PostgreSQL
for table, mapping in renommages.items():
    df = pd.read_parquet(PROCESSED_DIR / f"{table}.parquet").rename(columns=mapping)
    # Dans la table de faits, l'id client devient un entier (nullable) pour des jointures propres
    if table == "fact_ventes":
        df["id_client"] = df["id_client"].astype("Int64")
    print(f"Chargement de {table} ({len(df):,} lignes)...")
    df.to_sql(table, engine, if_exists="replace", index=False,
              chunksize=5000, method="multi")
    print(f"  -> {table} charge.")

# 5. Verification : compter les lignes dans PostgreSQL
print("\n--- VERIFICATION DANS POSTGRESQL ---")
with engine.connect() as conn:
    for table in renommages:
        n = conn.execute(text(f"SELECT COUNT(*) FROM {table}")).scalar()
        print(f"{table} : {n:,} lignes")

print("\nEntrepot PostgreSQL charge avec succes !")