# This file is used to compute the surprisal of the first nominal argument with EuroLLM

import csv
import math
from collections import defaultdict
from pathlib import Path

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

LANGUAGES = ["bg", "sl", "cs"]
K = 3
MODEL = "utter-project/EuroLLM-1.7B"
ROOT = Path(__file__).resolve().parent
data_dir = ROOT / "Corpora"
out_path = ROOT / "Output" / "surprisal.csv"

def read_lines(path):
    with open(path, encoding = "utf-8") as f:
        return [line.rstrip("\n") for line in f]

# We are counting the words of each sentence in the parsing results,
# which is |S| in the relative surprisal
def count_words(path):
    n_words = defaultdict(int)
    doc = None
    bg_id = None
    with open(path, encoding = "utf-8") as f:
        for each_line in f:
            each_line = each_line.rstrip("\n")
            if each_line.startswith("# doc = "):
                doc = each_line[len("# doc = "):]
            elif each_line.startswith("# bg_id = "):
                bg_id = each_line[len("# bg_id = "):]
            elif each_line.startswith("#") or each_line == "":
                continue
            else:
                word_id = each_line.split("\t", 1)[0]
                # Multi-word token lines and empty nodes are not words
                if "-" not in word_id and "." not in word_id:
                    n_words[(doc, bg_id)] += 1
    return n_words

# We are computing the surprisal of every token of the target sentence,
# and keeping the character position where each token ends in the target sentence
def token_surprisals(text, offset):
    enc = tok(text, return_offsets_mapping = True, return_tensors = "pt")
    ids = enc["input_ids"].to(device)
    with torch.no_grad():
        logits = model(ids).logits
    logprobs = torch.log_softmax(logits[0], dim = -1)
    # The token at position i is predicted by the output at position i - 1
    surprisals = (-logprobs[:-1].gather(1, ids[0, 1:].unsqueeze(1)).squeeze(1) / math.log(2)).tolist()
    ends = enc["offset_mapping"][0, 1:, 1].tolist()
    # Tokens of the preceding sentences end before the target sentence and are dropped
    return [(end - offset, s) for end, s in zip(ends, surprisals) if end - offset > 0]

device = "mps" if torch.backends.mps.is_available() else "cpu"
tok = AutoTokenizer.from_pretrained(MODEL)
model = AutoModelForCausalLM.from_pretrained(MODEL).to(device)
model.eval()

# The full corpus files, from which the preceding sentences are taken
corpus = {"bg": read_lines(data_dir / "bg-cs" / "Europarl.bg-cs.bg"),
          "cs": read_lines(data_dir / "bg-cs" / "Europarl.bg-cs.cs"),
          "sl": read_lines(data_dir / "bg-sl" / "Europarl.bg-sl.sl")}

# Bulgarian and Czech sentences are found in the bg-cs files, Slovenian ones in the bg-sl files
position = {}
with open(ROOT / "Corpora" / "tri_parallel.csv", encoding = "utf-8-sig", newline = "") as f:
    for row in csv.DictReader(f):
        cs_pos = (int(row["cs_line"]), int(row["cs_doc_start"]))
        sl_pos = (int(row["sl_line"]), int(row["sl_doc_start"]))
        position[(row["doc"], row["bg_id"])] = {"bg": cs_pos, "cs": cs_pos, "sl": sl_pos}

n_words = {}
for lang in LANGUAGES:
    n_words[lang] = count_words(ROOT / "Corpora" / f"{lang}_parsing.conllu")

# Clauses from the same sentence share one run of the LM
clauses = defaultdict(list)
with open(ROOT / "Output" / "clause_extraction.csv", encoding = "utf-8-sig", newline = "") as f:
    for row in csv.DictReader(f):
        clauses[(row["lang"], row["doc"], row["bg_id"])].append(row)

kept = 0
excluded = 0
with open(out_path, "w", encoding = "utf-8", newline = "") as f:
    out = csv.writer(f)
    out.writerow(["lang", "doc", "bg_id", "order", "a_len", "s_a", "s_a_no_context", "mean_s"])
    for (lang, doc, bg_id), rows in clauses.items():
        line, doc_start = position[(doc, bg_id)][lang]
        # Clauses with fewer than K preceding sentences in the same document are excluded
        if line - doc_start < K:
            excluded += len(rows)
            continue
        sentence = corpus[lang][line]
        preceding = " ".join(corpus[lang][line - K:line])
        with_context = token_surprisals(preceding + " " + sentence, len(preceding) + 1)
        without_context = token_surprisals(sentence, 0)
        # The sum over all tokens equals the sum over all words of the sentence
        mean_s = sum(s for _, s in with_context) / n_words[lang][(doc, bg_id)]
        for row in rows:
            left = int(row["left_start"])
            end = int(row["first_end"])
            # A token belongs to A if it ends inside A, since a token can start with the space before a word
            s_a = sum(s for e, s in with_context if left < e <= end)
            s_a_no_context = sum(s for e, s in without_context if left < e <= end)
            out.writerow([lang, doc, bg_id, row["order"], row["a_len"], s_a, s_a_no_context, mean_s])
            kept += 1

print(f"clauses written: {kept}, excluded for fewer than {K} preceding sentences: {excluded}")