from pathlib import Path
import pandas as pd

RAW_PATH = Path("data/raw/online_retail_II.xlsx")
INTERIM_PATH = Path("data/interim/online_retail.parquet")

print("Chargement du fichier Excel... (~1 minute)")
feuilles = pd.read_excel(RAW_PATH, sheet_name=None)
df = pd.concat(feuilles.values(), ignore_index=True)
print(f"Donnees chargees : {df.shape[0]:,} lignes, {df.shape[1]} colonnes")

print("\n--- QUALITE DES DONNEES ---")

# Valeurs manquantes par colonne
print("\nValeurs manquantes par colonne :")
print(df.isna().sum())

# Annulations : factures dont le numero commence par 'C'
annulations = df["Invoice"].astype(str).str.upper().str.startswith("C")
print(f"\nLignes d'annulation (Invoice commence par 'C') : {annulations.sum():,}")

# Quantites et prix problematiques
print(f"Lignes avec Quantity <= 0 : {(df['Quantity'] <= 0).sum():,}")
print(f"Lignes avec Price <= 0    : {(df['Price'] <= 0).sum():,}")

# Doublons
print(f"Lignes en double          : {df.duplicated().sum():,}")

# Volumes
print("\n--- VOLUMES ---")
print(f"Clients uniques (hors manquants) : {df['Customer ID'].nunique():,}")
print(f"Produits uniques (StockCode)     : {df['StockCode'].nunique():,}")

print(f"Nombre de pays                   : {df['Country'].nunique()}")
print(f"Periode : du {df['InvoiceDate'].min()} au {df['InvoiceDate'].max()}")

# Uniformiser toutes les colonnes textuelles (certaines melangent texte, nombres et valeurs manquantes)
for col in df.select_dtypes(include="object").columns:
    df[col] = df[col].astype("string")

# Cache rapide (Parquet) pour les etapes suivantes
INTERIM_PATH.parent.mkdir(parents=True, exist_ok=True)
df.to_parquet(INTERIM_PATH, index=False)
print(f"\nCache rapide enregistre : {INTERIM_PATH}")
print("Les prochains scripts liront ce .parquet (chargement en <1s).")