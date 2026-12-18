# Model Card — Trustworthy Review Intelligence

- **System:** 4 sentiment classifiers + RAG QA over IMDb + Yelp reviews (COMP-441 CCP)
- **Intended use:** aggregate sentiment and aspect-level Q&A over movie and
  business reviews for analysts; teaching/demo. Human reviewer stays in the loop.
- **Not intended for:** scoring people/groups; automated moderation without
  human review; non-English or other domains without re-evaluation.
- **Training data:** IMDb (Maas et al. 2011) via `stanfordnlp/imdb`
  (3,999) + Yelp (Zhang et al. 2015) via
  `fancyzhx/yelp_polarity` (4,000);
  7,999 combined; splits
  6399/800/800,
  seed 42. Raw text not redistributed.
- **Models:** lexicon (POS+negation); TF-IDF+NB; BiLSTM+Word2Vec (3 seeds);
  `prajjwal1/bert-mini` fine-tuned; `google/flan-t5-small` generator;
  TF-IDF + embedding retrievers.
- **Test macro-F1:** Lexicon (POS+negation) 0.749; TF-IDF + Naive Bayes 0.869; LSTM + Word2Vec 0.820; BERT-mini (fine-tuned) 0.784
- **RAG:** hit-rate@5 TF-IDF 0.33, embedding
  0.53; abstention on unanswerable
  100%; faithfulness
  0.39.
- **Bias/slices:** identity-term deltas in report Section 7; weaker slices:
  negation, mixed sentiment, very long reviews.
- **Privacy:** filter caught 19/20 planted identifiers;
  residual risk from unrecognised name formats.
- **Limitations:** binary labels; English only; 7,999-review
  two-domain subset;
  transformer single seed; LSTM 128-token truncation; generator answers must
  be citation-checked.
- **Recommended deployment:** shadow mode with human review; monitor slice
  metrics and abstention rate; re-tune threshold before any domain change.
