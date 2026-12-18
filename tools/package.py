"""Build MODEL_CARD.md from results.json and the submission ZIP.
Excludes: .venv, caches, data/ (raw review text), __pycache__."""
import json, os, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = json.load(open(os.path.join(ROOT, "outputs", "results.json")))
M, RAG, pv = R["models"], R["rag"], R["privacy"]
NAMES = {"lexicon": "Lexicon (POS+negation)", "tfidf_nb": "TF-IDF + Naive Bayes",
         "lstm": "LSTM + Word2Vec", "transformer": "BERT-mini (fine-tuned)"}
card = f"""# Model Card — Trustworthy Review Intelligence

- **System:** 4 sentiment classifiers + RAG QA over IMDb + Yelp reviews (COMP-441 CCP)
- **Intended use:** aggregate sentiment and aspect-level Q&A over movie and
  business reviews for analysts; teaching/demo. Human reviewer stays in the loop.
- **Not intended for:** scoring people/groups; automated moderation without
  human review; non-English or other domains without re-evaluation.
- **Training data:** IMDb (Maas et al. 2011) via `stanfordnlp/imdb`
  ({R['dataset']['sources']['imdb']:,}) + Yelp (Zhang et al. 2015) via
  `fancyzhx/yelp_polarity` ({R['dataset']['sources']['yelp']:,});
  {R['dataset']['subset']:,} combined; splits
  {R['dataset']['splits']['train']['n']}/{R['dataset']['splits']['valid']['n']}/{R['dataset']['splits']['test']['n']},
  seed 42. Raw text not redistributed.
- **Models:** lexicon (POS+negation); TF-IDF+NB; BiLSTM+Word2Vec (3 seeds);
  `prajjwal1/bert-mini` fine-tuned; `google/flan-t5-small` generator;
  TF-IDF + embedding retrievers.
- **Test macro-F1:** {'; '.join(f"{NAMES[k]} {M[k]['test']['macro_f1']:.3f}" for k in NAMES)}
- **RAG:** hit-rate@5 TF-IDF {RAG['tfidf_hit_at_5']:.2f}, embedding
  {RAG['embedding_hit_at_5']:.2f}; abstention on unanswerable
  {RAG['abstention_on_unanswerable']:.0%}; faithfulness
  {RAG['mean_faithfulness_word_support']:.2f}.
- **Bias/slices:** identity-term deltas in report Section 7; weaker slices:
  negation, mixed sentiment, very long reviews.
- **Privacy:** filter caught {pv['caught']}/{pv['planted']} planted identifiers;
  residual risk from unrecognised name formats.
- **Limitations:** binary labels; English only; {R['dataset']['subset']:,}-review
  two-domain subset;
  transformer single seed; LSTM 128-token truncation; generator answers must
  be citation-checked.
- **Recommended deployment:** shadow mode with human review; monitor slice
  metrics and abstention rate; re-tune threshold before any domain change.
"""
open(os.path.join(ROOT, "MODEL_CARD.md"), "w").write(card)

EXCLUDE_DIRS = {".venv", ".venv-exp", ".tmp", ".pipcache", ".hf", "data",
                "__pycache__", ".git"}
zip_path = os.path.join(os.path.dirname(ROOT),
                        "trustworthy-review-intelligence-submission.zip")
count = 0
with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in EXCLUDE_DIRS
                       and not d.startswith("frontend-preview")]
        for fn in filenames:
            if fn.endswith((".pyc", ".csv")) and "reviews_cache" in fn:
                continue
            full = os.path.join(dirpath, fn)
            arc = os.path.join("trustworthy-review-intelligence",
                               os.path.relpath(full, ROOT))
            z.write(full, arc); count += 1
print(f"MODEL_CARD.md written; ZIP {zip_path} with {count} files, "
      f"{os.path.getsize(zip_path)/1e6:.1f} MB")
