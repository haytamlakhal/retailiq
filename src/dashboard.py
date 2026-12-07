import os
import pandas as pd
import streamlit as st
import plotly.express as px
from dotenv import load_dotenv
from sqlalchemy import create_engine

# --- Configuration de la page ---
st.set_page_config(page_title="RetailIQ", page_icon="📊", layout="wide")

# --- Connexion a PostgreSQL ---
load_dotenv()

@st.cache_resource
def get_engine():
    url = (f"postgresql+psycopg2://{os.getenv('POSTGRES_USER')}:{os.getenv('POSTGRES_PASSWORD')}"
           f"@{os.getenv('POSTGRES_HOST')}:{os.getenv('POSTGRES_PORT')}/{os.getenv('POSTGRES_DB')}")
    return create_engine(url)

engine = get_engine()

@st.cache_data
def run_query(sql):
    return pd.read_sql(sql, engine)

# --- Titre ---
st.title("📊 RetailIQ — Tableau de bord des ventes")
st.caption("Donnees : Online Retail II — entrepot PostgreSQL (schema en etoile)")

# --- KPIs ---
kpi = run_query("""
    SELECT SUM(montant) AS ca_total,
           COUNT(DISTINCT facture) AS nb_commandes,
           COUNT(DISTINCT id_client) AS nb_clients
    FROM fact_ventes
""").iloc[0]

ca_total = float(kpi["ca_total"])
nb_commandes = int(kpi["nb_commandes"])
nb_clients = int(kpi["nb_clients"])
panier_moyen = ca_total / nb_commandes

c1, c2, c3, c4 = st.columns(4)
c1.metric("Chiffre d'affaires", f"{ca_total:,.0f} £")
c2.metric("Commandes", f"{nb_commandes:,}")
c3.metric("Clients", f"{nb_clients:,}")
c4.metric("Panier moyen", f"{panier_moyen:,.2f} £")

st.divider()

# --- CA par mois ---
ca_mois = run_query("""
    SELECT date_trunc('month', "date") AS mois, SUM(montant) AS ca
    FROM fact_ventes
    GROUP BY 1
    ORDER BY 1
""")
fig_mois = px.line(ca_mois, x="mois", y="ca", markers=True,
                   title="Chiffre d'affaires par mois",
                   labels={"mois": "Mois", "ca": "CA (£)"})
st.plotly_chart(fig_mois, use_container_width=True)

# --- Top produits et top pays ---
col_g, col_d = st.columns(2)

top_produits = run_query("""
    SELECT p.description, SUM(f.montant) AS ca
    FROM fact_ventes f
    JOIN dim_produit p ON f.code_produit = p.code_produit
    GROUP BY p.description
    ORDER BY ca DESC
    LIMIT 10
""")
fig_prod = px.bar(top_produits.sort_values("ca"), x="ca", y="description",
                  orientation="h", title="Top 10 produits (CA)",
                  labels={"ca": "CA (£)", "description": ""})
col_g.plotly_chart(fig_prod, use_container_width=True)

top_pays = run_query("""
    SELECT pays, SUM(montant) AS ca
    FROM fact_ventes
    GROUP BY pays
    ORDER BY ca DESC
    LIMIT 10
""")
fig_pays = px.bar(top_pays.sort_values("ca"), x="ca", y="pays",
                  orientation="h", title="Top 10 pays (CA)",
                  labels={"ca": "CA (£)", "pays": ""})
col_d.plotly_chart(fig_pays, use_container_width=True)
# --- Prevision des ventes (XGBoost) ---
st.divider()
st.subheader("Prevision des ventes (XGBoost)")

prev = pd.read_parquet("data/processed/prevision_test.parquet")
mape = (abs(prev["ca"] - prev["prevision"]) / prev["ca"]).mean() * 100

st.metric("MAPE sur les 12 dernieres semaines", f"{mape:.1f}%")

prev_plot = prev.rename(columns={"ca": "Reel", "prevision": "Prevu"})
fig_prev = px.line(prev_plot, x="semaine", y=["Reel", "Prevu"], markers=True,
                   title="Ventes hebdomadaires : reel vs prevu",
                   labels={"semaine": "Semaine", "value": "CA (£)", "variable": ""})
st.plotly_chart(fig_prev, use_container_width=True)