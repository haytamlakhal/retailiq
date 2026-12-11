import pandas as pd
import streamlit as st
import plotly.express as px
import requests

st.set_page_config(page_title="RetailIQ", page_icon="📊", layout="wide")

from login import verifier_connexion
verifier_connexion()

# --- Style global ---
st.markdown("""
<style>
#MainMenu {visibility: hidden;}
footer {visibility: hidden;}
.block-container {padding-top: 2.5rem;}

</style>
""", unsafe_allow_html=True)

API = "http://localhost:8000"
ACCENT = "#4F46E5"
TEMPLATE = "plotly_white"

@st.cache_data
def api_get(endpoint):
    r = requests.get(f"{API}{endpoint}", timeout=60)
    r.raise_for_status()
    return r.json()

def api_post(endpoint, payload):
    r = requests.post(f"{API}{endpoint}", json=payload, timeout=120)
    r.raise_for_status()

    return r.json()

try:
    requests.get(f"{API}/", timeout=5)
except Exception:
    st.error("L'API n'est pas accessible. Lance d'abord : uvicorn src.api:app --reload --port 8000")
    st.stop()

# --- En-tete ---
st.markdown(f"""
<div style="padding:4px 0 10px 0;">
  <h1 style="margin:0;color:{ACCENT};font-size:34px;">📊 RetailIQ</h1>
  <p style="color:#6B7280;margin:2px 0 0 0;">Plateforme decisionnelle — BI augmentee par l'IA</p>
</div>
""", unsafe_allow_html=True)


# --- KPIs (cartes stylisees) ---
def carte_kpi(col, titre, valeur, icone, couleur):
    col.markdown(f"""
    <div style="background:linear-gradient(135deg,{couleur}1A,{couleur}0D);
                border-left:5px solid {couleur};border-radius:12px;padding:16px 18px;">
      <div style="font-size:13px;color:#6B7280;">{icone} {titre}</div>
      <div style="font-size:25px;font-weight:700;color:#111827;">{valeur}</div>
    </div>""", unsafe_allow_html=True)

kpi = api_get("/kpis")
ca_total = kpi["chiffre_affaires"]
nb_commandes = kpi["nb_commandes"]
nb_clients = kpi["nb_clients"]

c1, c2, c3, c4 = st.columns(4)
carte_kpi(c1, "Chiffre d'affaires", f"{ca_total:,.0f} £", "💰", "#4F46E5")

carte_kpi(c2, "Commandes", f"{nb_commandes:,}", "🛒", "#059669")
carte_kpi(c3, "Clients", f"{nb_clients:,}", "👥", "#D97706")
carte_kpi(c4, "Panier moyen", f"{ca_total/nb_commandes:,.2f} £", "📈", "#DC2626")

st.write("")

# --- CA par mois ---
ca_mois = pd.DataFrame(api_get("/ventes-mensuelles"))
fig_mois = px.area(ca_mois, x="mois", y="ca", title="Chiffre d'affaires par mois",
                   labels={"mois":"Mois","ca":"CA (£)"}, template=TEMPLATE,
                   color_discrete_sequence=[ACCENT])
st.plotly_chart(fig_mois, use_container_width=True)

# --- Top produits et pays ---
col_g, col_d = st.columns(2)
top_produits = pd.DataFrame(api_get("/top-produits"))

fig_prod = px.bar(top_produits.sort_values("ca"), x="ca", y="description", orientation="h",
                  title="Top 10 produits (CA)", labels={"ca":"CA (£)","description":""},
                  template=TEMPLATE, color="ca", color_continuous_scale="Purples")
fig_prod.update_layout(coloraxis_showscale=False)
col_g.plotly_chart(fig_prod, use_container_width=True)

top_pays = pd.DataFrame(api_get("/top-pays"))
fig_pays = px.bar(top_pays.sort_values("ca"), x="ca", y="pays", orientation="h",
                  title="Top 10 pays (CA)", labels={"ca":"CA (£)","pays":""},
                  template=TEMPLATE, color="ca", color_continuous_scale="Teal")
fig_pays.update_layout(coloraxis_showscale=False)
col_d.plotly_chart(fig_pays, use_container_width=True)

# --- Prevision ---
st.divider()
st.subheader("🔮 Prevision des ventes (XGBoost)")

prev = pd.DataFrame(api_get("/prevision"))
mape = (abs(prev["ca"] - prev["prevision"]) / prev["ca"]).mean() * 100
st.metric("MAPE sur les 12 dernieres semaines", f"{mape:.1f}%")
prev_plot = prev.rename(columns={"ca":"Reel","prevision":"Prevu"})
fig_prev = px.line(prev_plot, x="semaine", y=["Reel","Prevu"], markers=True,
                   title="Ventes hebdomadaires : reel vs prevu",
                   labels={"semaine":"Semaine","value":"CA (£)","variable":""},
                   template=TEMPLATE, color_discrete_sequence=["#4F46E5","#F59E0B"])
st.plotly_chart(fig_prev, use_container_width=True)

# --- Segmentation ---
st.divider()
st.subheader("👥 Segmentation des clients (RFM + K-means)")
seg = pd.DataFrame(api_get("/segments"))
noms = {0:"Inactifs",1:"Fideles",2:"Gros clients",3:"VIP"}
seg["nom_segment"] = seg["segment"].map(noms)

col_a, col_b = st.columns([1,1])
fig_seg = px.bar(seg, x="nom_segment", y="nb_clients", title="Nombre de clients par segment",
                 labels={"nom_segment":"","nb_clients":"Clients"}, template=TEMPLATE,
                 color="nom_segment", color_discrete_sequence=px.colors.qualitative.Set2)
fig_seg.update_layout(showlegend=False)
col_a.plotly_chart(fig_seg, use_container_width=True)
col_b.dataframe(seg[["nom_segment","nb_clients","recence_moy","frequence_moy","montant_moy"]],
                use_container_width=True)

# --- Assistant IA ---
st.divider()
st.subheader("🤖 Assistant IA - Pose ta question")
question = st.text_input("Ta question en francais :",
                         placeholder="Ex. Quels sont les 5 produits les plus vendus ?")
if question:
    with st.spinner("L'assistant reflechit..."):

        rep = api_post("/assistant", {"texte": question})
    if "sql" in rep:
        st.caption("Requete SQL generee :")
        st.code(rep["sql"], language="sql")
    if "erreur" in rep:
        st.warning(rep["erreur"])
    else:
        st.dataframe(pd.DataFrame(rep["resultat"]), use_container_width=True)