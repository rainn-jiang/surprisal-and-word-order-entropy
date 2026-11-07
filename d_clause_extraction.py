# This file is used to extract SO and OS clauses

import csv
from pathlib import Path
from turtledemo.chaos import line

LANGUAGES = ["bg", "sl", "cs"]
ROOT = Path(__file__).resolve().parent
out_path = ROOT / "Output" / "clause_extraction.csv"

# We are reading the parsing results
# and keeping the record of sentences' documents that they come from
# and corresponding Bulgarian sentence's ID
def read_conllu_for_sentences(path):
    doc = None
    bg_id = None
    words = []
    with open(path, "r", encoding = "utf-8", newline = "\n") as f:
        for each_line in f:
            each_line = each_line.rstrip("\n")
            if each_line.startswith("# doc ="):
                doc = each_line[len("# doc ="):]
            elif each_line.startswith("# bg_id ="):
                bg_id = each_line[len("# bg_id ="):]
            elif each_line.startswith("#"):
                continue
            elif each_line == "":
                if words:
                    yield doc, bg_id, words
                words = []
            else:
                cols = each_line.split("\t")
                # Dealing with multi-word token or empty line
                if "-" in cols[0] or "." in cols[0]:
                    continue
                misc = dict(item.split("=", 1) for item in cols[9].split("|") if "=" in item)
                words.append({"id": int(cols[0]), "form": cols[1], "upos": cols[3],
                              "head": int(cols[6]), "deprel": cols[7],
                              "start": misc.get("start_char"), "end": misc.get("end_char")})
    if words:
        yield doc, bg_id, words

counts = {}
with open(out_path, "w", encoding = "utf-8", newline = "\n") as f:
    out = csv.writer(f)
    out.writerow(["lang", "doc", "bg_id", "order", "first_n_argument", "first_start", "first_end", "subj", "obj"])
    for lang in LANGUAGES:
        n_so = 0
        n_os = 0
        for doc, bg_id, words in read_conllu_for_sentences(ROOT / "Output" / f"{lang}_parsing.conllu"):
            subjects = []
            for w in words:
                if w["deprel"] == "nsubj" and w["upos"] == "NOUN":
                    subjects.append(w)
            objects = []
            for w in words:
                if w["deprel"] == "obj" and w["upos"] == "NOUN":
                    objects.append(w)
            for s in subjects:
                for o in objects:
                    if s["head"] != o["head"]:
                        continue
                    first = s if s["id"] < o["id"] else o
                    if first["start"] is None:
                        continue
                    order = "SO" if first is s else "OS"
                    out.writerow([lang, doc, bg_id, order, first["form"], first["start"], first["end"],
                                  s["form"], o["form"]])
                    if order == "SO":
                        n_so += 1
                    else:
                        n_os += 1
        counts[lang] = (n_so, n_os)

for lang, (n_so, n_os) in counts.items():
    print(f"{lang}: {n_so + n_os} clauses, SO {n_so}, OS {n_os}, SO proportion {n_so / (n_so + n_os):.3f}")