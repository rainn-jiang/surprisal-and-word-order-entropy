# This file is to get the preceding texts

from pathlib import Path
import pandas as pd

K = 3
ROOT = Path(__file__).resolve().parent

clauses = pd.read_csv(ROOT / "Output" / "clause_extraction.csv", encoding="utf-8-sig")
tri = pd.read_csv(ROOT / "Corpora" / "tri_parallel.csv", encoding="utf-8-sig",
                  usecols=["doc", "bg_id", "cs_line", "cs_doc_start", "sl_line", "sl_doc_start"])

df = clauses.merge(tri, on=["doc", "bg_id"])

# bg and cs text both come from the bg-cs files; sl comes from the bg-sl files
df["n_prev"] = df["cs_line"] - df["cs_doc_start"]
is_sl = df["lang"] == "sl"
df.loc[is_sl, "n_prev"] = df.loc[is_sl, "sl_line"] - df.loc[is_sl, "sl_doc_start"]

for lang, g in df.groupby("lang"):
    print(lang, ((g["n_prev"] < K) & (g["order"] == "OS")).sum())
    print(lang, len(g), (g["n_prev"] >= K).sum(), (g["n_prev"] == 0).sum(), g["n_prev"].median())