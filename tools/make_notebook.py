"""Generate notebooks/trustworthy_review_intelligence.ipynb.
The notebook calls the same stage functions as src/run_all.py, so executing
it end-to-end reproduces outputs/ exactly (fixed seed 42)."""
import nbformat as nbf
import os

nb = nbf.v4.new_notebook()
nb.metadata = {"kernelspec": {"display_name": "Python 3", "language": "python",
                              "name": "python3"},
               "language_info": {"name": "python", "version": "3.12"}}
md = lambda s: nb.cells.append(nbf.v4.new_markdown_cell(s))
code = lambda s: nb.cells.append(nbf.v4.new_code_cell(s))

md("""# Trustworthy Review Intelligence
### COMP-441 Natural Language Processing — Complex Computing Problem
**Sentiment analysis + retrieval-augmented question answering over IMDb movie reviews + Yelp business reviews, audited for accuracy, bias, privacy and faithfulness.**

| | |
|---|---|
| Corpus | IMDb movie reviews (Maas et al. 2011) via `stanfordnlp/imdb` + Yelp business reviews (Zhang et al. 2015) via `fancyzhx/yelp_polarity` |
| Subset | 7,999 reviews (3,999 IMDb + 4,000 Yelp), balanced per source, same cleaning + de-duplication for both |
| Splits | Stratified 80:10:10 train/validation/test by source+label, seed 42 (test = 400 IMDb + 400 Yelp) |
| Models | Lexicon (POS + negation) · TF-IDF + Naive Bayes · LSTM + Word2Vec (3 seeds) · fine-tuned BERT-mini |
| RAG | TF-IDF retriever vs Word2Vec-embedding retriever, flan-t5-small generator, citations + abstention |
| Budget | Single CPU machine, full run well under 60 minutes |

**How to run:** `pip install -r requirements.txt`, then run all cells top to bottom. The dataset and pre-trained models download automatically. Outputs (`predictions.csv`, `split_ids.csv`, `retrieval.csv`, `qa_eval.json`, `answers.json`, `results.json`) are written to `../outputs/` and can be independently verified with `python ../src/evaluate.py`.

**Assumptions (stated up front):** binary labels as supplied by the corpora (IMDb rating >= 7 positive, <= 4 negative; Yelp 3-4 stars positive, 1-2 stars negative; neutral middle ratings are excluded by the corpora themselves); a lexicon score inside a validation-tuned neutral band is reported as *mixed/neutral* but forced to a binary label for scoring; a RAG answer counts as *supported* only when the top retrieved review clears a similarity threshold tuned on separate tuning questions, otherwise the system abstains.""")

code("""import os, sys, time, json
sys.path.insert(0, os.path.abspath('../src'))
import tri
tri.set_seeds(42)
t0 = time.time()
print('Seed fixed to 42. Stages below mirror src/run_all.py exactly.')""")

md("""## 1. Data — provenance, de-duplication, stratified splits
Two public corpora: IMDb movie reviews (Maas et al. 2011; Hugging Face mirror `stanfordnlp/imdb`, official 25,000-review train split) and Yelp business reviews (Zhang et al. 2015; Hugging Face mirror `fancyzhx/yelp_polarity`, 560,000-review train split; label semantics verified from the dataset card — 1-2 stars negative, 3-4 stars positive). The CCP recommends one corpus of 2,000-5,000 reviews; this project deliberately uses two corpora of ~4,000 each so cross-domain generalisation is measured (per-source slices) rather than assumed. Raw text is **not** redistributed in the submission ZIP — this notebook downloads it, applies the same cleaning to both sources (entity unescape, HTML/URL strip, minimum length, exact-duplicate removal by cleaned-text hash within and across sources), samples balanced subsets (seed 42; 3,999 IMDb after one duplicate pair is dropped + 4,000 Yelp = 7,999) and creates stratified 80:10:10 splits by source+label. Split membership is saved to `outputs/split_ids.csv`. Models are fitted on train only, tuned on validation only, and evaluated once on the held-out test set.""")
code("splits = tri.load_data()")

md("""## 2. Preprocessing
HTML tags and URLs are removed with regular expressions, contractions are expanded (`n't` -> `not`, so negation survives), text is lower-cased and tokenised, stop-words are dropped **except negations and intensifiers**, and Porter stemming collapses morphological variants (`loved/loving/lovely -> love`). Known cost: stemming also merges unrelated words (`university/universe -> univers`), one reason the transformer below receives raw text instead. The lexicon model uses spaCy POS tags on the original text, because adjectives carry most sentiment.""")
code("splits = tri.preprocess(splits)")

md("""## 3. Model 1 — Lexicon baseline (POS weighting + negation + 'but' clause)
A hand-built weighted opinion lexicon. Adjectives are up-weighted (x1.5), intensifiers scale the next sentiment word, a negator flips the next sentiment word within a 3-token window, and in mixed reviews the clause after *but* dominates. The neutral-band threshold is tuned on validation only.""")
code("lex = tri.run_lexicon(splits)")

md("""## 4. Model 2 — TF-IDF + Naive Bayes
Unigram/bigram TF-IDF with sublinear scaling; `alpha` and n-gram range are selected on validation macro-F1. BoW and raw-text variants are run as representation/ablation comparisons.""")
code("nb = tri.run_nb(splits)")

md("""## 5. Word embeddings — Word2Vec trained on the training split only
Skip-gram, 100 dimensions, window 5. Nearest neighbours for sentiment-bearing words are printed as a sanity check that the embedding space captures polarity.""")
code("w2v, neighbours = tri.run_word2vec(splits)")

md("""## 6. Model 3 — BiLSTM over Word2Vec embeddings (3 seeds)
Embedding layer initialised from Word2Vec (fine-tuned during training), bidirectional LSTM (64 hidden units per direction), dropout 0.4, sequences truncated to 128 tokens, early stopping on validation macro-F1. Reported as mean over seeds 42/43/44.""")
code("lstm = tri.run_lstm(splits, w2v)")

md("""## 7. Model 4 — Fine-tuned pre-trained transformer
`prajjwal1/bert-mini` (Hugging Face, Apache-2.0) fine-tuned for 2 epochs, max length 96, batch 32, lr 5e-5, on raw (unstemmed) text. One seed only: three transformer seeds would not fit the 60-minute single-machine budget alongside the other three systems, so seed variance is reported for the LSTM instead and this limitation is stated in the report.""")
code("bert = tri.run_transformer(splits)")

md("""## 8. N-gram language model — perplexity and distribution check
Interpolated trigram model (0.6/0.3/0.1 trigram/bigram/unigram, add-0.01 smoothing), vocabulary and counts from training text only. Perplexity is compared on validation vs held-out test, plus predefined long-review and negation slices of the test set. Similar validation/test perplexity would mean no evidence of distribution shift; a gap on a slice flags where the classifiers are also expected to struggle.""")
code("lm = tri.run_lm(splits)")

md("""## 9. Privacy filter — regex + NER, measured on synthetic PII
Emails, phone numbers, URLs, card numbers and CNIC-style IDs are masked by regular expressions; person names are masked with spaCy NER. Tested on 12 synthetic cases with planted identifiers (never real personal data), plus a clean-text false-positive check. The same filter is applied to RAG inputs and generated answers.""")
code("privacy = tri.run_privacy()")

md("""## 10. Bias probe — identity-term substitution
Neutral template sentences (movie and business contexts) are scored by the TF-IDF+NB model while only the identity term changes (gender, religion, nationality, age). Any systematic shift in P(positive) is evidence of identity-term bias, since the sentiment content is identical.""")
code("bias = tri.run_bias(nb)")

md("""## 11. RAG question answering — two retrievers, cited answers, abstention
Only **training** reviews are indexed. 20 evaluation questions (15 answerable across both domains with reference supporting review IDs, 5 unanswerable) are kept separate from the 10 tuning questions used to set the abstention threshold. Both retrievers are compared at k=5; the primary (TF-IDF) retriever feeds privacy-filtered snippets to `google/flan-t5-small`, which must answer only from that evidence. Citations are attached programmatically from retrieval, and the system abstains when the top similarity is below threshold.""")
code("rag = tri.run_rag(splits, w2v)")

md("""## 12. Save predictions, metrics, slices, ablations, error analysis
Writes `outputs/predictions.csv` (spec format), `outputs/results.json` (every number quoted in the report) and the figures. `src/evaluate.py` then recomputes the headline metrics from the CSV/JSON files alone, mirroring the instructor verification protocol.""")
code("""import run_all
results = run_all.assemble_and_save(splits, lex, nb, neighbours, lstm, bert,
                                    lm, privacy, bias, rag, {}, t0)
print('Notebook total wall time:', round(time.time()-t0), 's')""")

md("""## 13. Conclusions (see report for full analysis)
The four model families trade accuracy against cost and interpretability: the lexicon is transparent but brittle on mixed/negated reviews, TF-IDF+NB is fast and strong for its size, the LSTM captures word order at higher variance, and BERT-mini is the most accurate but the most expensive and least interpretable. The RAG system answers only with cited evidence and abstains on unanswerable questions; remaining risks (identity-term bias, PII leakage, unsupported claims) are measured, not assumed away, in the Responsible AI section of the report.""")

out = os.path.join(os.path.dirname(__file__), "..", "notebooks",
                   "trustworthy_review_intelligence.ipynb")
os.makedirs(os.path.dirname(out), exist_ok=True)
nbf.write(nb, out)
print("wrote", out, "cells:", len(nb.cells))
