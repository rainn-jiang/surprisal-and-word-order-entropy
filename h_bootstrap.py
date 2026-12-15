# This file is used to estimate the 95% confidence intervals of the results by bootstrap

import csv
import math
from pathlib import Path
import numpy as np
import pandas as pd

LANGUAGES = ["bg", "sl", "cs"]
B = 1000
ROOT = Path(__file__).resolve().parent
out_path = ROOT / "Output" / "bootstrap.csv"
rng = np.random.default_rng(1)

df = pd.read_csv(ROOT / "Output" / "surprisal.csv")
df["s_rel"] = df["s_a"] - df["a_len"] * df["mean_s"]
df["i_a"] = df["s_a_no_context"] - df["s_a"]

# We are computing all quantities of one language from the columns of its clauses
def quantities(is_os, s_a, s_a_no_context, s_rel, i_a):
    p_os = is_os.mean()
    p_so = 1 - p_os
    d_ctx = s_a[is_os].mean() - s_a[~is_os].mean()
    d_freq = math.log2(p_so / p_os)
    return {"mean_s_rel": s_rel.mean(),
            "delta_ctx": d_ctx,
            "delta_freq": d_freq,
            "freq_minus_ctx": d_freq - d_ctx,
            "delta_no_context": s_a_no_context[is_os].mean() - s_a_no_context[~is_os].mean(),
            "i_so_minus_os": i_a[~is_os].mean() - i_a[is_os].mean()}

# The columns of each language as arrays, so that they can be resampled by index
data = {}
for lang in LANGUAGES:
    clauses = df[df["lang"] == lang]
    data[lang] = [(clauses["order"] == "OS").to_numpy(), clauses["s_a"].to_numpy(),
                  clauses["s_a_no_context"].to_numpy(), clauses["s_rel"].to_numpy(),
                  clauses["i_a"].to_numpy()]

estimates = {}
samples = {}
for lang in LANGUAGES:
    estimates[lang] = quantities(*data[lang])
    samples[lang] = {name: [] for name in estimates[lang]}

same_ranking = 0
for _ in range(B):
    s_rel_means = {}
    for lang in LANGUAGES:
        n = len(data[lang][0])
        # We are drawing n clauses of this language with replacement
        idx = rng.integers(0, n, n)
        result = quantities(*[column[idx] for column in data[lang]])
        for name, value in result.items():
            samples[lang][name].append(value)
        s_rel_means[lang] = result["mean_s_rel"]
    # The observed ranking of mean relative surprisal is Bulgarian > Slovenian > Czech
    if s_rel_means["bg"] > s_rel_means["sl"] > s_rel_means["cs"]:
        same_ranking += 1

header = ["lang", "quantity", "estimate", "ci_low", "ci_high"]
with open(out_path, "w", encoding = "utf-8", newline = "") as f:
    out = csv.writer(f)
    out.writerow(header)
    for lang in LANGUAGES:
        for name, value in estimates[lang].items():
            low, high = np.percentile(samples[lang][name], [2.5, 97.5])
            row = [lang, name, round(value, 3), round(float(low), 3), round(float(high), 3)]
            out.writerow(row)
            print(", ".join(f"{h} {v}" for h, v in zip(header, row)))
    # The proportion of resamples in which the observed ranking holds
    row = ["all", "ranking_bg>sl>cs", round(same_ranking / B, 3), "", ""]
    out.writerow(row)
    print(", ".join(f"{h} {v}" for h, v in zip(header, row)))