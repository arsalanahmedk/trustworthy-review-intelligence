"""Generate presentation/slides.pptx (12 slides, 16:9) from results.json."""
import json, os
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Cm, Pt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = json.load(open(os.path.join(ROOT, "outputs", "results.json")))
M, LM, RAG = R["models"], R["language_model"], R["rag"]
NAMES = {"lexicon": "Lexicon (POS+negation)", "tfidf_nb": "TF-IDF + Naive Bayes",
         "lstm": "LSTM + Word2Vec", "transformer": "BERT-mini (fine-tuned)"}
INK = RGBColor(0x1D, 0x15, 0x26); VIOLET = RGBColor(0x6D, 0x28, 0xD9)
AMBER = RGBColor(0xB4, 0x53, 0x09); PAPER = RGBColor(0xFA, 0xF6, 0xF0)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

prs = Presentation()
prs.slide_width, prs.slide_height = Cm(33.87), Cm(19.05)
blank = prs.slide_layouts[6]

def slide(title, bullets, dark=False, image=None):
    s = prs.slides.add_slide(blank)
    bg = s.background.fill; bg.solid()
    bg.fore_color.rgb = INK if dark else PAPER
    tx = s.shapes.add_textbox(Cm(1.6), Cm(1.1), Cm(30), Cm(2.2)).text_frame
    tx.word_wrap = True
    p = tx.paragraphs[0]; p.text = title
    p.font.size, p.font.bold = Pt(34), True
    p.font.color.rgb = WHITE if dark else INK
    width = Cm(17) if image else Cm(30)
    tx = s.shapes.add_textbox(Cm(1.6), Cm(3.8), width, Cm(14)).text_frame
    tx.word_wrap = True
    for i, b in enumerate(bullets):
        p = tx.paragraphs[0] if i == 0 else tx.add_paragraph()
        p.text = b; p.font.size = Pt(20); p.space_after = Pt(12)
        p.font.color.rgb = WHITE if dark else INK
    if image:
        s.shapes.add_picture(os.path.join(ROOT, "figures", image),
                             Cm(19.5), Cm(4.2), width=Cm(13))
    return s

best = max(M, key=lambda k: M[k]["test"]["macro_f1"])
slide("Trustworthy Review Intelligence", [
    "COMP-441 Natural Language Processing — Complex Computing Problem",
    "Sentiment analysis + retrieval-augmented QA over IMDb + Yelp reviews",
    "Instructor: Dr. Arslan Ali Raza · Fall 2026",
    "Group: Arsalan Ahmed Khan [ID] · [Member 2] · [Member 3]",
], dark=True)
slide("The problem", [
    "Thousands of reviews, nobody can read them all",
    "Classify sentiment with 4 families of techniques",
    "Answer questions about reviews — with cited evidence, or abstain",
    "Audit accuracy, bias, privacy and ethical risk",
    "Stakeholders conflict: accuracy vs coverage vs privacy vs compute budget",
])
slide("Data and provenance", [
    "Two domains: IMDb movie reviews (Maas et al. 2011) + Yelp business reviews "
    "(Zhang et al. 2015), via Hugging Face",
    f"Combined corpus: {R['dataset']['subset']:,} reviews "
    f"({R['dataset']['sources']['imdb']:,} IMDb / {R['dataset']['sources']['yelp']:,} Yelp), "
    "same cleaning + de-duplication for both",
    f"Stratified 80:10:10 split by source+label, seed 42 — train "
    f"{R['dataset']['splits']['train']['n']:,}, valid {R['dataset']['splits']['valid']['n']}, "
    f"test {R['dataset']['splits']['test']['n']} (400 IMDb + 400 Yelp)",
    "Raw text not redistributed — notebook downloads it; ZIP has IDs + code",
    "Fit on train, tune on validation, test used once; per-source slices reported",
])
slide("Preprocessing and representation", [
    "Regex HTML/URL removal, contractions expanded (n't → not)",
    "Stop-words dropped except negations and intensifiers",
    "Porter stemming: loved/loving → love (cost: university/universe collide)",
    "BoW vs TF-IDF vs Word2Vec (100-d, trained on train split only)",
    "Transformer receives raw text — sub-words beat stemming there",
])
slide("Four sentiment classifiers", [
    "Lexicon: POS-weighted, negation flip, 'but' clause, neutral band",
    "TF-IDF + Naive Bayes: n-grams and alpha tuned on validation",
    "BiLSTM + Word2Vec: 3 seeds, early stopping, 128-token truncation",
    "BERT-mini fine-tuned: 2 epochs, raw text, single seed (budget)",
])
slide("Held-out test results", [
    f"{NAMES[k]}: accuracy {M[k]['test']['accuracy']:.3f}, "
    f"macro-F1 {M[k]['test']['macro_f1']:.3f}" for k in NAMES
] + [f"Best: {NAMES[best]}" + ("" if best == "tfidf_nb" else
        " — but Naive Bayes is the cost/accuracy winner")],
    image="model_comparison.png")
slide("Confusion matrices", [
    "Balanced classes: errors are symmetric, no class collapse",
    "Lexicon errors concentrate on mixed/negated reviews",
    "Transformer errors are mostly genuinely mixed reviews",
], image="confusion_matrices.png")
slide("Distribution check — n-gram perplexity", [
    f"Trigram perplexity: validation {LM['valid_perplexity']:.1f}, "
    f"test {LM['test_perplexity']:.1f}",
    "Close values = no evidence of distribution shift between splits",
    f"Per source: IMDb slice {LM['test_imdb_perplexity']:.1f}, "
    f"Yelp slice {LM['test_yelp_perplexity']:.1f} — domains differ in predictability",
    f"Long-review slice {LM['test_long_perplexity']:.1f}, "
    f"negation slice {LM['test_negation_perplexity']:.1f}",
    "Higher-perplexity slices match weaker classifier slices",
], image="perplexity.png")
slide("RAG question answering", [
    "Index: training reviews only. 20 eval questions (15 answerable across both domains, 5 traps)",
    f"Hit-rate@5 — TF-IDF {RAG['tfidf_hit_at_5']:.2f} vs embedding "
    f"{RAG['embedding_hit_at_5']:.2f}",
    "flan-t5-small answers only from top-3 retrieved reviews",
    "Citations attached programmatically — generator cannot invent them",
    f"Abstention on unanswerable: {RAG['abstention_on_unanswerable']:.0%}; "
    f"faithfulness {RAG['mean_faithfulness_word_support']:.2f}",
], image="retrieval.png")
slide("Responsible AI audit", [
    "Bias probe: identity-term substitution, deltas measured per group",
    f"Privacy: {R['privacy']['caught']}/{R['privacy']['planted']} planted identifiers "
    "masked (regex + NER), outputs scanned for leaks",
    "Slice analysis: per-source (IMDb vs Yelp), negation, mixed sentiment, long reviews",
    "Model card with intended use, limitations, deployment conditions",
])
slide("Live demo", [
    "Sentiment: type a review — verdict, confidence, highlighted words",
    "Ask the reviews: cited answer, or honest abstention",
    "Privacy filter: paste PII — watch it get masked",
    "Change one parameter live: abstention threshold / lexicon negation",
])
slide("Limitations and conclusions", [
    f"Binary English reviews only; {R['dataset']['subset']:,}-review two-domain subset",
    "Transformer single seed; LSTM truncation; small generator",
    "Rules = transparency, NB = cheap accuracy, LSTM = word order, "
    "transformer = max accuracy at max cost",
    "Trustworthy = measured, cited, abstaining, privacy-filtered",
    "Questions?",
], dark=True)

out = os.path.join(ROOT, "presentation", "slides.pptx")
os.makedirs(os.path.dirname(out), exist_ok=True)
prs.save(out)
print("wrote", out, "slides:", len(prs.slides.__iter__.__self__._sldIdLst))
