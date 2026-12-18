# This file is parsing sentences with Stanza since wo need to get smaller clauses
# and need to identify subject and object

import csv
from pathlib import Path
import stanza

LANGUAGES = ["bg", "cs", "sl"]

ROOT = Path(__file__).parent
in_path = ROOT / "Output" / "sample.csv"

# Read the file
with open(in_path, "r", encoding = "utf-8", newline="\n") as f:
    rows = list(csv.DictReader(f))

for language in LANGUAGES:
    nlp = stanza.Pipeline(language, processors = "tokenize, pos, lemma, depparse")
    out_path = ROOT / "Corpora" / f"{language}_parsing.conllu"

    with open(out_path, "w", encoding = "utf-8", newline="\n") as f:
        for row in rows:
            doc = nlp(row[language])
            for sentence in doc.sentences:
                f.write(f"# doc = {row['doc']}\n# bg_id = {row['bg_id']}\n")
                f.write("{:C}".format(sentence) + "\n\n")