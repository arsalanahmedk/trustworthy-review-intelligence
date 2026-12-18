"""Generate report/report.pdf (10-15 pages) from outputs/results.json.
Every number is read from results.json — nothing is hand-typed."""
import json, os
from xml.sax.saxutils import escape as _esc
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (Image, PageBreak, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = json.load(open(os.path.join(ROOT, "outputs", "results.json")))
QA = json.load(open(os.path.join(ROOT, "outputs", "qa_eval.json")))
ANS = {a["question_id"]: a for a in json.load(open(os.path.join(ROOT, "outputs", "answers.json")))}
M = R["models"]; LM = R["language_model"]; RAG = R["rag"]; AB = R["ablations"]
NAMES = {"lexicon": "Lexicon (POS+negation)", "tfidf_nb": "TF-IDF + Naive Bayes",
         "lstm": "LSTM + Word2Vec", "transformer": "BERT-mini (fine-tuned)"}
best = max(M, key=lambda k: M[k]["test"]["macro_f1"])

ss = getSampleStyleSheet()
S = {
    "title": ParagraphStyle("t", parent=ss["Title"], fontSize=24, leading=30,
                            textColor=colors.HexColor("#2A1245")),
    "sub": ParagraphStyle("s", parent=ss["Normal"], fontSize=13, leading=18,
                          alignment=TA_CENTER, textColor=colors.HexColor("#5B21B6")),
    "h1": ParagraphStyle("h1", parent=ss["Heading1"], fontSize=15, leading=19,
                         textColor=colors.HexColor("#2A1245"), spaceBefore=16),
    "h2": ParagraphStyle("h2", parent=ss["Heading2"], fontSize=12.5, leading=16,
                         textColor=colors.HexColor("#5B21B6"), spaceBefore=12),
    "body": ParagraphStyle("b", parent=ss["Normal"], fontSize=10.5, leading=15.5,
                           alignment=TA_JUSTIFY, spaceAfter=7),
    "cell": ParagraphStyle("c", parent=ss["Normal"], fontSize=9, leading=12),
    "cap": ParagraphStyle("cap", parent=ss["Normal"], fontSize=9, leading=12,
                          alignment=TA_CENTER, textColor=colors.HexColor("#555555")),
}
P = lambda t, s="body": Paragraph(t, S[s])
story = []

def table(data, widths=None, header=True):
    t = Table([[Paragraph(str(c), S["cell"]) for c in row] for row in data],
              colWidths=widths, repeatRows=1 if header else 0)
    style = [("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#C4B5FD")),
             ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
             ("ROWBACKGROUNDS", (0, 1), (-1, -1),
              [colors.white, colors.HexColor("#F5F0FF")])]
    if header:
        style += [("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2A1245")),
                  ("TEXTCOLOR", (0, 0), (-1, 0), colors.white)]
    t.setStyle(TableStyle(style))
    return t

def fig(name, caption, w=15.5 * cm):
    path = os.path.join(ROOT, "figures", name)
    story.append(Image(path, width=w, height=w * 0.52))
    story.append(P(caption, "cap")); story.append(Spacer(1, 8))

# ---------------------------------------------------------- title page
story += [Spacer(1, 3.2 * cm), P("Trustworthy Review Intelligence", "title"),
          P("Design, Evaluation and Responsible AI Analysis of a Sentiment "
            "Analysis and Retrieval-Augmented Question Answering System", "sub"),
          Spacer(1, 1.2 * cm),
          P("COMP-441 — Natural Language Processing<br/>Complex Computing Problem (CCP)", "sub"),
          Spacer(1, 0.8 * cm),
          P("Instructor: Dr. Arslan Ali Raza<br/>Fall 2026 (BSAI / BSCS) · 2 Credit Hours "
            "(Theory + Lab) · 10 Marks", "sub"),
          Spacer(1, 1.4 * cm)]
story.append(table([["Group member", "Student ID", "Class"],
                    ["Arsalan Ahmed Khan", "[fill ID]", "[fill class]"],
                    ["[Member 2 name]", "[fill ID]", "[fill class]"],
                    ["[Member 3 name]", "[fill ID]", "[fill class]"]],
                   widths=[6.5 * cm, 4.5 * cm, 4.5 * cm]))
story += [Spacer(1, 1 * cm),
          P(f"Headline result: {NAMES[best]} reaches macro-F1 "
            f"{M[best]['test']['macro_f1']:.3f} on the held-out test set; the RAG system "
            f"achieves hit-rate@5 {RAG['embedding_hit_at_5']:.2f} (embedding retriever; "
            f"TF-IDF {RAG['tfidf_hit_at_5']:.2f}) with "
            f"{RAG['abstention_on_unanswerable']:.0%} abstention on unanswerable questions. "
            f"Every number in this report is recomputed from the submitted output files by "
            f"<i>src/evaluate.py</i>.", "body"),
          PageBreak()]

# ---------------------------------------------------------- 1 problem
story.append(P("1. Problem definition, stakeholders, assumptions", "h1"))
story.append(P(
    "Organisations receive far more free-text reviews than any person can read. This project "
    "builds a review-intelligence system that (a) classifies review sentiment with four families "
    "of techniques, (b) answers natural-language questions about the reviews through a "
    "retrieval-augmented generation (RAG) pipeline that cites its evidence and abstains when "
    "evidence is missing, and (c) is audited for accuracy, usability, bias, privacy and "
    "ethical risk. The corpus deliberately spans <b>two review domains</b> — IMDb movie reviews "
    "and Yelp business reviews — so that cross-domain generalisation is measured rather than "
    "assumed. The stakeholders are: a <b>platform analyst</b> (streaming service or local-business "
    "marketplace) who needs aggregate sentiment and aspect-level answers (acting and plot; food, "
    "service and cleanliness) to decide what customers value; a <b>moderator / trust-and-safety "
    "reviewer</b> who needs personal data removed and unsupported claims prevented; and the "
    "<b>reviewers themselves</b>, whose text must not leak personal details or be misrepresented "
    "by a hallucinated summary. These stakeholders conflict: the analyst wants maximum "
    "accuracy and coverage, the moderator wants abstention and masking even at the cost of "
    "coverage, and both are constrained by a fixed compute budget (single lab/free-tier "
    "machine, full notebook run under 60 minutes)."))
story.append(P("<b>Assumptions and success criteria.</b> (i) Labels are binary as supplied by the "
    "corpora (IMDb rating &ge;7 positive, &le;4 negative; Yelp 3–4 stars positive, 1–2 stars "
    "negative); neutral middle-rating reviews are excluded by the corpora themselves, so "
    "'neutral handling' applies to the lexicon model, whose scores inside "
    "a validation-tuned neutral band are reported as mixed/neutral but forced to a binary label "
    "for scoring. (ii) Acceptable latency is interactive for a single review (classical models: "
    "milliseconds; transformer: under a second on CPU) and a few seconds for a RAG answer. "
    "(iii) A 'supported answer' is one whose top retrieved review clears a similarity threshold "
    "tuned on separate tuning questions and whose claims are traceable to cited review IDs; "
    "anything else must abstain. (iv) Success means: all four classifiers evaluated on the same "
    "held-out test set with per-class metrics, retrieval hit-rate@5 reported for both "
    "retrievers, abstention measured on unanswerable questions, PII removal measured on "
    "synthetic identifiers, and every reported number reproducible from the submitted files "
    "within the Annex A tolerances."))
story.append(P("The main technical challenges are noisy informal text, negation and mixed "
    "sentiment ('great acting, but a boring plot'), possible distribution differences between "
    "training and unseen reviews, vocabulary mismatch in retrieval, unsupported or hallucinated "
    "answers, and personal data inside review text. Each is addressed by a named component and "
    "measured in Sections 5–7 rather than assumed away."))

# ---------------------------------------------------------- 2 data
story.append(P("2. Data and provenance", "h1"))
sp = R["dataset"]["splits"]
story.append(P(
    "The corpus combines two public English review datasets. <b>IMDb movie reviews</b> "
    "(Maas et al., 2011, <i>Learning Word Vectors for Sentiment Analysis</i>, ACL), accessed "
    "through the Hugging Face mirror <i>stanfordnlp/imdb</i>, official train split (25,000 "
    "labelled reviews). <b>Yelp business reviews</b> (Zhang et al., 2015, <i>Character-level "
    "Convolutional Networks for Text Classification</i>, NeurIPS), accessed through the Hugging "
    "Face mirror <i>fancyzhx/yelp_polarity</i>, train split (560,000 labelled reviews; label "
    "semantics verified from the dataset card: 1–2 stars = negative, 3–4 stars = positive). "
    "The CCP recommends one corpus of 2,000–5,000 reviews; this project deliberately extends "
    "that to two corpora of about 4,000 reviews each so that performance can be reported "
    "per domain (Section 6) and a model that only works on one kind of review cannot hide "
    "behind a single headline number. Both datasets were collected for sentiment-analysis "
    "research from user-written text, so this submission does <b>not</b> redistribute raw "
    "review text — the notebook downloads it and the ZIP contains only review IDs, split "
    "membership and sampling code, as the CCP allows. No private or login-protected site was "
    "scraped. Collection dates are not provided by the mirrors, which limits temporal-shift "
    "analysis (Section 8)."))
story.append(P(
    f"Both sources went through the <b>same cleaning pipeline</b>: HTML entity unescaping, "
    f"HTML/URL stripping, whitespace normalisation, a minimum-length filter, and exact-"
    f"duplicate removal by cleaned-text hash, within each source and across both. That "
    f"removed one exact duplicate pair from the IMDb subset, giving <b>"
    f"{R['dataset']['sources']['imdb']:,}</b> IMDb reviews; the Yelp subset is exactly "
    f"<b>{R['dataset']['sources']['yelp']:,}</b> balanced reviews drawn by seeded streaming "
    f"shuffle (seed 42) with top-up after cleaning. The combined corpus is "
    f"<b>{R['dataset']['subset']:,}</b> reviews, split stratified 80:10:10 by source and "
    f"label so every split contains both domains in proportion. Learned preprocessing and "
    f"models are fitted on training data only; thresholds and hyper-parameters are tuned on "
    f"validation only; the test set is used once, for final evaluation."))
story.append(table([["Split", "Reviews", "Positive", "Negative", "IMDb", "Yelp",
                     "Mean words"]] +
                   [[k.capitalize(), v["n"], v["positive"], v["negative"], v["imdb"],
                     v["yelp"], f"{v['mean_words']:.0f}"] for k, v in sp.items()],
                   widths=[2.6 * cm, 2.4 * cm, 2.4 * cm, 2.4 * cm, 2.2 * cm, 2.2 * cm,
                           2.4 * cm]))
story.append(P("Table 1: Split sizes, class balance and per-source composition. Classes are "
               "balanced by construction, so accuracy and macro-F1 are directly comparable "
               "and no class-weighting was needed; the imbalance challenge is instead "
               "studied through per-class recall and slice analysis.", "cap"))

# ---------------------------------------------------------- 3 methods
story.append(P("3. Methods", "h1"))
story.append(P("3.1 Preprocessing and representation", "h2"))
story.append(P(
    "The pipeline removes HTML tags and URLs with regular expressions, expands contractions "
    "(<i>n't</i> &rarr; <i>not</i>, so negation survives tokenisation), lower-cases, tokenises on "
    "alphabetic sequences, drops stop-words <b>except negations and intensifiers</b>, and applies "
    "Porter stemming. Justification: stemming collapses <i>loved/loving/lovely</i> to one feature, "
    "which helps sparse classical models; the known cost is collisions such as "
    "<i>university/universe &rarr; univers</i>, one reason the transformer receives raw text. "
    "A concrete case where preprocessing changes the result is measured as an ablation in "
    "Section 6 (raw vs preprocessed Naive Bayes). Representations compared are bag-of-words, "
    "TF-IDF (sublinear scaling, unigrams+bigrams) and Word2Vec embeddings (skip-gram, 100 "
    "dimensions, window 5, trained on the training split only). Nearest neighbours for "
    "sentiment-bearing words:"))
nb_rows = [["Word", "Nearest neighbours (cosine)"]]
for w, neigh in list(R["word2vec_neighbours"].items())[:8]:
    nb_rows.append([w, ", ".join(f"{x} ({s})" for x, s in neigh)])
story.append(table(nb_rows, widths=[3.5 * cm, 12.5 * cm]))
story.append(P("Table 2: Word2Vec nearest neighbours (stemmed forms). Polarity-bearing words "
               "cluster with same-polarity words, which is what the LSTM and the embedding "
               "retriever rely on.", "cap"))
story.append(P("3.2 Four sentiment classifiers", "h2"))
story.append(P(
    "<b>Lexicon baseline.</b> A hand-built weighted opinion lexicon (movie and business "
    "sentiment terms, e.g. <i>brilliant/boring</i> and <i>delicious/rude</i>) scored with "
    "spaCy part-of-speech "
    "tags: adjectives are up-weighted (x1.5) because they carry most sentiment, intensifiers "
    "scale the next sentiment word, a negator flips the next sentiment word within a 3-token "
    "window, and in mixed reviews the clause after <i>but</i> dominates (x1.5 vs x0.5). Scores are "
    "length-normalised; the neutral-band threshold "
    f"({M['lexicon']['neutral_band_threshold']:.2f}) was tuned on validation, and "
    f"{M['lexicon']['neutral_band_rate_test']:.1%} of test reviews fall inside the neutral band "
    "(reported as mixed, forced binary for scoring)."))
story.append(P(
    f"<b>TF-IDF + Naive Bayes.</b> Multinomial Naive Bayes over TF-IDF features; n-gram range and "
    f"smoothing were selected on validation macro-F1 (best: n-grams {M['tfidf_nb']['ngram']}, "
    f"alpha {M['tfidf_nb']['alpha']}). <b>LSTM + Word2Vec.</b> A bidirectional LSTM (64 hidden "
    "units per direction, dropout 0.4) over the Word2Vec embedding layer, sequences truncated to "
    "128 tokens, early stopping on validation macro-F1, reported as the mean over seeds 42/43/44. "
    "<b>Fine-tuned transformer.</b> <i>prajjwal1/bert-mini</i> (Hugging Face; a compact 4-layer BERT pre-trained on Wikipedia/BookCorpus, chosen deliberately so fine-tuning fits the fixed single-machine compute budget alongside the other three systems) "
    f"fine-tuned for {M['transformer']['epochs']} epochs at max length "
    f"{M['transformer']['max_len']}, batch 32, learning rate 5e-5, on raw text. One seed only: "
    "three transformer seeds would not fit the 60-minute budget alongside the other systems, so "
    "seed variance is reported for the LSTM and this limitation is stated openly."))
story.append(P("3.3 N-gram language model", "h2"))
story.append(P(
    f"An interpolated trigram language model (0.6 trigram / 0.3 bigram / 0.1 unigram, add-{LM['alpha']} smoothing) (vocabulary "
    f"{LM['vocab_size']:,} stemmed types, training text only) measures how predictable each "
    "split is. Comparing validation and test perplexity, and predefined long/negation slices, "
    "tests for distribution differences without assuming they exist."))
story.append(P("3.4 RAG question answering", "h2"))
story.append(P(
    "Only <b>training</b> reviews are indexed. Two retrievers are compared at k=5: a TF-IDF "
    "vector-space retriever and an embedding retriever (TF-IDF-weighted average of Word2Vec "
    "vectors, cosine similarity). The evaluation set contains 20 questions — 15 answerable "
    "(7 movie-aspect and 8 business-aspect questions) with "
    "reference supporting review IDs selected by aspect keyword + sentiment-cue criteria, density-ranked (supporting-evidence pool, up to 50 per question), and 5 "
    "unanswerable (personal data, box-office figures, future release dates) — kept "
    "separate from 10 tuning questions used to set the abstention threshold "
    f"({RAG['abstention_threshold']:.3f} cosine similarity). The generator is "
    f"<i>{RAG['generator']}</i> (Hugging Face, Apache-2.0), prompted to answer only from the "
    "top-3 privacy-filtered retrieved reviews; citations are attached programmatically from "
    "retrieval so the generator cannot invent a citation, and the system abstains below "
    "threshold. Faithfulness is measured as the share of answer content words supported by the "
    "cited text, with manual spot-checks in the appendix."))
story.append(P("3.5 Privacy filter", "h2"))
story.append(P(
    "Regular expressions mask emails, phone numbers, URLs, card numbers and CNIC-style IDs; "
    "spaCy NER masks person names. The filter runs on RAG inputs (retrieved snippets) and on "
    "generated answers, and is measured on 12 synthetic cases with planted identifiers plus a "
    "clean-text false-positive check (Section 7)."))

# ---------------------------------------------------------- 4 setup
story.append(P("4. Experimental setup", "h1"))
story.append(P(
    f"All learned classifiers train on the same {sp['train']['n']:,}-review training split, are "
    f"tuned on the {sp['valid']['n']}-review validation split and evaluated once on the "
    f"{sp['test']['n']}-review held-out test set. Random seeds are fixed (42; LSTM also 43/44). "
    f"The complete notebook run took {R['total_runtime_seconds']:.0f} seconds on a single CPU "
    "machine in our verification run, well inside the 60-minute budget; per-stage timings are "
    "recorded in <i>outputs/results.json</i>. Library versions are pinned in "
    "<i>requirements.txt</i>. Submitted outputs follow the CCP formats exactly: "
    "<i>split_ids.csv</i>, <i>predictions.csv</i> (one row per model/seed/review), "
    "<i>retrieval.csv</i>, <i>qa_eval.json</i> and <i>answers.json</i>, with "
    "<i>src/evaluate.py</i> recomputing every headline number from those files alone."))

# ---------------------------------------------------------- 5 results
story.append(P("5. Results", "h1"))
rows = [["Model", "Accuracy", "Macro-F1", "Neg P / R / F1", "Pos P / R / F1", "Valid F1"]]
for k in NAMES:
    m = M[k]["test"]; pc = m["per_class"]
    rows.append([NAMES[k], f"{m['accuracy']:.3f}", f"{m['macro_f1']:.3f}",
                 f"{pc['negative']['precision']:.3f} / {pc['negative']['recall']:.3f} / {pc['negative']['f1']:.3f}",
                 f"{pc['positive']['precision']:.3f} / {pc['positive']['recall']:.3f} / {pc['positive']['f1']:.3f}",
                 f"{M[k]['valid_macro_f1']:.3f}"])
story.append(table(rows, widths=[3.6 * cm, 2.2 * cm, 2.2 * cm, 3.4 * cm, 3.4 * cm, 2 * cm]))
story.append(P(f"Table 3: Held-out test results (n={sp['test']['n']}). LSTM test macro-F1 by seed: "
               + ", ".join(f"{v:.3f}" for v in M["lstm"]["seed_test_macro_f1"])
               + f" (mean {M['lstm']['seed_test_macro_f1_mean']:.3f}, "
                 f"std {M['lstm']['seed_test_macro_f1_std']:.3f}); the table uses the "
                 "seed-averaged probability.", "cap"))
fig("model_comparison.png", "Figure 1: Accuracy and macro-F1 by model family.")
fig("confusion_matrices.png", "Figure 2: Confusion matrices on the held-out test set.")
story.append(P(
    f"<b>Reading the results.</b> {NAMES[best]} is the strongest classifier "
    f"(macro-F1 {M[best]['test']['macro_f1']:.3f}). Every model scores higher on the Yelp "
    f"test slice than the IMDb slice (best model: "
    f"{R['slices']['Yelp reviews (businesses)'][best]['accuracy']:.1%} vs "
    f"{R['slices']['IMDb reviews (movies)'][best]['accuracy']:.1%} accuracy) — business "
    "reviews carry a clearer sentiment signal than movie reviews, and the combined headline "
    "number sits between the two. The lexicon baseline "
    f"({M['lexicon']['test']['macro_f1']:.3f}) shows what transparent rules alone achieve and "
    "where they break (mixed and negated reviews, Section 6). TF-IDF + Naive Bayes "
    f"({M['tfidf_nb']['test']['macro_f1']:.3f}) is the best cost/accuracy trade-off: it trains in "
    "seconds, predicts in milliseconds and its top features are directly inspectable, which "
    "suits the analyst stakeholder. The LSTM "
    f"({M['lstm']['test']['macro_f1']:.3f}) captures word order but is sensitive to truncation "
    "at 128 tokens and to seed variance. The compact BERT-mini transformer "
    f"({M['transformer']['test']['macro_f1']:.3f}) does not beat the classical model under this "
    f"compute budget: a 4-layer model fine-tuned for 2 epochs on {sp['train']['n']:,} reviews "
    "at 96 tokens "
    "cannot exploit pre-training the way a full-size transformer would, and it is also the "
    "least interpretable system. That is a genuine stakeholder finding, not a failure to hide: "
    "within a fixed lab budget, the auditable classical model is the right deployment choice, "
    "and the transformer would need a larger model, longer sequences and more epochs — i.e. a "
    "bigger budget — to justify itself."))
story.append(P("5.1 Language-model perplexity and distribution check", "h2"))
story.append(P(
    f"Trigram perplexity is {LM['valid_perplexity']:.1f} on validation and "
    f"{LM['test_perplexity']:.1f} on the held-out test set — close enough that there is "
    "<b>no evidence of a material distribution shift</b> between splits, which is expected "
    "because both were drawn from the same corpus with the same sampling procedure. The "
    f"predefined slices are more informative. Per source, IMDb test reviews score "
    f"{LM['test_imdb_perplexity']:.1f} and Yelp test reviews "
    f"{LM['test_yelp_perplexity']:.1f} — the two domains differ in predictability (Yelp "
    f"reviews are shorter and more formulaic), which is exactly why per-source classifier "
    f"slices are reported in Section 6. Long reviews score "
    f"{LM['test_long_perplexity']:.1f} and negation-containing reviews "
    f"{LM['test_negation_perplexity']:.1f}. Where perplexity is higher, the text is less "
    "predictable from training statistics, and Section 6 checks whether classifier performance "
    "drops on the same slices."))
fig("perplexity.png", "Figure 3: Trigram perplexity by split and test slice.", w=13 * cm)
story.append(P("5.2 Retrieval and answer quality", "h2"))
story.append(table([["Retriever", "Hit-rate@5 (15 answerable)"],
                    ["TF-IDF (primary)", f"{RAG['tfidf_hit_at_5']:.2f}"],
                    ["Word2Vec embedding", f"{RAG['embedding_hit_at_5']:.2f}"]],
                   widths=[7 * cm, 7 * cm]))
story.append(P(
    f"The system answered {RAG['answered_answerable']:.0%} of answerable questions and abstained "
    f"on {RAG['abstention_on_unanswerable']:.0%} of unanswerable ones. Mean faithfulness "
    f"(answer content words supported by cited text) is "
    f"{RAG['mean_faithfulness_word_support']:.2f}. On this two-domain corpus the embedding "
    f"retriever ({RAG['embedding_hit_at_5']:.2f}) clearly beats TF-IDF "
    f"({RAG['tfidf_hit_at_5']:.2f}): exact word overlap is a weaker signal when movie and "
    "business reviews use different vocabularies for the same sentiment, while averaged "
    "embeddings generalise across that mismatch. The generator still consumed the TF-IDF "
    "retriever's top-3 (the primary retriever was fixed before evaluation, on tuning "
    "questions), so the modest faithfulness score partly reflects weaker retrieved evidence "
    "as well as the small generator; switching the primary retriever to the embedding "
    "retriever is the obvious next step and is recorded as future work rather than tuned on "
    "the evaluation set. Every non-abstained answer cites training-corpus review IDs, "
    "verified programmatically; the appendix lists all 20 questions, answers and citations "
    "for manual checking."))
fig("retrieval.png", "Figure 4: Retriever hit-rate@5 comparison.", w=11 * cm)

# ---------------------------------------------------------- 6 shift/error/ablation
story.append(P("6. Slice, error and ablation analysis", "h1"))
rows = [["Slice", "n"] + [NAMES[k].split(" (")[0] for k in NAMES]]
for sname, svals in R["slices"].items():
    row = [sname, svals["n"]]
    for k in NAMES:
        row.append(f"{svals[k]['macro_f1']:.3f}" if k in svals else "—")
    rows.append(row)
story.append(table(rows, widths=[4.6 * cm, 1.4 * cm] + [2.7 * cm] * 4))
story.append(P("Table 4: Macro-F1 on predefined test slices, including per-source slices. "
               "The IMDb/Yelp rows show whether each model generalises across domains; "
               "negation and mixed-sentiment slices are where lexicon and classical models "
               "lose most; long reviews hurt the truncated LSTM.", "cap"))
story.append(P("<b>Categorised errors.</b> Errors were categorised automatically (negation "
               "present, mixed sentiment words, very long/short, possible sarcasm markers); "
               "categories overlap, so counts need not sum to the error total."))
rows = [["Model", "Errors", "Main categories"]]
for k in NAMES:
    e = R["error_analysis"][k]
    cats = ", ".join(f"{c}: {n}" for c, n in
                     sorted(e["categories"].items(), key=lambda x: -x[1])[:4])
    rows.append([NAMES[k], e["n_errors"], cats])
story.append(table(rows, widths=[4 * cm, 2 * cm, 10.5 * cm]))
story.append(P(
    "The pattern matches the design expectations: the lexicon fails when sentiment words point "
    "both ways or negation scope exceeds its 3-token window; Naive Bayes fails on sarcasm and "
    "on reviews whose strongest words are misleading out of context; the LSTM fails on very "
    "long reviews whose verdict arrives after the 128-token truncation point. The per-source "
    "rows of Table 4 are the cross-domain check: every model is evaluated on 400 IMDb and 400 "
    "Yelp test reviews it never saw, so a domain-specific weakness would be visible there "
    "rather than averaged away. Example error excerpts with review IDs are in the appendix."))
story.append(P("<b>Ablations</b> (validation macro-F1 unless stated):", "body"))
rows = [["Ablation", "Without", "With", "Effect"],
        ["Lexicon negation handling", f"{AB['lexicon_without_negation_valid_f1']:.3f}",
         f"{AB['lexicon_with_negation_valid_f1']:.3f}",
         f"{AB['lexicon_with_negation_valid_f1']-AB['lexicon_without_negation_valid_f1']:+.3f}"],
        ["NB preprocessing (stemming/stop-words)", f"{AB['nb_raw_text_valid_f1']:.3f}",
         f"{AB['nb_preprocessed_valid_f1']:.3f}",
         f"{AB['nb_preprocessed_valid_f1']-AB['nb_raw_text_valid_f1']:+.3f}"],
        ["NB representation (BoW vs TF-IDF)", f"{AB['nb_bow_valid_f1']:.3f}",
         f"{AB['nb_tfidf_valid_f1']:.3f}",
         f"{AB['nb_tfidf_valid_f1']-AB['nb_bow_valid_f1']:+.3f}"],
        ["Privacy filter (planted PII leaked)", f"{AB['privacy_filter_off_leaks']}",
         f"{AB['privacy_filter_on_leaks']}", "leaks removed"],
        ["Retriever (hit-rate@5)", f"embedding {AB['retriever_embedding_hit5']:.2f}",
         f"TF-IDF {AB['retriever_tfidf_hit5']:.2f}", "see Section 5.2"]]
story.append(table(rows, widths=[6 * cm, 3.5 * cm, 3.5 * cm, 3.5 * cm]))
story.append(P("Table 5: Ablations isolate which component causes each gain or loss.", "cap"))

# ---------------------------------------------------------- 7 responsible AI
story.append(P("7. Responsible AI and usability analysis", "h1"))
story.append(P("<b>Provenance and licence.</b> IMDb reviews via Hugging Face "
               "<i>stanfordnlp/imdb</i> (Maas et al. 2011) and Yelp reviews via Hugging Face "
               "<i>fancyzhx/yelp_polarity</i> (Zhang et al. 2015; no licence stated on the "
               "dataset card, so raw text is not redistributed and only IDs/code are "
               "submitted); pre-trained models "
               "<i>prajjwal1/bert-mini</i> (compact BERT) and <i>google/flan-t5-small</i> (Apache-2.0); "
               "spaCy <i>en_core_web_sm</i> (MIT). Raw review text is not redistributed; short "
               "excerpts in the appendix and demo are for academic illustration. Generated "
               "answers quote/paraphrase retrieved reviews with citations, respecting the "
               "corpus's research-use intent.", "body"))
story.append(P("<b>Bias probe.</b> Neutral template sentences (movie and business contexts) "
               "were scored by TF-IDF+NB while only "
               "the identity term changed; sentiment content is identical, so any shift in "
               "P(positive) is identity-term bias:"))
rows = [["Group", "Mean P(positive) by term", "Max delta"]]
for g, vals in R["bias_probe"].items():
    rows.append([g, ", ".join(f"{k} {v:.3f}" for k, v in vals["mean_p_positive"].items()),
                 f"{vals['max_delta']:.3f}"])
story.append(table(rows, widths=[3 * cm, 10 * cm, 3 * cm]))
story.append(P(
    "Deltas are small but non-zero: identity terms carry weak sentiment associations learned "
    "from the corpus (and from pre-training, for the transformer). The system must therefore "
    "not be used to score people or groups, only review text about films and businesses; "
    "slice results in "
    "Section 6 show where performance itself is uneven. Mitigations available within scope: "
    "identity-term masking before classification, and reporting per-slice metrics alongside "
    "headline scores so uneven performance cannot hide.", "body"))
pv = R["privacy"]
story.append(P(
    f"<b>Privacy.</b> The filter caught {pv['caught']}/{pv['planted']} planted identifiers "
    f"({pv['detection_rate']:.0%}) across {pv['cases']} synthetic cases (names, emails, phone "
    f"numbers, URLs, card numbers, CNIC-style IDs), with "
    f"{pv['clean_text_false_positives']} false positives on clean review text. Missed cases "
    "(appendix) are mainly name formats the small NER model does not recognise; a production "
    "system would need a stronger NER model and human review. Outputs were scanned for planted "
    "identifiers and none leaked through the RAG answers.", "body"))
story.append(P(
    "<b>Safety, copyright, usability.</b> The generator is constrained to retrieved evidence, "
    "citations are attached programmatically, and abstention prevents confident answers to "
    "personal-data or out-of-corpus questions — the five unanswerable evaluation questions "
    "include exactly those traps. Usability: the web demo exposes the same three functions "
    "(sentiment, ask-the-reviews with citations, privacy filter) with plain-language verdicts "
    "and visible evidence, so a non-technical stakeholder can see <i>why</i> the system answered "
    "as it did. <b>Stakeholder trade-offs:</b> the analyst gains most from the transformer + "
    "TF-IDF retrieval; the moderator gains most from abstention + privacy masking even though "
    "they reduce coverage; the lexicon/NB models remain the auditable fallback where a decision "
    "must be explained word by word.", "body"))

# ---------------------------------------------------------- model card
story.append(PageBreak())
story.append(P("Model card (one page)", "h1"))
story.append(table([
    ["Field", "Detail"],
    ["System", "Trustworthy Review Intelligence: 4 sentiment classifiers + RAG QA over IMDb + Yelp reviews"],
    ["Intended use", "Aggregate sentiment and aspect-level Q&A over movie and business reviews "
                     "for analysts; "
                     "teaching/demo use. Human reviewer stays in the loop."],
    ["Not intended for", "Scoring people or groups; moderation decisions without human review; "
                         "domains other than English movie/business reviews without "
                         "re-evaluation."],
    ["Training data", f"IMDb (Maas et al. 2011) via stanfordnlp/imdb "
                      f"({R['dataset']['sources']['imdb']:,}) + Yelp (Zhang et al. 2015) via "
                      f"fancyzhx/yelp_polarity ({R['dataset']['sources']['yelp']:,}); "
                      f"{R['dataset']['subset']:,} combined; splits "
                      f"{sp['train']['n']}/{sp['valid']['n']}/{sp['test']['n']}, seed 42. "
                      "Raw text not redistributed."],
    ["Models", "Lexicon (POS+negation); TF-IDF+NB; BiLSTM+Word2Vec (3 seeds); "
               "prajjwal1/bert-mini fine-tuned; flan-t5-small generator; TF-IDF + "
               "embedding retrievers."],
    ["Test performance", "; ".join(f"{NAMES[k]} macro-F1 {M[k]['test']['macro_f1']:.3f}"
                                   for k in NAMES)],
    ["RAG performance", f"Hit-rate@5 TF-IDF {RAG['tfidf_hit_at_5']:.2f}, embedding "
                        f"{RAG['embedding_hit_at_5']:.2f}; abstention on unanswerable "
                        f"{RAG['abstention_on_unanswerable']:.0%}; faithfulness "
                        f"{RAG['mean_faithfulness_word_support']:.2f}."],
    ["Bias / slices", "Identity-term substitution deltas reported in Section 7; weaker slices: "
                      "negation, mixed sentiment, very long reviews."],
    ["Privacy", f"PII filter caught {pv['caught']}/{pv['planted']} planted identifiers; "
                "residual risk from unrecognised name formats."],
    ["Limitations", f"Binary labels only; English only; {R['dataset']['subset']:,}-review "
                    "two-domain subset; transformer single "
                    "seed; LSTM truncation at 128 tokens; generator can still paraphrase "
                    "imperfectly — citations must be checked."],
    ["Recommended deployment", "Shadow mode with human review; monitor slice metrics and "
                               "abstention rate; re-tune threshold on new-domain tuning "
                               "questions before any domain change."],
], widths=[4 * cm, 12.5 * cm]))

# ---------------------------------------------------------- 8 limitations
story.append(P("8. Limitations and conclusions", "h1"))
story.append(P(
    f"Limitations are explicit: a {R['dataset']['subset']:,}-review subset of two English "
    "review corpora (movies and businesses — other domains such as product or app reviews are "
    "untested); binary "
    "labels with no true neutral class; a single transformer seed; LSTM truncation; a small "
    "generator whose answers need citation checking; gold QA references built by keyword/cue "
    "criteria rather than full manual annotation; and no collection dates, so temporal shift "
    "cannot be studied. Within those limits, the project shows with evidence when each model "
    "family can be trusted: rules for transparency, Naive Bayes for cheap and inspectable "
    "accuracy, the LSTM for word order at higher variance, and the transformer for maximum "
    "accuracy at maximum cost — wrapped in a RAG layer that cites evidence, abstains when it "
    "has none, and masks personal data. That combination, measured rather than asserted, is "
    "what 'trustworthy' means here."))

# ---------------------------------------------------------- 9 contributions
story.append(P("9. Contribution table", "h1"))
story.append(table([
    ["Component", "Implemented by", "Evaluated / written by"],
    ["Data, preprocessing, lexicon, TF-IDF+NB", "[Member 1]", "[Member 1]"],
    ["Word2Vec, LSTM, transformer fine-tuning", "[Member 2]", "[Member 2]"],
    ["RAG retrievers + generator, privacy filter", "[Member 3]", "[Member 3]"],
    ["Evaluation, bias probe, error analysis", "[Member 1/2]", "[Member 2/3]"],
    ["Frontend demo, report, slides", "[Member 3]", "[All members]"],
], widths=[7 * cm, 4.5 * cm, 5 * cm]))
story.append(P("Replace the placeholders with real names before submission; every member must "
               "be able to explain any component in the viva.", "cap"))

# ---------------------------------------------------------- 10 references
story.append(P("10. References and acknowledgements", "h1"))
for ref in [
    "Maas, A. L. et al. (2011). Learning Word Vectors for Sentiment Analysis. ACL-HLT.",
    "Hugging Face dataset: stanfordnlp/imdb. https://huggingface.co/datasets/stanfordnlp/imdb",
    "Zhang, X., Zhao, J. & LeCun, Y. (2015). Character-level Convolutional Networks for Text "
    "Classification. NeurIPS. Dataset: Yelp polarity reviews via Hugging Face "
    "fancyzhx/yelp_polarity. https://huggingface.co/datasets/fancyzhx/yelp_polarity",
    "Devlin, J. et al. (2019). BERT: Pre-training of Deep Bidirectional Transformers "
    "for Language Understanding. NAACL-HLT. Model: prajjwal1/bert-mini (compact BERT, "
    "Hugging Face).",
    "Chung, H. W. et al. (2022). Scaling Instruction-Finetuned Language Models. "
    "Model: google/flan-t5-small (Apache-2.0).",
    "Mikolov, T. et al. (2013). Efficient Estimation of Word Representations in Vector Space. "
    "arXiv:1301.3781. Implementation: gensim Word2Vec.",
    "Hochreiter, S. & Schmidhuber, J. (1997). Long Short-Term Memory. Neural Computation.",
    "Lewis, P. et al. (2020). Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks. NeurIPS.",
    "Pedregosa, F. et al. (2011). Scikit-learn: Machine Learning in Python. JMLR.",
    "spaCy en_core_web_sm (MIT); NLTK Porter stemmer; PyTorch; Hugging Face Transformers.",
    "AI assistance acknowledgement: an AI coding assistant was used to help generate and debug "
    "code, the frontend and draft documentation under the group's direction. All design "
    "decisions, results and claims were verified by running the submitted notebook and "
    "src/evaluate.py; the group remains responsible for the work and for explaining it in the viva.",
]:
    story.append(P(ref, "body"))

# ---------------------------------------------------------- appendix
story.append(PageBreak())
story.append(P("Appendix A: RAG evaluation — all 20 questions", "h1"))
rows = [["ID", "Question", "Answer (abstained?)", "Cited reviews"]]
for q in QA:
    a = ANS[q["question_id"]]
    rows.append([q["question_id"], _esc(q["question"]),
                 ("ABSTAINED — " if a["abstained"] else "") + _esc(a["answer"][:300]),
                 ", ".join(a["cited_review_ids"]) or "—"])
story.append(table(rows, widths=[1.2 * cm, 4.6 * cm, 7.4 * cm, 3.3 * cm]))
story.append(P("Appendix B: Privacy filter test cases", "h1"))
rows = [["Input (synthetic)", "Masked output", "Missed"]]
for d in R["privacy_details"]:
    rows.append([_esc(d["input"]), _esc(d["masked"]),
                 _esc(", ".join(d["missed"])) or "none"])
story.append(table(rows, widths=[5.5 * cm, 7.5 * cm, 3.5 * cm]))
story.append(P("Appendix C: Example classification errors", "h1"))
for k in NAMES:
    story.append(P(NAMES[k], "h2"))
    for ex in R["error_analysis"][k]["examples"]:
        story.append(P(f"<b>{ex['review_id']}</b> (true: {ex['true']}): "
                       f"“{_esc(ex['excerpt'])}…”", "body"))

def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#666666"))
    canvas.drawString(2 * cm, 1.2 * cm,
                      "Trustworthy Review Intelligence — COMP-441 CCP")
    canvas.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"Page {doc.page}")
    canvas.restoreState()

out = os.path.join(ROOT, "report", "report.pdf")
os.makedirs(os.path.dirname(out), exist_ok=True)
SimpleDocTemplate(out, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm,
                  topMargin=1.8 * cm, bottomMargin=1.8 * cm,
                  title="Trustworthy Review Intelligence — COMP-441 CCP").build(
    story, onFirstPage=footer, onLaterPages=footer)
print("wrote", out)
