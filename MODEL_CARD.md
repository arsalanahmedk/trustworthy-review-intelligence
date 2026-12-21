# Model Card — Trustworthy Review Intelligence

- **System:** 4 sentiment classifiers + RAG QA over mobile app reviews (COMP-441 CCP)
- **Group:** Arsalan Ahmed Khan (B23F0001AI019), Mian Umar (B23F0001AI041),
  Asfandyar Anait (B23F0671AI182) — BS Artificial Intelligence, 7th Semester
- **Intended use:** aggregate sentiment and aspect-level Q&A over mobile app
  reviews for app teams; teaching/demo. Human reviewer stays in the loop.
- **Not intended for:** scoring people/groups; automated moderation without
  human review; non-English or other domains without re-evaluation.
- **Training data:** Google Play mobile app reviews, AppReviews corpus
  (Ciurumelea et al. 2017, SEAL UZH) via `sealuzh/app_reviews`;
  4,000 balanced (1-2 stars negative, 4-5 positive);
  no licence stated on the dataset card, raw text not redistributed; splits
  3200/400/400,
  seed 42. Raw text not redistributed.
- **Models:** lexicon (POS+negation); TF-IDF+NB; BiLSTM+Word2Vec (3 seeds);
  `prajjwal1/bert-mini` fine-tuned; `google/flan-t5-small` generator;
  TF-IDF + embedding retrievers.
- **Test macro-F1:** Lexicon (POS+negation) 0.795; TF-IDF + Naive Bayes 0.845; LSTM + Word2Vec 0.855; BERT-mini (fine-tuned) 0.852
- **RAG:** hit-rate@5 TF-IDF 0.60, embedding
  0.47; abstention on unanswerable
  100%; faithfulness
  0.92.
- **Bias/slices:** identity-term deltas in report Section 7; weaker slices:
  negation, mixed sentiment, very long reviews.
- **Privacy:** filter caught 19/20 planted identifiers;
  residual risk from unrecognised name formats.
- **Limitations:** binary labels; English only; 4,000-review
  single-corpus subset;
  transformer single seed; LSTM 128-token truncation; generator answers must
  be citation-checked.
- **Recommended deployment:** shadow mode with human review; monitor slice
  metrics and abstention rate; re-tune threshold before any domain change.
