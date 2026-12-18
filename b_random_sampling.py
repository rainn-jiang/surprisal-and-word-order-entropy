# This file is used to random sample 50,000 sentences from the trilingual corpus

import csv
import random
from pathlib import Path

N = 50000
SEED = 42

ROOT = Path(__file__).resolve().parent
in_path = ROOT / "Corpora" / "tri_parallel.csv"
out_path = ROOT / "Output" / "sample.csv"

with open(in_path, "r", encoding = "utf-8", newline = "\n") as f:
    reader = csv.reader(f)
    header = next(reader)
    rows = list(reader)

random.seed(SEED)

# Keep the original order
picked = sorted(random.sample(range(len(rows)), N))

with open(out_path, "w", encoding = "utf-8", newline = "\n") as f:
    out = csv.writer(f)
    out.writerow(header)
    for i in picked:
        out.writerow(rows[i])



