# This file is used to compute the results for RQ1 and RQ2

import csv
import math
from pathlib import Path
import pandas as pd

LANGUAGES = ["bg", "sl", "cs"]
ROOT = Path(__file__).resolve().parent
out_path = ROOT / "Output" / "results.csv"

df = pd.read_csv(ROOT / "Output" / "surprisal.csv")

# Relative surprisal and the information provided by the preceding text, for every clause
df["s_rel"] = df["s_a"] - df["a_len"] * df["mean_s"]
df["i_a"] = df["s_a_no_context"] - df["s_a"]

header = ["lang", "clauses", "so", "os", "so_entropy", "mean_s_rel",
          "delta_ctx", "delta_freq", "delta_no_context", "mean_i_so", "mean_i_os"]

with open(out_path, "w", encoding = "utf-8", newline = "") as f:
    out = csv.writer(f)
    out.writerow(header)
    for lang in LANGUAGES:
        clauses = df[df["lang"] == lang]
        so = clauses[clauses["order"] == "SO"]
        os_clauses = clauses[clauses["order"] == "OS"]
        # The proportions of the two orders after the clauses without enough preceding text are excluded
        p_so = len(so) / len(clauses)
        p_os = len(os_clauses) / len(clauses)
        entropy = -p_so * math.log2(p_so) - p_os * math.log2(p_os)
        d_freq = math.log2(p_so / p_os)
        d_ctx = os_clauses["s_a"].mean() - so["s_a"].mean()
        # The same difference as delta_ctx, but computed without the preceding text
        d_no_context = os_clauses["s_a_no_context"].mean() - so["s_a_no_context"].mean()
        row = [lang, len(clauses), len(so), len(os_clauses), round(entropy, 3),
               round(clauses["s_rel"].mean(), 3), round(d_ctx, 3), round(d_freq, 3),
               round(d_no_context, 3), round(so["i_a"].mean(), 3), round(os_clauses["i_a"].mean(), 3)]
        out.writerow(row)
        # We are printing the same row as the one saved, with the column names
        print(", ".join(f"{name} {value}" for name, value in zip(header, row)))