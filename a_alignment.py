# This file is to align the two bilingual parallel corpora to build a big trilingual parallel corpora

import csv
import re
from pathlib import Path

DOC = re.compile(r'fromDoc="([^"]+)"')
LINK = re.compile(r'xtargets="([^"]*);([^"]*)"')



def read_lines(path):
    with open(path, "r", encoding = "utf-8") as f:
        return [line.rstrip("\n") for line in f]

# We are getting the index of each sentence from the xml file
def index_links(xml_path):
    index = {}
    line = 0
    # The current document we are reading
    doc = None
    # The start line of the current document, "lower" boundary for getting preceding texts
    doc_start = None
    with (open(xml_path, encoding = "utf-8") as f):
        for row in f:
            m = DOC.search(row)
            if m:
                # We are entering a new document
                doc = m.group(1)
                doc_start = line
                continue
            # Whether this is an alignment
            m = LINK.search(row)
            if not m:
                continue
            # This is for Bulgarian sentences
            src = m.group(1).split()
            # This is for target language
            trg = m.group(2).split()
            # One side empty
            if not src or not trg:
                continue
            # We only need one-to-one alignment
            # Otherwise, we cannot do the alignment across the three languages
            if len(src) == 1 and len(trg) == 1:
                index[(doc, src[0])] = (line, doc_start)
            line += 1
    return index, line


ROOT = Path(__file__).resolve().parent
data_dir = ROOT / "Corpora"
out_path = ROOT / "Corpora" / "tri_parallel.csv"

bg_cs = read_lines(f"{data_dir}/bg-cs/Europarl.bg-cs.bg")
cs = read_lines(f"{data_dir}/bg-cs/Europarl.bg-cs.cs")
bg_sl = read_lines(f"{data_dir}/bg-sl/Europarl.bg-sl.bg")
sl = read_lines(f"{data_dir}/bg-sl/Europarl.bg-sl.sl")

cs_index, n_cs = index_links(f"{data_dir}/bg-cs/Europarl.bg-cs.xml")
sl_index, n_sl = index_links(f"{data_dir}/bg-sl/Europarl.bg-sl.xml")

# We are checking that our matching is correct
assert n_cs == len(cs), f"bg-cs: {n_cs} links but {len(cs)} lines"
assert n_sl == len(sl), f"bg-sl: {n_sl} links but {len(sl)} lines"

# Here, we are finding the Bulgarian sentences in both bilingual parallel corpora
shared = sorted(cs_index.keys() & sl_index.keys(), key = lambda k: (k[0], int(k[1])))

# We are combing for the new tri-lingual parallel corpora
kept = 0
mismatch = 0

with open(out_path, "w", encoding = "utf-8", newline = "") as f:
    out = csv.writer(f)
    out.writerow(["doc", "bg_id", "cs_line", "cs_doc_start", "sl_line", "sl_doc_start", "bg", "cs", "sl"])
    for doc, bg_id in shared:
        cs_line, cs_start = cs_index[(doc, bg_id)]
        sl_line, sl_start = sl_index[(doc, bg_id)]
        # Mismatch
        if bg_cs[cs_line] != bg_sl[sl_line]:
            mismatch += 1
            continue
        out.writerow([doc, bg_id, cs_line, cs_start, sl_line, sl_start, bg_cs[cs_line], cs[cs_line], sl[sl_line]])
        kept += 1

print(f"1-1 links: bg-cs {len(cs_index)}, bg-sl {len(sl_index)}, shared {len(shared)}")
print(f"dropped: {mismatch} Bulgarian mismatch")
print(f"tri-parallel sentences written: {kept}")
