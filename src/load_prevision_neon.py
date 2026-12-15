import os
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine

load_dotenv()
neon = os.getenv("NEON_DATABASE_URL")
neon = "postgresql+psycopg2://" + neon.split("://", 1)[1]
engine = create_engine(neon)

df = pd.read_parquet("data/processed/prevision_test.parquet")
df["semaine"] = df["semaine"].astype(str)
df.to_sql("prevision_test", engine, if_exists="replace", index=False)
print(f"prevision_test chargee dans Neon : {len(df)} lignes")