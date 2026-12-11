import os
import sys
import json
from pathlib import Path
import pandas as pd
from fastapi import FastAPI
from pydantic import BaseModel
from dotenv import load_dotenv
from sqlalchemy import create_engine

SRC = Path(__file__).resolve().parent
ROOT = SRC.parent
load_dotenv(ROOT / ".env")
sys.path.insert(0, str(SRC))
from assistant import question_vers_sql, est_sans_danger

url = (f"postgresql+psycopg2://{os.getenv('POSTGRES_USER')}:{os.getenv('POSTGRES_PASSWORD')}"
       f"@{os.getenv('POSTGRES_HOST')}:{os.getenv('POSTGRES_PORT')}/{os.getenv('POSTGRES_DB')}")
engine = create_engine(url)

app = FastAPI(title="RetailIQ API", description="Backend BI + IA de la plateforme RetailIQ")

def vers_json(df):
    return json.loads(df.to_json(orient="records"))

@app.get("/")
def accueil():
    return {"message": "API RetailIQ operationnelle"}

@app.get("/kpis")
def kpis():
    df = pd.read_sql("""
        SELECT SUM(montant) AS ca_total,
               COUNT(DISTINCT facture) AS nb_commandes,
               COUNT(DISTINCT id_client) AS nb_clients
        FROM fact_ventes
    """, engine)
    r = df.iloc[0]
    return {"chiffre_affaires": round(float(r["ca_total"]), 2),
            "nb_commandes": int(r["nb_commandes"]),
            "nb_clients": int(r["nb_clients"])}

@app.get("/ventes-mensuelles")
def ventes_mensuelles():
    df = pd.read_sql("""
        SELECT date_trunc('month', "date") AS mois, SUM(montant) AS ca
        FROM fact_ventes GROUP BY 1 ORDER BY 1
    """, engine)
    df["mois"] = df["mois"].astype(str)
    return vers_json(df)

@app.get("/top-produits")
def top_produits():
    df = pd.read_sql("""
        SELECT p.description, SUM(f.montant) AS ca
        FROM fact_ventes f
        JOIN dim_produit p ON f.code_produit = p.code_produit
        GROUP BY p.description ORDER BY ca DESC LIMIT 10
    """, engine)
    return vers_json(df)

@app.get("/top-pays")
def top_pays():
    df = pd.read_sql("""
        SELECT pays, SUM(montant) AS ca
        FROM fact_ventes GROUP BY pays ORDER BY ca DESC LIMIT 10
    """, engine)
    return vers_json(df)

@app.get("/prevision")
def prevision():
    df = pd.read_parquet(ROOT / "data/processed/prevision_test.parquet")
    df["semaine"] = df["semaine"].astype(str)
    return vers_json(df)

@app.get("/segments")
def segments():
    df = pd.read_sql("SELECT * FROM segment_client", engine)
    profil = df.groupby("segment").agg(
        nb_clients=("id_client", "size"),
        recence_moy=("recence", "mean"),
        frequence_moy=("frequence", "mean"),
        montant_moy=("montant", "mean"),
    ).round(1).reset_index()
    return vers_json(profil)

class Question(BaseModel):
    texte: str

@app.post("/assistant")
def assistant(q: Question):
    try:
        sql = question_vers_sql(q.texte)
        if not est_sans_danger(sql):
            return {"sql": sql, "erreur": "Requete refusee pour raison de securite."}
        df = pd.read_sql(sql, engine)
        return {"sql": sql, "resultat": vers_json(df)}
    except Exception as e:
        return {"erreur": f"{type(e).__name__}: {e}"}