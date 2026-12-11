import os
import re
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine
from openai import OpenAI

load_dotenv()

# Connexion PostgreSQL
url = (f"postgresql+psycopg2://{os.getenv('POSTGRES_USER')}:{os.getenv('POSTGRES_PASSWORD')}"
       f"@{os.getenv('POSTGRES_HOST')}:{os.getenv('POSTGRES_PORT')}/{os.getenv('POSTGRES_DB')}")
engine = create_engine(url)

# Client Groq (compatible avec le SDK OpenAI, gratuit)
client = OpenAI(
    api_key=os.getenv("GROQ_API_KEY"),
    base_url="https://api.groq.com/openai/v1",
)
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

def question_vers_sql(question):
    reponse = client.chat.completions.create(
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

def repondre(question):
    sql = question_vers_sql(question)
    print(f"\nQuestion : {question}")
    print(f"SQL genere :\n{sql}\n")
    if not est_sans_danger(sql):
        print("Requete refusee (non autorisee).")
        return
    df = pd.read_sql(sql, engine)
    print("Resultat :")
    print(df.to_string(index=False))

if __name__ == "__main__":
    repondre("Quels sont les 5 meilleurs clients par chiffre d'affaires ?")