# Surprisal and Word Order Entropy

This project tests whether **SO entropy**, a corpus-level measure of how flexible subject–object order is, also describes how uncertain this order is **given the preceding text**. It compares Bulgarian, Slovene, and Czech, which have low, mid, and high SO entropy according to Levshina et al. (2023), on a tri-parallel Europarl corpus, and measures uncertainty with the surprisal of a causal language model (`EuroLLM-1.7B`) at the first nominal argument of each clause.

- **RQ1**: Does the relative surprisal of the first nominal argument increase with the SO entropy of the language?
- **RQ2**: In each language, how much more surprising is the first nominal argument in OS clauses than in SO clauses, and is this difference smaller given the preceding text than when only the frequencies of the two orders are known?

## Data

Europarl v8 from [OPUS](https://opus.nlpl.eu/Europarl-v8.php), in Moses format, for the language pairs **bg–cs** and **bg–sl**. Each pair consists of two line-aligned text files and an XML alignment file. The three languages are aligned through the Bulgarian sentences shared by the two pairs.

Download both pairs and place them as follows:

```
Corpora/
├── bg-cs/   Europarl.bg-cs.bg   Europarl.bg-cs.cs   Europarl.bg-cs.xml
└── bg-sl/   Europarl.bg-sl.bg   Europarl.bg-sl.sl   Europarl.bg-sl.xml
```

`Corpora/` is not tracked by git, since its files exceed GitHub's 100 MB limit. Besides the downloaded corpora, it also holds the two largest intermediate outputs, the tri-parallel corpus (`tri_parallel.csv`) and the parsed sample (`{bg,cs,sl}_parsing.conllu`), which are corpora as well and can be regenerated with `a_alignment.py` and `c_parsing.py`.

## Pipeline

Run the scripts in alphabetical order from the project folder. Each script does one step, reads from `Corpora/` or `Output/`, and writes to `Output/`, except that `a_alignment.py` and `c_parsing.py` write to `Corpora/`.

| Script | Step | Output |
|---|---|---|
| `a_alignment.py` | Keeps one-to-one links in both pairs and aligns the three languages through shared Bulgarian sentence IDs; records each sentence's line and the first line of its document | `Corpora/tri_parallel.csv` |
| `b_random_sampling.py` | Samples 50,000 tri-parallel sentences (seed 42) | `sample.csv` |
| `c_parsing.py` | Parses the sample in each language with Stanza (tokenize, pos, lemma, depparse) | `Corpora/{bg,cs,sl}_parsing.conllu` |
| `d_clause_extraction.py` | Extracts clauses whose nominal subject (`nsubj`) and nominal object (`obj`), both `NOUN`, share a head; classifies them as SO or OS; records the span of the first argument from the leftmost word of its noun phrase to its head noun | `clause_extraction.csv` |
| `e_context.py` | Prints how many clauses have at least three preceding sentences in the same document (diagnostic only) | — |
| `f_surprisal.py` | Excludes clauses with fewer than three preceding sentences; computes with `EuroLLM-1.7B` the surprisal of the first argument with and without the three preceding sentences, and the mean surprisal per word of the sentence | `surprisal.csv` |
| `g_analysis.py` | Computes per language the SO entropy, mean relative surprisal, Δ<sub>ctx</sub>, Δ<sub>freq</sub>, Δ<sub>0</sub>, and the mean information provided by the preceding text for SO and OS clauses | `results.csv` |
| `h_bootstrap.py` | Estimates 95% confidence intervals of these quantities by resampling clauses 1,000 times (seed 1) | `bootstrap.csv` |

`f_surprisal.py` downloads the model from Hugging Face on its first run (about 3–4 GB) and uses Apple's `mps` device if available. On a MacBook Air it took several hours.

## Measures

For the first nominal argument *A*, from the leftmost word of its noun phrase to its head noun:

- **s(A)**: sum of the surprisals of its tokens given the preceding words of the sentence and the three preceding sentences. Tokens are assigned to words by character offsets.
- **Relative surprisal**: s(A) − |A| · (mean surprisal per word of the sentence).
- **Δ<sub>ctx</sub>**: mean s(A) in OS clauses − mean s(A) in SO clauses.
- **Δ<sub>freq</sub>**: log<sub>2</sub>(p<sub>SO</sub> / p<sub>OS</sub>), from the proportions of the two orders.
- **Δ<sub>0</sub>**: Δ<sub>ctx</sub> computed without the preceding sentences.
- **I(A)**: surprisal of *A* without the preceding sentences − with them; the information the preceding text provides about the argument.

## Results

| | Bulgarian | Slovene | Czech |
|---|---|---|---|
| Clauses (SO / OS) | 8,443 / 99 | 7,820 / 561 | 7,007 / 399 |
| SO entropy (this data) | 0.091 | 0.354 | 0.303 |
| SO entropy calculated in Levshina et al. (2023) | 0.25 | 0.52 | 0.75 |
| Mean relative surprisal | 4.675 | 4.270 | 3.593 |
| Δ<sub>ctx</sub> | 1.859 | 4.698 | 2.949 |
| Δ<sub>freq</sub> | 6.414 | 3.801 | 4.134 |
| Δ<sub>0</sub> | −0.066 | 2.935 | 1.145 |
| Mean I(A), SO / OS | 9.532 / 7.607 | 10.203 / 8.440 | 9.173 / 7.368 |

Values are in bits; confidence intervals are in `Output/bootstrap.csv`. Relative surprisal decreases as SO entropy increases, the reverse of the predicted ranking, and we are using SO entropy calculated by Levshina et al. (2023) rather than the data calculated by ourselves. Δ<sub>ctx</sub> is smaller than Δ<sub>freq</sub> in Bulgarian and Czech but not in Slovene. In all three languages, the preceding text provides more information about the first argument of SO clauses than of OS clauses.

## Requirements

Python 3 with `stanza`, `torch`, `transformers`, `pandas`, and `numpy`:

```
pip install stanza torch transformers pandas numpy
```

Stanza downloads its models for Bulgarian, Czech, and Slovene on first use. The results were produced with Stanza 1.15.0.

## References

- Koehn, P. (2005). Europarl: A parallel corpus for statistical machine translation. *Proceedings of MT Summit X*, 79–86.
- Levshina, N., et al. (2023). Why we need a gradient approach to word order. *Linguistics*, 61(4), 825–883.
- Martins, P. H., et al. (2024). EuroLLM: Multilingual language models for Europe. arXiv:2409.16235.
- Qi, P., et al. (2020). Stanza: A Python natural language processing toolkit for many human languages. *Proceedings of ACL: System Demonstrations*, 101–108.
- Tiedemann, J. (2012). Parallel data, tools and interfaces in OPUS. *Proceedings of LREC 2012*, 2214–2218.
