# 📊 RetailIQ — E-commerce Decision Support Platform

An end-to-end **Business Intelligence & AI** platform that turns ~1 million raw e-commerce transactions into decisions: interactive dashboards, weekly sales forecasting, customer segmentation, and a natural-language data assistant.

🔗 **Live demo:** https://retailiq-haytam.streamlit.app
> Login — user: `admin` · password: `retailiq2026`

---

## 🎯 What it does

| Module | Description |
|---|---|
| **BI dashboard** | Revenue trends, top products, top countries, key KPIs |
| **Sales forecasting** | Weekly revenue prediction with **XGBoost** (MAPE ≈ 19%) |
| **Customer segmentation** | **RFM** analysis + **K-means** → 4 actionable segments |

| **AI assistant** | Ask in plain language → get the SQL + the answer (NL→SQL via LLM, with a read-only safety guard) |

## 🏗️ Architecture

Models are **trained offline**; the live app only **serves** pre-computed results from a cloud database — lightweight, fast, cheap to host (an MLOps best practice).

```mermaid
flowchart LR
    A[Online Retail II<br/>1M+ rows] --> B[ETL + cleaning<br/>pandas]
    B --> C[(Star-schema<br/>PostgreSQL)]
    C --> D[XGBoost forecast]
    C --> E[RFM + K-means]
    C --> F[(Neon<br/>cloud DB)]
    D --> F
    E --> F
    F --> G[Streamlit app<br/>+ Groq assistant]

    G --> H[Live demo]
```

## 🧰 Tech stack

**Python** · pandas · SQLAlchemy · **PostgreSQL** (Docker + Neon cloud) · **XGBoost** · scikit-learn · **Groq** (NL→SQL) · **Streamlit** · Plotly · FastAPI

## 📂 Dataset

[Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii) (UCI) — ~1,067,000 transactions from a UK online retailer, 2009–2011. License: CC BY 4.0.

## 🚀 Run locally

```bash
git clone https://github.com/haytamlakhal/retailiq.git
cd retailiq

python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
streamlit run streamlit_app.py
```

Create a `.env` file with:
```
NEON_DATABASE_URL=your_neon_url
GROQ_API_KEY=your_groq_key
APP_USER=admin
APP_PASSWORD=your_password
```

## 📁 Structure


```
retailiq/
├── streamlit_app.py        # Deployable app (Neon + Groq)
├── src/
│   ├── transform.py        # ETL → star schema
│   ├── forecast.py         # XGBoost forecasting
│   ├── segmentation.py     # RFM + K-means
│   ├── assistant.py        # NL → SQL (Groq)
│   └── api.py              # FastAPI backend (local)
├── requirements.txt
└── docker-compose.yml      # Local PostgreSQL + pgAdmin
```

## 👤 Author

**Haytam Lakhal** — BI & Data Science / AI engineering student, ISMAGI Rabat

🔗 LinkedIn: `<colle-ton-lien-LinkedIn-ici>` · GitHub: [@haytamlakhal](https://github.com/haytamlakhal)