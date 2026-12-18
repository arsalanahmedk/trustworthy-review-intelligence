# Trustworthy Review Intelligence

**COMP-441 Natural Language Processing — Complex Computing Problem (CCP)**
Sentiment analysis + retrieval-augmented question answering over IMDb movie
reviews + Yelp business reviews, audited for accuracy, bias, privacy and
faithfulness.
Instructor: Dr. Arslan Ali Raza · Fall 2026 (BSAI / BSCS)

**Live demo:** https://arsalanahmedk.github.io/trustworthy-review-intelligence/

## What it does

1. **Four sentiment classifiers** on the same held-out test set:
   lexicon (POS weighting + negation handling), TF-IDF + Naive Bayes,
   BiLSTM over Word2Vec embeddings (3 seeds), fine-tuned BERT-mini.
2. **N-gram language model** perplexity on validation vs test (distribution check).
3. **RAG question answering**: TF-IDF retriever vs Word2Vec-embedding
   retriever over training reviews only, `google/flan-t5-small` generator that
   answers only from retrieved evidence, programmatic citations, and
   abstention when evidence is missing.
4. **Responsible AI audit**: per-slice metrics, identity-term bias probe,
   regex + NER privacy filter measured on synthetic PII, ablations,
   categorised error analysis, one-page model card.
5. **Web demo** (`frontend/index.html`): sentiment analyser, ask-the-reviews
   RAG demo with citations/abstention, privacy filter demo.

## Dataset

Two public corpora, combined so cross-domain generalisation is measured
rather than assumed (the CCP recommends one corpus of 2,000–5,000 reviews;
this project uses two of ~4,000 each):

- **IMDb movie reviews** (Maas et al. 2011) via Hugging Face
  `stanfordnlp/imdb`, official train split — 3,999 reviews after
  de-duplication (one exact duplicate pair removed).
- **Yelp business reviews** (Zhang et al. 2015) via Hugging Face
  `fancyzhx/yelp_polarity`, train split — 4,000 balanced reviews
  (1–2 stars negative, 3–4 stars positive, verified from the dataset card).

Both sources go through the same cleaning pipeline (entity unescape,
HTML/URL stripping, minimum length, exact-duplicate removal within and
across sources). The combined 7,999-review corpus is split stratified
80:10:10 by source+label (seed 42) into train/validation/test
(6,399 / 800 / 800; test = 400 IMDb + 400 Yelp).
Raw review text is **not** redistributed in this package — the code downloads
it at run time; only review IDs and split membership are included.

## Run it

```bash
pip install -r requirements.txt
python src/run_all.py          # full pipeline -> outputs/, figures/
python src/evaluate.py         # independent verification from output files
python tests/test_pipeline.py  # unit + format tests
```

Or open `notebooks/trustworthy_review_intelligence.ipynb` and run all cells —
it calls the same stage functions as `src/run_all.py` and reproduces the same
outputs (fixed seed 42). Full run is well under 60 minutes on a single CPU
machine. First run downloads the dataset, `prajjwal1/bert-mini`,
`google/flan-t5-small` and the spaCy `en_core_web_sm` model
(`python -m spacy download en_core_web_sm`).

Frontend demo: open `frontend/index.html` in a browser (or
`python -m http.server` inside `frontend/`).

## Submission contents

| Path | Contents |
|---|---|
| `report/report.pdf` | Project report (incl. model card, contribution table) |
| `presentation/slides.pptx` | 12-slide presentation |
| `notebooks/trustworthy_review_intelligence.ipynb` | Executed end-to-end notebook |
| `src/tri.py` | Core pipeline stages |
| `src/run_all.py` | Orchestration + figures + results.json |
| `src/evaluate.py` | Recompute all metrics from output files (Annex A) |
| `outputs/split_ids.csv` | review_id, split |
| `outputs/predictions.csv` | review_id, model, seed, true_label, predicted_label |
| `outputs/retrieval.csv` | question_id, retriever, rank, review_id |
| `outputs/qa_eval.json` | 20 questions, answerable flags, gold review IDs |
| `outputs/answers.json` | answers, cited review IDs, abstained flags |
| `outputs/results.json` | every number quoted in the report |
| `figures/` | model comparison, confusion matrices, perplexity, retrieval |
| `frontend/` | web demo (English UI) |
| `tests/` | unit + output-format tests |
| `requirements.txt` | pinned library versions |

## Acknowledgements

Datasets: Maas et al. (2011) via Hugging Face `stanfordnlp/imdb`;
Zhang et al. (2015) via Hugging Face `fancyzhx/yelp_polarity`.
Pre-trained models: `prajjwal1/bert-mini` and `google/flan-t5-small`
(Apache-2.0), spaCy `en_core_web_sm` (MIT). An AI coding assistant helped
generate and debug code, the frontend and draft documentation under the
group's direction; all results were verified by running the notebook and
`src/evaluate.py`, and the group is responsible for explaining the work.
