# Trustworthy Review Intelligence

**COMP-441 Natural Language Processing — Complex Computing Problem (CCP)**
Sentiment analysis + retrieval-augmented question answering over Google
Play mobile app reviews, audited for accuracy, bias, privacy and
faithfulness.
Instructor: Dr. Arslan Ali Raza · Fall 2026 (BSAI / BSCS)

Group (BS Artificial Intelligence, 7th Semester): Arsalan Ahmed Khan
(B23F0001AI019), Mian Umar (B23F0001AI041), Asfandyar Anait (B23F0671AI182).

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

One public corpus, as the CCP recommends (2,000–5,000 reviews):

- **Google Play mobile app reviews** — AppReviews corpus (Ciurumelea et al.
  2017, SEAL, University of Zurich) via Hugging Face `sealuzh/app_reviews`:
  288,065 user reviews with 1–5 star ratings for 395 Android apps.
  No licence is stated on the dataset card, so raw review text is **not**
  redistributed in this package — the code downloads it at run time; only
  review IDs and split membership are included.

Labels are derived from stars (1–2 = negative, 4–5 = positive, 3-star
neutral dropped). Filters, identical for both classes: minimum 50
characters, at least 90% ASCII (English), exact-duplicate removal by
cleaned-text hash. Balanced 4,000-review subset (2,000 per class, seed 42),
split stratified 80:10:10 by label (3,200 / 400 / 400).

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

Dataset: Ciurumelea et al. (2017), AppReviews corpus (SEAL, University of
Zurich) via Hugging Face `sealuzh/app_reviews`.
Pre-trained models: `prajjwal1/bert-mini` and `google/flan-t5-small`
(Apache-2.0), spaCy `en_core_web_sm` (MIT). An AI coding assistant helped
generate and debug code, the frontend and draft documentation under the
group's direction; all results were verified by running the notebook and
`src/evaluate.py`, and the group is responsible for explaining the work.
