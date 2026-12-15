import os
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()

# Source : base locale (Docker)
url_local = (f"postgresql+psycopg2://{os.getenv('POSTGRES_USER')}:{os.getenv('POSTGRES_PASSWORD')}"
             f"@{os.getenv('POSTGRES_HOST')}:{os.getenv('POSTGRES_PORT')}/{os.getenv('POSTGRES_DB')}")
engine_local = create_engine(url_local)

# Destination : Neon (on force le driver psycopg2, celui qui est installe)
neon_url = os.getenv("NEON_DATABASE_URL")
neon_url = "postgresql+psycopg2://" + neon_url.split("://", 1)[1]
engine_neon = create_engine(neon_url)

tables = ["dim_produit", "dim_client", "dim_pays", "dim_date", "segment_client", "fact_ventes"]

for table in tables:
    print(f"Lecture de {table} (base locale)...")
    df = pd.read_sql(f"SELECT * FROM {table}", engine_local)
    print(f"  {len(df):,} lignes -> envoi vers Neon...")
    df.to_sql(table, engine_neon, if_exists="replace", index=False,
              chunksize=5000, method="multi")
    print(f"  -> {table} copiee.")

print("\n--- VERIFICATION DANS NEON ---")
with engine_neon.connect() as conn:
    for table in tables:
        n = conn.execute(text(f"SELECT COUNT(*) FROM {table}")).scalar()
        print(f"{table} : {n:,} lignes")

print("\nMigration vers Neon terminee !")