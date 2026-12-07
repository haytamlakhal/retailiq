from pathlib import Path
import pandas as pd

INTERIM_PATH = Path("data/interim/online_retail.parquet")
PROCESSED_DIR = Path("data/processed")

# 1. Charger le cache rapide (quelques secondes)
print("Chargement du cache Parquet...")
df = pd.read_parquet(INTERIM_PATH)
print(f"Lignes au depart : {len(df):,}")

# 2. NETTOYAGE
# 2.1 Supprimer les doublons exacts
df = df.drop_duplicates()
# 2.2 Exclure les annulations (facture commencant par 'C')
est_annulation = df["Invoice"].str.upper().str.startswith("C").fillna(False)
df = df[~est_annulation]
# 2.3 Garder uniquement les vraies ventes : quantite ET prix strictement positifs
df = df[(df["Quantity"] > 0) & (df["Price"] > 0)]
# 2.4 Retirer les lignes sans description (produits non identifies)
df = df.dropna(subset=["Description"])
print(f"Lignes apres nettoyage : {len(df):,}")

# 3. COLONNES UTILES
df["Montant"] = df["Quantity"] * df["Price"]      # montant de chaque ligne
df["Date"] = df["InvoiceDate"].dt.normalize()      # date seule (sans l'heure)

# 4. MODELISATION EN ETOILE
# 4.1 Dimension Produit : un produit unique par StockCode
dim_produit = (df[["StockCode", "Description"]]
               .drop_duplicates(subset=["StockCode"])
               .reset_index(drop=True))


# 4.2 Dimension Client : un client unique par Customer ID (on exclut les anonymes)
dim_client = (df.dropna(subset=["Customer ID"])[["Customer ID", "Country"]]
              .drop_duplicates(subset=["Customer ID"])
              .reset_index(drop=True))
dim_client["Customer ID"] = dim_client["Customer ID"].astype("int64")

# 4.3 Dimension Pays : la liste des pays
dim_pays = df[["Country"]].drop_duplicates().reset_index(drop=True)

# 4.4 Dimension Date : une ligne par jour, avec ses attributs
dim_date = pd.DataFrame({"Date": df["Date"].drop_duplicates().sort_values()})
dim_date["Annee"] = dim_date["Date"].dt.year
dim_date["Mois"] = dim_date["Date"].dt.month
dim_date["NomMois"] = dim_date["Date"].dt.month_name()
dim_date["Trimestre"] = dim_date["Date"].dt.quarter
dim_date["JourSemaine"] = dim_date["Date"].dt.day_name()
dim_date = dim_date.reset_index(drop=True)

# 4.5 Table de faits : une ligne par ligne de vente
fact_ventes = df[["Invoice", "StockCode", "Customer ID", "Date", "Country",
                  "Quantity", "Price", "Montant"]].reset_index(drop=True)

# 5. SAUVEGARDE (couche "processed" = donnees pretes a l'emploi)
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
fact_ventes.to_parquet(PROCESSED_DIR / "fact_ventes.parquet", index=False)
dim_produit.to_parquet(PROCESSED_DIR / "dim_produit.parquet", index=False)
dim_client.to_parquet(PROCESSED_DIR / "dim_client.parquet", index=False)
dim_pays.to_parquet(PROCESSED_DIR / "dim_pays.parquet", index=False)
dim_date.to_parquet(PROCESSED_DIR / "dim_date.parquet", index=False)

# 6. RESUME

print("\n--- SCHEMA EN ETOILE CONSTRUIT ---")
print(f"fact_ventes : {len(fact_ventes):,} lignes")
print(f"dim_produit : {len(dim_produit):,} produits")
print(f"dim_client  : {len(dim_client):,} clients")
print(f"dim_pays    : {len(dim_pays):,} pays")
print(f"dim_date    : {len(dim_date):,} jours")
print(f"\nChiffre d'affaires total : {fact_ventes['Montant'].sum():,.2f} GBP")
print("Tables enregistrees dans data/processed/")