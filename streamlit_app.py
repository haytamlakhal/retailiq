# =====================================================================
#  RetailIQ - Application Streamlit (version deployable / cloud)
#  Se connecte directement a Neon (PostgreSQL cloud) + Groq (IA).
#  Config lue depuis st.secrets (en ligne) ou .env (en local).
# =====================================================================

import os
import re
import pandas as pd
import streamlit as st
import plotly.express as px
from dotenv import load_dotenv
from sqlalchemy import create_engine
from openai import OpenAI

load_dotenv()  # charge .env en local ; sans effet en ligne

st.set_page_config(page_title="RetailIQ", page_icon="📊", layout="wide")


# ---------------------------------------------------------------------
# 1) Configuration : secrets du cloud OU variables .env en local
# ---------------------------------------------------------------------
def secret(cle, defaut=None):
    """Recupere une cle de config : st.secrets (cloud) sinon .env (local)."""
    try:
        if cle in st.secrets:
            return st.secrets[cle]
    except Exception:
        pass
    return os.getenv(cle, defaut)


# ---------------------------------------------------------------------
# 2) Connexion a la base Neon (PostgreSQL dans le cloud)
# ---------------------------------------------------------------------
@st.cache_resource
def get_engine():
    url = secret("NEON_DATABASE_URL")
    # Force le pilote psycopg2 quel que soit le prefixe fourni par Neon
    url = "postgresql+psycopg2://" + url.split("://", 1)[1]
    return create_engine(url, pool_pre_ping=True)


@st.cache_data(ttl=600)
def q(sql):
    """Execute une requete SQL -> DataFrame (resultat en cache 10 min)."""
    return pd.read_sql(sql, get_engine())


# ---------------------------------------------------------------------
# 3) Assistant IA (Groq, compatible avec le SDK OpenAI)
# ---------------------------------------------------------------------
MODELE = "openai/gpt-oss-120b"

SCHEMA = """
Tables PostgreSQL disponibles :
- fact_ventes(facture, code_produit, id_client, date, pays, quantite, prix, montant)
- dim_produit(code_produit, description)
- dim_client(id_client, pays)
- dim_pays(pays)
- dim_date(date, annee, mois, nom_mois, trimestre, jour_semaine)
- segment_client(id_client, recence, frequence, montant, segment)

Notes :
- montant = chiffre d'affaires d'une ligne (quantite * prix).
- date est de type timestamp.
- Joindre un produit : fact_ventes.code_produit = dim_produit.code_produit.
- Joindre un client : fact_ventes.id_client = dim_client.id_client.
- Pour les analyses par client, exclure les ventes anonymes : WHERE id_client IS NOT NULL.
- Les noms de pays (colonne 'pays') sont en anglais : 'United Kingdom', 'France', 'Germany', 'EIRE' (Irlande), 'Netherlands', etc. Ne jamais utiliser de nom francais.
"""

SYSTEM_PROMPT = f"""Tu es un expert SQL PostgreSQL. A partir du schema et de la question, ecris UNE seule requete SELECT qui y repond.
{SCHEMA}
Regles :
- Reponds UNIQUEMENT avec la requete SQL, sans explication ni balises markdown.
- Uniquement des SELECT (jamais INSERT/UPDATE/DELETE/DROP).
- Ajoute LIMIT 20 sauf si une agregation donne deja peu de lignes.
"""


@st.cache_resource
def get_groq():
    return OpenAI(api_key=secret("GROQ_API_KEY"),
                  base_url="https://api.groq.com/openai/v1")


def question_vers_sql(question):
    reponse = get_groq().chat.completions.create(
        model=MODELE,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": question},
        ],
        temperature=0,
    )
    sql = reponse.choices[0].message.content.strip()
    sql = re.sub(r"^```sql|^```|```$", "", sql, flags=re.MULTILINE).strip()
    return sql


def est_sans_danger(sql):
    sql_bas = sql.lower().strip()
    interdits = ["insert", "update", "delete", "drop", "alter", "truncate", "create", "grant"]
    return sql_bas.startswith("select") and not any(mot in sql_bas for mot in interdits)


# ---------------------------------------------------------------------
# 4) Style visuel
# ---------------------------------------------------------------------
st.markdown("""
<style>
#MainMenu, footer {visibility: hidden;}
.bloc-titre {font-size: 1.25rem; font-weight: 700; color: #1e293b; margin: 1.2rem 0 0.4rem;}
.entete {background: linear-gradient(135deg, #4F46E5 0%, #7C3AED 100%);
         padding: 1.6rem 2rem; border-radius: 16px; color: white; margin-bottom: 1.2rem;}
.entete h1 {margin: 0; font-size: 1.8rem;}
.entete p {margin: 0.3rem 0 0; opacity: 0.9;}
.kpi {background: linear-gradient(135deg, #4F46E5 0%, #7C3AED 100%);
      padding: 1.3rem 1.5rem; border-radius: 14px; color: white;
      box-shadow: 0 6px 18px rgba(79,70,229,0.25);}
.kpi .t {font-size: 0.9rem; opacity: 0.9;}
.kpi .v {font-size: 1.7rem; font-weight: 800; margin-top: 0.3rem;}
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------------
# 5) Authentification
# ---------------------------------------------------------------------
def page_connexion():
    st.markdown("<div class='entete'><h1>🔐 RetailIQ</h1><p>Connexion requise</p></div>",
                unsafe_allow_html=True)
    u = st.text_input("Utilisateur")
    p = st.text_input("Mot de passe", type="password")
    if st.button("Se connecter", type="primary"):
        if u == secret("APP_USER") and p == secret("APP_PASSWORD"):
            st.session_state["connecte"] = True
            st.session_state["utilisateur"] = u
            st.rerun()
        else:
            st.error("Identifiants incorrects.")


if not st.session_state.get("connecte"):
    page_connexion()
    st.stop()

with st.sidebar:
    st.success(f"Connecte : {st.session_state.get('utilisateur', '')}")
    if st.button("Se deconnecter"):
        st.session_state.clear()
        st.rerun()


# ---------------------------------------------------------------------
# 6) En-tete
# ---------------------------------------------------------------------
st.markdown("""
<div class="entete">
  <h1>📊 RetailIQ — Plateforme decisionnelle e-commerce</h1>
  <p>BI · Prevision des ventes · Segmentation client · Assistant IA</p>
</div>
""", unsafe_allow_html=True)


def fr(x):
    """Formate un nombre avec un espace comme separateur de milliers."""
    return f"{float(x):,.0f}".replace(",", " ")


# ---------------------------------------------------------------------
# 7) KPIs
# ---------------------------------------------------------------------
k = q("""
    SELECT SUM(montant) AS ca_total,
           COUNT(DISTINCT facture) AS nb_commandes,
           COUNT(DISTINCT id_client) AS nb_clients
    FROM fact_ventes
""").iloc[0]

c1, c2, c3 = st.columns(3)
c1.markdown(f"<div class='kpi'><div class='t'>Chiffre d'affaires</div><div class='v'>{fr(k['ca_total'])} £</div></div>", unsafe_allow_html=True)
c2.markdown(f"<div class='kpi'><div class='t'>Commandes</div><div class='v'>{fr(k['nb_commandes'])}</div></div>", unsafe_allow_html=True)
c3.markdown(f"<div class='kpi'><div class='t'>Clients</div><div class='v'>{fr(k['nb_clients'])}</div></div>", unsafe_allow_html=True)


# ---------------------------------------------------------------------
# 8) Ventes mensuelles
# ---------------------------------------------------------------------
st.markdown("<div class='bloc-titre'>📈 Evolution du chiffre d'affaires</div>", unsafe_allow_html=True)
dfm = q('SELECT date_trunc(\'month\', "date") AS mois, SUM(montant) AS ca FROM fact_ventes GROUP BY 1 ORDER BY 1')
dfm["mois"] = dfm["mois"].astype(str).str.slice(0, 7)
fig = px.area(dfm, x="mois", y="ca", markers=True)
fig.update_traces(line_color="#4F46E5", fillcolor="rgba(79,70,229,0.15)")
fig.update_layout(height=320, margin=dict(l=0, r=0, t=10, b=0), xaxis_title="", yaxis_title="CA (£)")
st.plotly_chart(fig, use_container_width=True)


# ---------------------------------------------------------------------
# 9) Top produits & Top pays
# ---------------------------------------------------------------------
col_g, col_d = st.columns(2)

with col_g:
    st.markdown("<div class='bloc-titre'>🏆 Top 10 produits</div>", unsafe_allow_html=True)
    dtp = q("""
        SELECT p.description, SUM(f.montant) AS ca
        FROM fact_ventes f
        JOIN dim_produit p ON f.code_produit = p.code_produit
        GROUP BY p.description ORDER BY ca DESC LIMIT 10
    """)
    fig_p = px.bar(dtp.sort_values("ca"), x="ca", y="description", orientation="h")
    fig_p.update_traces(marker_color="#7C3AED")
    fig_p.update_layout(height=380, margin=dict(l=0, r=0, t=10, b=0), xaxis_title="CA (£)", yaxis_title="")
    st.plotly_chart(fig_p, use_container_width=True)

with col_d:
    st.markdown("<div class='bloc-titre'>🌍 Top 10 pays</div>", unsafe_allow_html=True)
    dpays = q("SELECT pays, SUM(montant) AS ca FROM fact_ventes GROUP BY pays ORDER BY ca DESC LIMIT 10")
    fig_pays = px.bar(dpays.sort_values("ca"), x="ca", y="pays", orientation="h")
    fig_pays.update_traces(marker_color="#4F46E5")
    fig_pays.update_layout(height=380, margin=dict(l=0, r=0, t=10, b=0), xaxis_title="CA (£)", yaxis_title="")
    st.plotly_chart(fig_pays, use_container_width=True)


# ---------------------------------------------------------------------
# 10) Prevision des ventes (XGBoost)
# ---------------------------------------------------------------------
st.markdown("<div class='bloc-titre'>🔮 Prevision des ventes hebdomadaires (XGBoost)</div>", unsafe_allow_html=True)
prev = q("SELECT * FROM prevision_test ORDER BY semaine")
num_cols = [c for c in prev.columns if c != "semaine" and pd.api.types.is_numeric_dtype(prev[c])]

# Detection reel / prevu pour afficher le MAPE (robuste aux noms de colonnes)
col_prev = next((c for c in num_cols if any(m in c.lower() for m in ["prev", "pred", "forecast", "xgb", "estim"])), None)
col_reel = next((c for c in num_cols if c != col_prev), None)
if col_prev and col_reel:
    base = prev[prev[col_reel] != 0]
    mape = (abs(base[col_reel] - base[col_prev]) / base[col_reel]).mean() * 100
    st.metric("Erreur moyenne du modele (MAPE)", f"{mape:.1f} %")

prev_long = prev.melt(id_vars="semaine", value_vars=num_cols, var_name="Serie", value_name="CA")
fig_prev = px.line(prev_long, x="semaine", y="CA", color="Serie", markers=True,
                   color_discrete_sequence=["#4F46E5", "#F59E0B"])
fig_prev.update_layout(height=340, margin=dict(l=0, r=0, t=10, b=0), xaxis_title="Semaine", yaxis_title="CA (£)")
st.plotly_chart(fig_prev, use_container_width=True)


# ---------------------------------------------------------------------
# 11) Segmentation client (RFM + K-means)
# ---------------------------------------------------------------------
st.markdown("<div class='bloc-titre'>👥 Segmentation des clients (RFM + K-means)</div>", unsafe_allow_html=True)
seg = q("SELECT * FROM segment_client")
profil = seg.groupby("segment").agg(
    nb_clients=("id_client", "size"),
    recence_moy=("recence", "mean"),
    frequence_moy=("frequence", "mean"),
    montant_moy=("montant", "mean"),
).round(1).reset_index()

cs1, cs2 = st.columns([1, 1])
with cs1:
    st.dataframe(profil, use_container_width=True, hide_index=True)
with cs2:
    fig_seg = px.pie(profil, names="segment", values="nb_clients", hole=0.5,
                     color_discrete_sequence=px.colors.sequential.Purples_r)
    fig_seg.update_layout(height=300, margin=dict(l=0, r=0, t=10, b=0))
    st.plotly_chart(fig_seg, use_container_width=True)


# ---------------------------------------------------------------------
# 12) Assistant IA : question en langage naturel -> SQL -> resultat
# ---------------------------------------------------------------------
st.markdown("<div class='bloc-titre'>🤖 Assistant IA — pose ta question en langage naturel</div>", unsafe_allow_html=True)
question = st.text_input("Ta question", placeholder="Ex : Quels sont les 5 meilleurs clients par chiffre d'affaires ?")

if st.button("Interroger", type="primary") and question:
    with st.spinner("L'IA genere la requete SQL..."):
        try:
            sql = question_vers_sql(question)
            if not est_sans_danger(sql):
                st.error("Requete refusee pour raison de securite (seuls les SELECT sont autorises).")
            else:
                df_rep = pd.read_sql(sql, get_engine())
                st.code(sql, language="sql")
                st.dataframe(df_rep, use_container_width=True, hide_index=True)
        except Exception as e:
            st.error(f"Erreur : {type(e).__name__} — {e}")