# =====================================================================
#  RetailIQ - Application Streamlit (version pro, deployable)
#  Neon (PostgreSQL cloud) + Groq (IA). Config via st.secrets / .env.
# =====================================================================

import os
import re
import pandas as pd
import streamlit as st
import plotly.express as px
from dotenv import load_dotenv
from sqlalchemy import create_engine
from openai import OpenAI

load_dotenv()

st.set_page_config(
    page_title="RetailIQ — Plateforme décisionnelle",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Palette (couleurs de la marque)
INDIGO, VIOLET, AMBER, CYAN = "#4F46E5", "#7C3AED", "#F59E0B", "#0EA5E9"
SEQ = [INDIGO, VIOLET, "#A855F7", "#C026D3", CYAN, AMBER]


# ---------------------------------------------------------------------
# 1) Configuration : secrets du cloud OU variables .env en local
# ---------------------------------------------------------------------
def secret(cle, defaut=None):
    try:
        if cle in st.secrets:
            return st.secrets[cle]
    except Exception:
        pass
    return os.getenv(cle, defaut)


# ---------------------------------------------------------------------
# 2) Connexion a la base Neon (PostgreSQL cloud)
# ---------------------------------------------------------------------
@st.cache_resource
def get_engine():
    url = secret("NEON_DATABASE_URL")
    url = "postgresql+psycopg2://" + url.split("://", 1)[1]
    return create_engine(url, pool_pre_ping=True)


@st.cache_data(ttl=600)
def q(sql):
    return pd.read_sql(sql, get_engine())


# ---------------------------------------------------------------------
# 3) Assistant IA (Groq, compatible SDK OpenAI)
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
    return OpenAI(api_key=secret("GROQ_API_KEY"), base_url="https://api.groq.com/openai/v1")


def question_vers_sql(question):
    r = get_groq().chat.completions.create(
        model=MODELE,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": question},
        ],
        temperature=0,
    )
    sql = r.choices[0].message.content.strip()
    sql = re.sub(r"^```sql|^```|```$", "", sql, flags=re.MULTILINE).strip()
    return sql


def est_sans_danger(sql):
    s = sql.lower().strip()
    interdits = ["insert", "update", "delete", "drop", "alter", "truncate", "create", "grant"]
    return s.startswith("select") and not any(m in s for m in interdits)


# ---------------------------------------------------------------------
# 4) Helpers
# ---------------------------------------------------------------------
def fr(x):
    return f"{float(x):,.0f}".replace(",", " ")


def style_fig(fig, h=330):
    fig.update_layout(
        height=h,
        margin=dict(l=0, r=10, t=10, b=0),
        font=dict(family="Inter, sans-serif", size=13, color="#334155"),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(showgrid=False),
        yaxis=dict(showgrid=True, gridcolor="#EEF2F7"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, title=""),
    )
    return fig


def clause_pays(sel, col="pays"):
    if not sel:
        return ""
    vals = ",".join("'" + str(p).replace("'", "''") + "'" for p in sel)
    return f"WHERE {col} IN ({vals})"


# ---------------------------------------------------------------------
# 5) Style (CSS)
# ---------------------------------------------------------------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"] { font-family:'Inter', sans-serif; }
#MainMenu, footer { visibility:hidden; }
.block-container { padding-top:1.4rem; padding-bottom:2rem; }
.topbar { display:flex; align-items:center; gap:12px; padding:2px 0 14px;
          border-bottom:1px solid #E7EAF0; margin-bottom:14px; }
.tb-logo { font-size:30px; }
.tb-title { font-size:26px; font-weight:800; color:#0F172A; }
.tb-sub { font-size:15px; color:#64748B; font-weight:500; }
.kpi { background:#fff; border:1px solid #E7EAF0; border-radius:16px; padding:16px 18px;
       display:flex; align-items:center; gap:14px; box-shadow:0 4px 14px rgba(15,23,42,.05); }
.kpi-ic { width:50px; height:50px; border-radius:13px; display:flex; align-items:center;
          justify-content:center; font-size:24px; flex:0 0 auto; }
.kpi-l { font-size:13px; color:#64748B; font-weight:600; }
.kpi-v { font-size:23px; font-weight:800; color:#0F172A; line-height:1.1; margin-top:2px; }
.sec { font-size:18px; font-weight:700; color:#0F172A; margin:10px 0 8px; }
.sb-card { background:linear-gradient(135deg,#4F46E5,#7C3AED); border-radius:14px;
           padding:16px; color:#fff; margin-bottom:10px; }
.sb-card .b { font-size:20px; font-weight:800; }
.sb-card .s { font-size:12.5px; opacity:.92; margin-top:2px; }
.login-head { text-align:center; margin:7vh 0 18px; }
.login-logo { font-size:52px; }
.login-head h1 { font-size:34px; font-weight:800; color:#4F46E5; margin:6px 0 2px; }
.login-head p { color:#64748B; }
.stTabs [data-baseweb="tab"] { font-weight:600; }
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------------
# 6) Authentification
# ---------------------------------------------------------------------
if not st.session_state.get("connecte"):
    _, cc, _ = st.columns([1, 1.3, 1])
    with cc:
        st.markdown(
            "<div class='login-head'><div class='login-logo'>📊</div>"
            "<h1>RetailIQ</h1><p>Plateforme décisionnelle e-commerce — BI + IA</p></div>",
            unsafe_allow_html=True,
        )
        u = st.text_input("Utilisateur")
        p = st.text_input("Mot de passe", type="password")
        if st.button("Se connecter", type="primary", use_container_width=True):
            if u == secret("APP_USER") and p == secret("APP_PASSWORD"):
                st.session_state["connecte"] = True
                st.session_state["utilisateur"] = u
                st.rerun()
            else:
                st.error("Identifiants incorrects.")
        st.caption("Démo publique — identifiants : admin / retailiq2026")
    st.stop()


# ---------------------------------------------------------------------
# 7) Sidebar
# ---------------------------------------------------------------------
with st.sidebar:
    st.markdown(
        "<div class='sb-card'><div class='b'>📊 RetailIQ</div>"
        "<div class='s'>Plateforme décisionnelle e-commerce</div></div>",
        unsafe_allow_html=True,
    )
    st.markdown(f"**Connecté :** {st.session_state.get('utilisateur', '')}")
    if st.button("Se déconnecter", use_container_width=True):
        st.session_state.clear()
        st.rerun()
    st.divider()
    pays_opts = q("SELECT pays FROM dim_pays ORDER BY pays")["pays"].tolist()
    sel = st.multiselect("🌍 Filtrer par pays", pays_opts, default=[], placeholder="Tous les pays")
    st.divider()
    with st.expander("ℹ️ À propos du projet"):
        st.write(
            "Analyse de ~1M transactions e-commerce : BI, prévision des ventes (XGBoost), "
            "segmentation client (RFM + K-means) et assistant IA (langage naturel → SQL)."
        )
        st.markdown("[💻 Code source sur GitHub](https://github.com/haytamlakhal/retailiq)")


# ---------------------------------------------------------------------
# 8) En-tete + onglets
# ---------------------------------------------------------------------
st.markdown(
    "<div class='topbar'><span class='tb-logo'>📊</span>"
    "<span class='tb-title'>RetailIQ</span>"
    "<span class='tb-sub'>Plateforme décisionnelle e-commerce</span></div>",
    unsafe_allow_html=True,
)

tab1, tab2, tab3, tab4 = st.tabs(
    ["📊 Vue d'ensemble", "🔮 Prévision", "👥 Segmentation", "🤖 Assistant IA"]
)


# ----- Onglet 1 : Vue d'ensemble -----
with tab1:
    k = q(f"""SELECT SUM(montant) AS ca,
                     COUNT(DISTINCT facture) AS cmd,
                     COUNT(DISTINCT id_client) AS cli
              FROM fact_ventes {clause_pays(sel)}""").iloc[0]
    panier = (k["ca"] / k["cmd"]) if k["cmd"] else 0

    def kpi(col, ic, lab, val, grad):
        col.markdown(
            f"<div class='kpi'><div class='kpi-ic' style='background:{grad}'>{ic}</div>"
            f"<div><div class='kpi-l'>{lab}</div><div class='kpi-v'>{val}</div></div></div>",
            unsafe_allow_html=True,
        )

    c1, c2, c3, c4 = st.columns(4)
    kpi(c1, "💰", "Chiffre d'affaires", fr(k["ca"]) + " £", "linear-gradient(135deg,#4F46E5,#7C3AED)")
    kpi(c2, "🧾", "Commandes", fr(k["cmd"]), "linear-gradient(135deg,#7C3AED,#C026D3)")
    kpi(c3, "👤", "Clients", fr(k["cli"]), "linear-gradient(135deg,#0EA5E9,#4F46E5)")
    kpi(c4, "🛒", "Panier moyen", fr(panier) + " £", "linear-gradient(135deg,#F59E0B,#EF4444)")

    st.markdown("<div class='sec'>Évolution du chiffre d'affaires</div>", unsafe_allow_html=True)
    dfm = q(f"""SELECT date_trunc('month', "date") AS mois, SUM(montant) AS ca
                FROM fact_ventes {clause_pays(sel)} GROUP BY 1 ORDER BY 1""")
    dfm["mois"] = dfm["mois"].astype(str).str.slice(0, 7)
    fig = px.area(dfm, x="mois", y="ca")
    fig.update_traces(line_color=INDIGO, fillcolor="rgba(79,70,229,0.14)")
    fig.update_layout(xaxis_title="", yaxis_title="CA (£)")
    st.plotly_chart(style_fig(fig), use_container_width=True)

    g, d = st.columns(2)
    with g:
        st.markdown("<div class='sec'>🏆 Top 10 produits</div>", unsafe_allow_html=True)
        dtp = q(f"""SELECT p.description, SUM(f.montant) AS ca
                    FROM fact_ventes f
                    JOIN dim_produit p ON f.code_produit = p.code_produit
                    {clause_pays(sel, 'f.pays')}
                    GROUP BY p.description ORDER BY ca DESC LIMIT 10""")
        fp = px.bar(dtp.sort_values("ca"), x="ca", y="description", orientation="h")
        fp.update_traces(marker_color=VIOLET)
        fp.update_layout(xaxis_title="CA (£)", yaxis_title="")
        st.plotly_chart(style_fig(fp, 360), use_container_width=True)
    with d:
        st.markdown("<div class='sec'>🌍 Top 10 pays</div>", unsafe_allow_html=True)
        dpy = q("SELECT pays, SUM(montant) AS ca FROM fact_ventes GROUP BY pays ORDER BY ca DESC LIMIT 10")
        fpy = px.bar(dpy.sort_values("ca"), x="ca", y="pays", orientation="h")
        fpy.update_traces(marker_color=INDIGO)
        fpy.update_layout(xaxis_title="CA (£)", yaxis_title="")
        st.plotly_chart(style_fig(fpy, 360), use_container_width=True)


# ----- Onglet 2 : Prévision -----
with tab2:
    st.markdown("<div class='sec'>🔮 Prévision des ventes hebdomadaires (XGBoost)</div>", unsafe_allow_html=True)
    prev = q("SELECT * FROM prevision_test ORDER BY semaine")
    num = [c for c in prev.columns if c != "semaine" and pd.api.types.is_numeric_dtype(prev[c])]
    col_prev = next((c for c in num if any(m in c.lower() for m in ["prev", "pred", "forecast", "xgb", "estim"])), None)
    col_reel = next((c for c in num if c != col_prev), None)

    mcol, gcol = st.columns([1, 3])
    if col_prev and col_reel:
        base = prev[prev[col_reel] != 0]
        mape = (abs(base[col_reel] - base[col_prev]) / base[col_reel]).mean() * 100
        mcol.metric("MAPE", f"{mape:.1f} %", help="Erreur absolue moyenne en pourcentage")
    mcol.metric("Semaines prévues", f"{len(prev)}")

    long = prev.melt(id_vars="semaine", value_vars=num, var_name="Série", value_name="CA")
    fl = px.line(long, x="semaine", y="CA", color="Série", markers=True,
                 color_discrete_sequence=[INDIGO, AMBER])
    fl.update_layout(xaxis_title="Semaine", yaxis_title="CA (£)")
    gcol.plotly_chart(style_fig(fl, 360), use_container_width=True)

    st.caption("Le modèle XGBoost prédit le CA hebdomadaire à partir de l'historique. "
               "Entraînement hors-ligne, l'app ne fait que servir les résultats.")


# ----- Onglet 3 : Segmentation -----
with tab3:
    st.markdown("<div class='sec'>👥 Segmentation des clients (RFM + K-means)</div>", unsafe_allow_html=True)
    seg = q("SELECT * FROM segment_client")
    profil = seg.groupby("segment").agg(
        nb_clients=("id_client", "size"),
        recence_moy=("recence", "mean"),
        frequence_moy=("frequence", "mean"),
        montant_moy=("montant", "mean"),
    ).round(1).reset_index()

    g, d = st.columns([1.25, 1])
    with g:
        st.dataframe(profil, use_container_width=True, hide_index=True)
        fb = px.bar(profil, x="segment", y="montant_moy", color="segment",
                    color_discrete_sequence=SEQ)
        fb.update_layout(xaxis_title="", yaxis_title="Montant moyen (£)", showlegend=False)
        st.plotly_chart(style_fig(fb, 280), use_container_width=True)
    with d:
        fpie = px.pie(profil, names="segment", values="nb_clients", hole=0.55,
                      color_discrete_sequence=SEQ)
        fpie.update_layout(legend=dict(orientation="h", y=-0.1))
        st.plotly_chart(style_fig(fpie, 360), use_container_width=True)

    st.caption("4 segments identifiés par K-means sur les scores RFM (Récence, Fréquence, Montant).")


# ----- Onglet 4 : Assistant IA -----
with tab4:
    st.markdown("<div class='sec'>🤖 Assistant IA — pose ta question en langage naturel</div>", unsafe_allow_html=True)
    st.caption("L'IA traduit ta question en requête SQL (lecture seule) et l'exécute sur la base.")

    def set_q(txt):
        st.session_state.q_ia = txt

    exemples = [
        "Top 5 des clients par chiffre d'affaires",
        "Top 5 des produits par quantité vendue",
        "Chiffre d'affaires par pays, top 10",
    ]
    ecols = st.columns(len(exemples))
    for i, ex in enumerate(exemples):
        ecols[i].button(ex, key=f"ex{i}", on_click=set_q, args=(ex,), use_container_width=True)

    question = st.text_input("Ta question", key="q_ia", placeholder="Ex : Quels sont les 5 meilleurs clients ?")

    if st.button("Interroger", type="primary") and question:
        with st.spinner("L'IA génère la requête SQL..."):
            try:
                sql = question_vers_sql(question)
                if not est_sans_danger(sql):
                    st.error("Requête refusée pour raison de sécurité (seuls les SELECT sont autorisés).")
                else:
                    df = pd.read_sql(sql, get_engine())
                    st.markdown("**Requête générée :**")
                    st.code(sql, language="sql")
                    st.markdown("**Résultat :**")
                    st.dataframe(df, use_container_width=True, hide_index=True)
            except Exception as e:
                st.error(f"Erreur : {type(e).__name__} — {e}")