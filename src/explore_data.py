from pathlib import Path
import pandas as pd

# Chemin vers le fichier de donnees
DATA_PATH = Path("data/raw/online_retail_II.xlsx")

print("Chargement du fichier... (cela peut prendre ~1 minute, c'est normal)")

# Le fichier Excel contient deux feuilles (une par annee) : on lit tout et on concatene
feuilles = pd.read_excel(DATA_PATH, sheet_name=None)   # dict {nom_feuille: DataFrame}
print(f"Feuilles trouvees : {list(feuilles.keys())}")

df = pd.concat(feuilles.values(), ignore_index=True)

# Apercu des donnees
print("\n--- APERCU DES DONNEES ---")
print(f"Nombre de lignes   : {df.shape[0]:,}")
print(f"Nombre de colonnes : {df.shape[1]}")
print(f"\nColonnes : {list(df.columns)}")

print("\nTypes de donnees :")
print(df.dtypes)

print("\n5 premieres lignes :")
print(df.head())