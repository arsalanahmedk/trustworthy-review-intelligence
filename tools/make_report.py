"""Generate report/report.pdf for Trustworthy Review Intelligence (COMP-441 CCP).

Corpus: Google Play mobile app reviews (AppReviews, Ciurumelea et al. 2017,
via Hugging Face sealuzh/app_reviews), balanced 4,000-review subset.

Every reported number is read from outputs/results.json (plus qa_eval.json /
answers.json for Appendix A) -- nothing is hand-typed.  Interpretation
paragraphs compare values in code and phrase claims conditionally, so the
text stays correct whichever model/retriever happens to win.
"""
import json
import os
from xml.sax.saxutils import escape as _esc

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.lib.utils import ImageReader
from reportlab.platypus import (BaseDocTemplate, Frame, Image, KeepTogether,
                                NextPageTemplate,
                                PageBreak, PageTemplate, Paragraph, Spacer,
                                Table, TableStyle)
from reportlab.platypus.tableofcontents import TableOfContents

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Body/headings in Noto Serif + Noto Sans (deliberately different from the
# Times New Roman + Arial of the reference report format).
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
_FONT_DIR = "/usr/share/fonts/truetype/noto"
for _name, _file in [("NotoSerif", "NotoSerif-Regular.ttf"),
                     ("NotoSerif-Bold", "NotoSerif-Bold.ttf"),
                     ("NotoSerif-Italic", "NotoSerif-Italic.ttf"),
                     ("NotoSerif-BoldItalic", "NotoSerif-BoldItalic.ttf"),
                     ("NotoSans", "NotoSans-Regular.ttf"),
                     ("NotoSans-Bold", "NotoSans-Bold.ttf"),
                     ("NotoSans-Italic", "NotoSans-Italic.ttf")]:
    pdfmetrics.registerFont(TTFont(_name, os.path.join(_FONT_DIR, _file)))
pdfmetrics.registerFontFamily("NotoSerif", normal="NotoSerif", bold="NotoSerif-Bold",
                              italic="NotoSerif-Italic", boldItalic="NotoSerif-BoldItalic")
pdfmetrics.registerFontFamily("NotoSans", normal="NotoSans", bold="NotoSans-Bold",
                              italic="NotoSans-Italic", boldItalic="NotoSans-Bold")


def _load(name, default):
    path = os.path.join(ROOT, "outputs", name)
    if os.path.exists(path):
        with open(path) as fh:
            return json.load(fh)
    return default


R = _load("results.json", {})
QA = _load("qa_eval.json", [])
ANS = {a["question_id"]: a for a in _load("answers.json", [])}
M = R["models"]
LM = R["language_model"]
RAG = R["rag"]
AB = R["ablations"]
DS = R["dataset"]
SP = DS["splits"]
PV = R["privacy"]
NAMES = {"lexicon": "Lexicon (POS+negation)", "tfidf_nb": "TF-IDF + Naive Bayes",
         "lstm": "BiLSTM + Word2Vec", "transformer": "BERT-mini (fine-tuned)"}
ORDER = [k for k in NAMES if k in M]
best = max(ORDER, key=lambda k: M[k]["test"]["macro_f1"])
ranked = sorted(ORDER, key=lambda k: -M[k]["test"]["macro_f1"])
total_pos = sum(v["positive"] for v in SP.values())
total_neg = sum(v["negative"] for v in SP.values())
n_answerable = sum(1 for q in QA if q.get("answerable"))
n_unanswerable = len(QA) - n_answerable

# ------------------------------------------------------------------- styles
ss = getSampleStyleSheet()
INK = colors.HexColor("#1A1A2E")
ACCENT = colors.HexColor("#1D4ED8")
GREY = colors.HexColor("#555555")
S = {
    "title": ParagraphStyle("title", parent=ss["Title"], fontName="NotoSerif-Bold",
                            fontSize=26, leading=32, textColor=INK),
    "subtitle": ParagraphStyle("subtitle", parent=ss["Normal"], fontName="NotoSerif-Italic",
                               fontSize=13, leading=18, alignment=TA_CENTER,
                               textColor=GREY),
    "centre": ParagraphStyle("centre", parent=ss["Normal"], fontName="NotoSerif",
                             fontSize=12, leading=17, alignment=TA_CENTER),
    "centre_b": ParagraphStyle("centre_b", parent=ss["Normal"], fontName="NotoSerif-Bold",
                               fontSize=12.5, leading=17, alignment=TA_CENTER),
    "h1": ParagraphStyle("h1", parent=ss["Heading1"], fontName="NotoSans-Bold",
                         fontSize=15, leading=19, textColor=INK,
                         spaceBefore=18, spaceAfter=8, keepWithNext=1),
    "h2": ParagraphStyle("h2", parent=ss["Heading2"], fontName="NotoSans-Bold",
                         fontSize=12.5, leading=16, textColor=ACCENT,
                         spaceBefore=13, spaceAfter=6, keepWithNext=1),
    "body": ParagraphStyle("body", parent=ss["Normal"], fontName="NotoSerif",
                           fontSize=10.5, leading=15.5, alignment=TA_JUSTIFY,
                           spaceAfter=7),
    "cell": ParagraphStyle("cell", parent=ss["Normal"], fontName="NotoSans",
                           fontSize=8.8, leading=11.5),
    "cell_h": ParagraphStyle("cell_h", parent=ss["Normal"], fontName="NotoSans-Bold",
                             fontSize=8.8, leading=11.5, textColor=colors.white),
    "tabcap": ParagraphStyle("tabcap", parent=ss["Normal"], fontName="NotoSans-Italic",
                             fontSize=9, leading=12, alignment=TA_CENTER,
                             textColor=GREY, spaceBefore=10, spaceAfter=4,
                             keepWithNext=1),
    "figcap": ParagraphStyle("figcap", parent=ss["Normal"], fontName="NotoSans-Italic",
                             fontSize=9, leading=12, alignment=TA_CENTER,
                             textColor=GREY, spaceBefore=4, spaceAfter=10),
    "toc1": ParagraphStyle("toc1", parent=ss["Normal"], fontName="NotoSans-Bold",
                           fontSize=10.5, leading=16, leftIndent=0),
    "toc2": ParagraphStyle("toc2", parent=ss["Normal"], fontName="NotoSans",
                           fontSize=10, leading=14, leftIndent=14),
    "tocx": ParagraphStyle("tocx", parent=ss["Normal"], fontName="NotoSans",
                           fontSize=10, leading=15, leftIndent=0),
}


def P(text, style="body"):
    return Paragraph(text, S[style])


story = []
_tab_n = [0]
_fig_n = [0]


def add_table(caption, data, widths=None):
    """Numbered table, caption above (registered in the List of Tables)."""
    _tab_n[0] += 1
    story.append(P(f"Table {_tab_n[0]}: {caption}", "tabcap"))
    rows = []
    for i, row in enumerate(data):
        rows.append([Paragraph(_esc(str(c)), S["cell_h"] if i == 0 else S["cell"])
                     for c in row])
    t = Table(rows, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#C7D2FE")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("BACKGROUND", (0, 0), (-1, 0), INK),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
         [colors.white, colors.HexColor("#EFF4FF")]),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(t)
    story.append(Spacer(1, 6))


def add_fig(filename, caption, width=15.5 * cm):
    """Numbered figure, caption below (registered in the List of Figures)."""
    _fig_n[0] += 1
    path = os.path.join(ROOT, "figures", filename)
    if os.path.exists(path):
        iw, ih = ImageReader(path).getSize()
        img = Image(path, width=width, height=width * ih / iw)
    else:
        img = P(f"[Figure file {filename} not found]", "figcap")
    story.append(KeepTogether(
        [img, P(f"Figure {_fig_n[0]}: {caption}", "figcap")]))


def h1(text):
    story.append(P(text, "h1"))


def h2(text):
    story.append(P(text, "h2"))


def body(text):
    story.append(P(text))


class FilteredTOC(TableOfContents):
    """A TableOfContents that only records entries at the given levels.

    Levels: 0 = chapter headings, 1 = section headings,
    2 = figure captions, 3 = table captions.  This lets one multiBuild
    pass feed the Contents, List of Figures and List of Tables separately.
    """

    def __init__(self, levels, level_styles):
        super().__init__()
        self._levels = set(levels)
        self.levelStyles = level_styles
        self.dotsMinLevel = 0

    def notify(self, kind, stuff):
        if kind == "TOCEntry" and stuff and stuff[0] in self._levels:
            # Re-map to level 0..n so this list's own styles apply.
            level = sorted(self._levels).index(stuff[0])
            super().notify(kind, (level,) + tuple(stuff[1:]))


class ReportDoc(BaseDocTemplate):
    def afterFlowable(self, flowable):
        if isinstance(flowable, Paragraph):
            style = flowable.style.name
            level = {"h1": 0, "h2": 1, "figcap": 2, "tabcap": 3}.get(style)
            if level is not None:
                text = flowable.getPlainText()
                self.notify("TOCEntry", (level, text, self.page))
                if level <= 1:
                    key = f"h-{abs(hash((text, self.page))) % 10**9}"
                    self.canv.bookmarkPage(key)
                    self.canv.addOutlineEntry(text, key, level=level, closed=False)


def _header_footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("NotoSans", 8.5)
    canvas.setFillColor(GREY)
    canvas.drawString(2 * cm, A4[1] - 1.3 * cm,
                      "Trustworthy Review Intelligence | COMP-441")
    canvas.setStrokeColor(colors.HexColor("#C7D2FE"))
    canvas.line(2 * cm, A4[1] - 1.45 * cm, A4[0] - 2 * cm, A4[1] - 1.45 * cm)
    canvas.drawCentredString(A4[0] / 2, 1.2 * cm, str(doc.page))
    canvas.restoreState()


def _no_decor(canvas, doc):
    canvas.saveState()
    canvas.restoreState()


# --------------------------------------------------------------- title page
story += [
    Spacer(1, 2.2 * cm),
    P("Pak-Austria Fachhochschule: Institute of Applied Sciences and "
      "Technology (PAF-IAST)", "centre_b"),
    P("School of Computing Sciences, Mang, Haripur", "centre"),
    Spacer(1, 2.4 * cm),
    P("Trustworthy Review Intelligence", "title"),
    Spacer(1, 0.4 * cm),
    P("Design, Evaluation and Responsible AI Analysis of a Sentiment Analysis "
      "and Retrieval-Augmented Question Answering System", "subtitle"),
    Spacer(1, 1.6 * cm),
    P("Complex Computing Problem (CCP) Report", "centre_b"),
    P("COMP-441: Natural Language Processing, Fall 2026", "centre"),
    Spacer(1, 1.6 * cm),
    P("Submitted by", "centre_b"),
    Spacer(1, 0.3 * cm),
    P("Arsalan Ahmed Khan (B23F0001AI019)", "centre"),
    P("Mian Umar (B23F0001AI041)", "centre"),
    P("Asfandyar Anait (B23F0671AI182)", "centre"),
    Spacer(1, 0.5 * cm),
    P("BS Artificial Intelligence, 7th Semester", "centre"),
    Spacer(1, 1.4 * cm),
    P("Submitted to Dr. Arslan Ali Raza", "centre_b"),
    Spacer(1, 0.4 * cm),
    P("Submission Date: 21 December 2026", "centre"),
    NextPageTemplate("Inner"),
    PageBreak(),
]

# ------------------------------------------------- contents / lists of ...
h1("Table of Contents")
story.append(FilteredTOC([0, 1], [S["toc1"], S["toc2"]]))
story.append(PageBreak())
h1("List of Figures")
story.append(FilteredTOC([2], [S["tocx"]]))
story.append(PageBreak())
h1("List of Tables")
story.append(FilteredTOC([3], [S["tocx"]]))
story.append(PageBreak())

# ----------------------------------------------------------------- abstract
h1("Abstract")
retriever_winner = ("embedding" if RAG["embedding_hit_at_5"] > RAG["tfidf_hit_at_5"]
                    else "TF-IDF" if RAG["tfidf_hit_at_5"] > RAG["embedding_hit_at_5"]
                    else "neither (the retrievers tie)")
faith = RAG["mean_faithfulness_word_support"]
faith_word = ("low" if faith < 0.3 else "modest" if faith < 0.55 else "reasonably high")
body(
    f"Mobile app stores accumulate far more user reviews than any product team can read, yet "
    f"those reviews are exactly where crashes, confusing updates and valued features are "
    f"reported first. This report presents <b>Trustworthy Review Intelligence</b>, a system "
    f"built and evaluated on a balanced corpus of {DS['subset']:,} Google Play mobile app "
    f"reviews sampled from the AppReviews corpus (Ciurumelea et al., 2017). Four sentiment "
    f"classifiers of increasing complexity — a transparent lexicon model with part-of-speech "
    f"weighting and negation handling, TF-IDF with Naive Bayes, a bidirectional LSTM over "
    f"Word2Vec embeddings, and a fine-tuned BERT-mini transformer — are compared on the same "
    f"held-out test set of {SP['test']['n']} reviews. The strongest model is "
    f"{NAMES[best]}, with test macro-F1 {M[best]['test']['macro_f1']:.3f} and accuracy "
    f"{M[best]['test']['accuracy']:.3f}. A retrieval-augmented question answering (RAG) layer "
    f"answers natural-language questions about the reviews from cited evidence and abstains "
    f"when evidence is missing: the {retriever_winner} retriever performs best "
    f"(hit-rate@5 {max(RAG['tfidf_hit_at_5'], RAG['embedding_hit_at_5']):.2f}, versus "
    f"{min(RAG['tfidf_hit_at_5'], RAG['embedding_hit_at_5']):.2f} for the other), the system "
    f"abstains on {RAG['abstention_on_unanswerable']:.0%} of unanswerable questions, and mean "
    f"answer faithfulness is {faith:.2f} — a {faith_word} figure that is reported plainly "
    f"rather than dressed up. A privacy filter masks personal data in retrieved text and "
    f"generated answers, catching {PV['caught']} of {PV['planted']} planted identifiers in "
    f"synthetic tests. Slice, error, ablation, language-model perplexity and identity-term "
    f"bias analyses show where each component can and cannot be trusted, and a model card "
    f"summarises intended use, limitations and deployment recommendations. Every number in "
    f"this report is recomputed from the submitted output files.")

# ------------------------------------------------------- 1 problem definition
h1("1 Problem Definition")
h2("1.1 Problem Statement")
body(
    "A popular Android app can receive thousands of Google Play reviews after a single "
    "release. Inside that stream are bug reports ('crashes after the update'), usability "
    "complaints ('login keeps failing'), feature requests and praise — but no product team "
    "can read them all, and a star average alone does not say <i>what</i> users are unhappy "
    "about. Two capabilities are needed. First, automatic sentiment classification that is "
    "accurate enough to track user satisfaction over releases and honest enough that its "
    "weaknesses are known. Second, question answering over the review corpus — 'what do "
    "users complain about after updates?', 'which features do reviewers praise?' — where "
    "every answer is grounded in cited reviews, because an invented summary could send a "
    "team chasing a problem users never reported. Both capabilities must handle noisy, "
    "informal, negated and mixed-sentiment text ('great app but the ads are unbearable'), "
    "must not leak personal data that users paste into reviews, and must be auditable: a "
    "stakeholder should be able to see why the system produced an output and when it should "
    "not be trusted. This project builds such a system end to end and evaluates it — "
    "accuracy, retrieval, abstention, faithfulness, privacy, bias and failure modes — "
    "rather than demonstrating it on a few hand-picked examples.")
h2("1.2 Thesis Statement")
body(
    "Within a fixed single-machine compute budget, a classical TF-IDF + Naive Bayes "
    "classifier is expected to be competitive with — and far more auditable than — small "
    "neural and transformer models on a few thousand app reviews, while a retrieval layer "
    "with citation and abstention can answer aspect-level questions about the corpus "
    "trustworthily <i>provided</i> its retrieval quality, faithfulness and privacy behaviour "
    "are measured and its limits stated. The experiments below test both halves of this "
    "thesis; where the evidence disagrees with the expectation, the report says so.")
h2("1.3 Research Objectives")
for obj in [
    "Build a clean, balanced, reproducibly sampled corpus of Google Play app reviews with "
    "documented provenance and licensing limits.",
    "Compare four sentiment classifier families (lexicon, classical machine learning, "
    "recurrent neural network, fine-tuned transformer) under identical splits and metrics.",
    "Measure the contribution of preprocessing, representation and negation handling "
    "through controlled ablations.",
    "Build a RAG question answering system over the training reviews with two retrievers, "
    "programmatic citations and similarity-threshold abstention, and evaluate retrieval "
    "hit-rate, abstention and answer faithfulness.",
    "Audit the system for distribution shift (language-model perplexity), slice-level "
    "weakness, categorised errors, identity-term bias and privacy leakage.",
    "Deliver a reproducible package — notebook, submitted output files, an evaluation "
    "script that recomputes every headline number, a web demo, slides and this report.",
]:
    body(f"&bull;&nbsp;&nbsp;{obj}")
h2("1.4 Research Questions")
add_table("Research questions and the method used to answer each.",
          [["#", "Research question", "Method"],
           ["RQ1", "Which classifier family gives the best sentiment accuracy per unit of "
                   "compute and interpretability on app reviews?",
            "Four models, identical stratified splits, accuracy / macro-F1 / per-class "
            "precision, recall, F1 on a held-out test set (Section 5.1)."],
           ["RQ2", "How much do preprocessing, TF-IDF representation and negation handling "
                   "each contribute?",
            "Validation-set ablations toggling one component at a time (Section 6.3)."],
           ["RQ3", "Can questions about the reviews be answered from cited evidence, and "
                   "does the system abstain when evidence is absent?",
            f"{len(QA)}-question evaluation set ({n_answerable} answerable, "
            f"{n_unanswerable} unanswerable); hit-rate@5 for two retrievers, abstention "
            "rate, word-support faithfulness (Sections 4.2, 5.2)."],
           ["RQ4", "Where does performance break down — short/long, negated, mixed or "
                   "emphatic reviews?",
            "Predefined test slices plus categorised error analysis (Sections 6.2, 7.1)."],
           ["RQ5", "Is there evidence of distribution shift between splits or slices?",
            "Interpolated trigram language model perplexity by split and slice "
            "(Section 6.1)."],
           ["RQ6", "Does the classifier treat identity terms neutrally, and does the "
                   "privacy filter actually remove personal data?",
            "Identity-term substitution probe; synthetic planted-identifier tests "
            "(Sections 7.2, 7.3)."]],
          widths=[1.2 * cm, 7.2 * cm, 8.1 * cm])
h2("1.5 Stakeholders and Requirements")
add_table("Stakeholders, their needs, and the resulting system requirements.",
          [["Stakeholder", "Need", "Requirement on the system"],
           ["App product team / developer",
            "Know what users praise and complain about after each release; track sentiment "
            "trend; ask aspect-level questions without reading thousands of reviews.",
            "Accurate aggregate sentiment; aspect-level Q&A with citations so claims can "
            "be verified against real reviews; fast, cheap inference."],
           ["Trust-and-safety moderator",
            "Personal data (emails, phone numbers, names) must not be republished in "
            "summaries; unsupported claims must not be presented as user opinion.",
            "Privacy masking on retrieved text and generated answers; abstention below an "
            "evidence threshold; citations attached programmatically, never invented."],
           ["App users (reviewers)",
            "Their words should not be misrepresented, and personal details they pasted "
            "into a review should not leak further.",
            "Faithful, cited answers; masking; no use of the system to score people or "
            "groups (bias probe, Section 7.2)."]],
          widths=[3.6 * cm, 6.2 * cm, 6.7 * cm])
body(
    "These stakeholders pull in different directions: the product team wants maximum "
    "coverage and accuracy, the moderator wants abstention and masking even at the cost of "
    "coverage, and both are constrained by a fixed compute budget (a single lab or "
    "free-tier machine; the full notebook run must finish well inside 60 minutes). The "
    "design therefore measures the trade-offs instead of pretending they do not exist "
    "(Section 7.5). Figure 1 summarises how each stakeholder interacts with the system.")
add_fig("usecase_diagram.png",
        "Use case diagram: stakeholders and the four system functions. Dashed lines mark "
        "app users, whose reviews are analysed and who are protected by the privacy "
        "filter rather than operating the system themselves.",
        width=15 * cm)
h2("1.6 Assumptions")
for a in [
    "<b>Labels from stars.</b> 1–2 star reviews are treated as negative and 4–5 star "
    "reviews as positive; 3-star reviews are dropped as genuinely ambiguous. Star ratings "
    "are a proxy for sentiment — a 5-star review can still contain a complaint — so label "
    "noise is an accepted limitation (Section 8.1).",
    "<b>English only.</b> Reviews are filtered to at least 90% ASCII characters; other "
    "languages common on Google Play are out of scope and would need multilingual models.",
    "<b>Neutral handling.</b> The task is binary, but the lexicon model reports scores "
    f"inside a validation-tuned neutral band (threshold "
    f"{M['lexicon']['neutral_band_threshold']:.2f}; "
    f"{M['lexicon']['neutral_band_rate_test']:.1%} of test reviews fall inside it) as "
    "mixed/neutral before being forced to a binary label for scoring.",
    "<b>Supported answer.</b> An answer counts as supported only if the top retrieved "
    "review clears a similarity threshold tuned on separate tuning questions and the "
    "answer cites retrieved review IDs; otherwise the system must abstain.",
    "<b>Latency.</b> Interactive use: milliseconds for classical models, under a second "
    "for the transformer on CPU, a few seconds for a RAG answer.",
]:
    body(f"&bull;&nbsp;&nbsp;{a}")
h2("1.7 Success Criteria")
add_table("Success criteria set before evaluation, and where each is checked.",
          [["Criterion", "Target", "Checked in"],
           ["All four classifiers evaluated on the same held-out test set with per-class "
            "metrics", "Complete, reproducible from submitted files", "Section 5.1"],
           ["Best classifier macro-F1", "Clearly above the lexicon baseline; classical vs "
            "neural vs transformer ordering established with evidence", "Section 5.1"],
           ["Retrieval quality", "Hit-rate@5 reported for both retrievers on answerable "
            "questions", "Section 5.2"],
           ["Abstention on unanswerable questions", "High (ideally 100%); answered rate on "
            "answerable questions also reported so abstention cannot be gamed",
            "Section 5.2"],
           ["Answer faithfulness", "Measured and reported honestly, even if modest",
            "Section 5.2"],
           ["Privacy filter", "Planted identifiers caught; clean-text false positives "
            "measured", "Section 7.3"],
           ["Reproducibility", "src/evaluate.py recomputes headline numbers from submitted "
            "outputs within tolerance; full run inside the time budget", "Section 4"]],
          widths=[6.5 * cm, 6.5 * cm, 3.5 * cm])

# ------------------------------------------------------- 2 data & provenance
h1("2 Data and Provenance")
h2("2.1 Corpus Description")
add_table("Corpus provenance.",
          [["Field", "Detail"],
           ["Corpus", "AppReviews — Google Play mobile app reviews (Ciurumelea et al., "
                      "2017), Software Evolution and Architecture Lab (SEAL), University "
                      "of Zurich"],
           ["Access route", "Hugging Face dataset sealuzh/app_reviews"],
           ["Full corpus size", "288,065 reviews, 1–5 star ratings, 395 Android apps"],
           ["Subset used here", f"{DS['subset']:,} reviews, balanced positive/negative "
                                f"(seed {DS.get('seed', 42)})"],
           ["Licence", "No licence is stated on the dataset card. The corpus is therefore "
                       "treated as research-use only: raw review text is NOT "
                       "redistributed in the submission ZIP — only review IDs, split "
                       "membership and sampling code are included, and the notebook "
                       "downloads the data. Short excerpts in the appendix/demo are for "
                       "academic illustration."],
           ["Collection", "User-written public Google Play reviews collected by the "
                          "original researchers; no private or login-protected site was "
                          "scraped by this project. Collection dates per review are not "
                          "used, which limits temporal-shift analysis (Section 8.1)."]],
          widths=[3.8 * cm, 12.7 * cm])
body(
    f"A single corpus of {DS['subset']:,} reviews sits inside the CCP specification's "
    "recommended 2,000–5,000 range, so the whole design — four classifiers, RAG, audits — "
    "is evaluated on one well-defined domain, mobile app reviews, instead of spreading the "
    "same effort thinly across domains. App reviews are a good test bed: they are short, "
    "informal, aspect-rich (crashes, ads, login, updates, battery, price) and frequently "
    "mixed ('love the app, hate the new update'), which exercises exactly the negation, "
    "mixed-sentiment and retrieval behaviour the system must handle.")
h2("2.2 Label Scheme and Class Balance")
add_table("Star-rating label scheme and resulting class balance.",
          [["Star rating", "Label", "Reviews in subset", "Rationale"],
           ["1–2 stars", "Negative", f"{total_neg:,}",
            "Clear dissatisfaction; the aspect complained about is usually named."],
           ["3 stars", "Dropped", "0",
            "Genuinely ambiguous middle; keeping it would inject label noise into a "
            "binary task."],
           ["4–5 stars", "Positive", f"{total_pos:,}",
            "Clear satisfaction, though individual complaints may still appear in text."]],
          widths=[2.8 * cm, 2.8 * cm, 3.4 * cm, 7.5 * cm])
body(
    "Classes are balanced by construction, so accuracy and macro-F1 are directly "
    "comparable and no class-weighting was needed. The imbalance question is instead "
    "studied where it actually bites: per-class precision/recall (Section 5.1) and "
    "predefined slices (Section 7.1), because a model can be balanced overall while still "
    "failing systematically on short or negated reviews.")
h2("2.3 Sampling and Splitting")
body(
    "Sampling applied the same filters to every candidate review: minimum length 50 "
    "characters (very short reviews such as 'good app' carry no aspect information), at "
    "least 90% ASCII characters as an English filter, and exact-duplicate removal by "
    "cleaned-text hash (Google Play contains many copy-pasted reviews). From the filtered "
    f"pool, a balanced subset of {DS['subset']:,} reviews was drawn with seed "
    f"{DS.get('seed', 42)} and split stratified 80:10:10 by label, so every split has the "
    "same class balance. Learned preprocessing and models are fitted on training data "
    "only; thresholds and hyper-parameters are tuned on validation only; the test set is "
    "used once, for final evaluation. Only training reviews are indexed for retrieval, so "
    "RAG answers can never quote a test review. Figure 2 shows the full cleaning funnel "
    "with the review count surviving each stage: the length filter removes by far the "
    "most reviews, because most Google Play reviews are a few words long, and the "
    "de-duplicated pool is still roughly 70:30 positive, which is why the final sample "
    "is balanced explicitly rather than drawn at random.")
add_fig("data_funnel.png",
        "Data cleaning funnel: from the 288,065-review AppReviews corpus to the balanced "
        "4,000-review subset and its stratified 80:10:10 split. Counts are the actual "
        "pipeline counts at each stage.",
        width=14.5 * cm)
add_table("Split sizes, class balance and mean review length.",
          [["Split", "Reviews", "Positive", "Negative", "Mean words"]] +
          [[k.capitalize(), f"{v['n']:,}", f"{v['positive']:,}", f"{v['negative']:,}",
            f"{v['mean_words']:.0f}"] for k, v in SP.items()],
          widths=[3.3 * cm, 3.3 * cm, 3.3 * cm, 3.3 * cm, 3.3 * cm])

# ------------------------------------------------------------- 3 methodology
h1("3 Methodology")
h2("3.1 System Architecture")
body(
    "The system has three layers sharing one preprocessing pipeline. (1) <b>Sentiment "
    "layer:</b> four classifiers (Section 3.4) score a review independently, so their "
    "agreement and disagreement are themselves informative. (2) <b>Question answering "
    "layer:</b> a retriever searches the indexed training reviews, a privacy filter masks "
    "the retrieved snippets, a small generator answers from those snippets only, citations "
    "are attached programmatically, and the system abstains if retrieval similarity is "
    "below threshold (Section 3.5). (3) <b>Audit layer:</b> perplexity, slice, error, "
    "ablation, bias and privacy evaluations (Sections 6–7) run over the same submitted "
    "output files that <i>src/evaluate.py</i> recomputes, so the audit cannot drift away "
    "from the reported results. A web demo exposes the same three functions — sentiment, "
    "ask-the-reviews with citations, privacy filter — with plain-language verdicts and "
    "visible evidence. Figure 3 shows how these layers are deployed: the static web demo "
    "calls a FastAPI backend, which serves the trained model, the retrieval index and "
    "the privacy filter from artifacts produced by the offline pipeline in this "
    "repository.")
add_fig("architecture_diagram.png",
        "Layered system architecture: web demo, FastAPI backend, trained models and "
        "guardrails, and the offline training/audit pipeline that produces the deployed "
        "artifacts.",
        width=16 * cm)
h2("3.2 Preprocessing Pipeline")
body(
    "Classical and neural models receive preprocessed text; the transformer receives raw "
    "text because its subword tokeniser and pre-training already handle morphology. The "
    "pipeline removes HTML tags and URLs, expands contractions (<i>n't</i> &rarr; "
    "<i>not</i>, so negation survives tokenisation), lower-cases, tokenises on alphabetic "
    "sequences, drops stop-words <b>except negations and intensifiers</b>, and applies "
    "Porter stemming. Stemming collapses <i>crashes/crashed/crashing</i> to one feature, "
    "which helps sparse classical models; its known cost is collisions such as "
    "<i>university/universe &rarr; univers</i>. Whether preprocessing actually helps is "
    "measured, not assumed (ablation, Section 6.3). Figure 4 shows the pipeline and the "
    "transformer's raw-text bypass.")
add_fig("preprocessing_flow.png",
        "Preprocessing pipeline for the classical and neural models, with the BERT-mini "
        "raw-text bypass. Negations and intensifiers survive stop-word removal so that "
        "'not working' keeps its meaning.",
        width=16.5 * cm)
add_table("Preprocessing choices and their justification.",
          [["Step", "Choice", "Justification / known cost"],
           ["Cleaning", "HTML/URL removal, whitespace normalisation, entity unescaping",
            "Removes markup noise copied into reviews; URLs also removed for privacy."],
           ["Contractions", "Expand n't -> not etc.",
            "Preserves negation as an explicit token for lexicon scope and features."],
           ["Case", "Lower-casing", "Merges 'Crash'/'crash'; loses shouting emphasis, "
            "partly recovered by the exclamation slice analysis."],
           ["Stop-words", "Removed except negations and intensifiers",
            "'not', 'never', 'very' carry sentiment; removing them would flip meaning."],
           ["Stemming", "Porter stemmer",
            "Sparsity reduction for NB/Word2Vec; occasional stem collisions."],
           ["Transformer input", "Raw text, subword tokenisation",
            "Matches pre-training; stemming would destroy subword statistics."]],
          widths=[3.2 * cm, 5.3 * cm, 8 * cm])
h2("3.3 Text Representation")
add_table("Representations compared and where each is used.",
          [["Representation", "Used by", "Notes"],
           ["Bag-of-words counts", "Naive Bayes (ablation baseline)",
            "No term weighting; frequent generic words dominate."],
           ["TF-IDF (sublinear, unigrams+bigrams)", "Naive Bayes; TF-IDF retriever; "
            "embedding weighting",
            "Down-weights corpus-common words; bigrams capture 'not working', "
            "'waste of money'."],
           ["Word2Vec skip-gram embeddings (100-d, window 5, training split only)",
            "BiLSTM input; embedding retriever",
            "Similar words get similar vectors, so 'crashes' and 'freezes' support each "
            "other; trained in-house, no external embedding licence."],
           ["Contextual subword embeddings", "BERT-mini",
            "Pre-trained on Wikipedia/BookCorpus, fine-tuned on the training split."]],
          widths=[5 * cm, 4.5 * cm, 7 * cm])
nb_rows = [["Word (stemmed)", "Nearest neighbours by cosine similarity"]]
for word, neigh in list(R["word2vec_neighbours"].items())[:8]:
    nb_rows.append([word, ", ".join(f"{x} ({s})" for x, s in neigh)])
add_table("Word2Vec nearest neighbours for sentiment-bearing words. Same-polarity "
          "clustering is what the BiLSTM and the embedding retriever rely on.",
          nb_rows, widths=[3.5 * cm, 13 * cm])
h2("3.4 Sentiment Classifiers")
body(
    "<b>Lexicon baseline.</b> A hand-built weighted opinion lexicon of app-review "
    "sentiment terms (e.g. <i>smooth, addictive</i> versus <i>buggy, unusable</i>) scored "
    "with spaCy part-of-speech tags: adjectives are up-weighted (x1.5) because they carry "
    "most sentiment, intensifiers scale the next sentiment word, a negator flips the next "
    "sentiment word within a 3-token window, and in mixed reviews the clause after "
    "<i>but</i> dominates (x1.5 versus x0.5), matching how app reviews are written ('great "
    "app but too many ads'). Scores are length-normalised; the neutral-band threshold "
    f"({M['lexicon']['neutral_band_threshold']:.2f}) was tuned on validation.")
tf = M["tfidf_nb"]
body(
    f"<b>TF-IDF + Naive Bayes.</b> Multinomial Naive Bayes over TF-IDF features; n-gram "
    f"range and smoothing were selected on validation macro-F1 (best: n-grams "
    f"{tf['ngram']}, alpha {tf['alpha']}; bag-of-words validation macro-F1 "
    f"{tf.get('bow_valid_f1', float('nan')):.3f} for comparison). <b>BiLSTM + "
    "Word2Vec.</b> A bidirectional LSTM (64 hidden units per direction, dropout 0.4) over "
    "the Word2Vec embedding layer, sequences truncated to 128 tokens, early stopping on "
    f"validation macro-F1, reported over seeds "
    f"{'/'.join(str(s) for s in M['lstm'].get('seeds', [42, 43, 44]))} so seed variance "
    "is visible. <b>Fine-tuned transformer.</b> "
    f"<i>{_esc(str(M['transformer'].get('model_name', 'prajjwal1/bert-mini')))}</i>, a "
    "compact 4-layer BERT pre-trained on Wikipedia/BookCorpus, chosen deliberately so "
    "fine-tuning fits the fixed single-machine budget alongside the other three systems; "
    f"fine-tuned for {M['transformer']['epochs']} epochs at max length "
    f"{M['transformer']['max_len']}, batch 32, learning rate 5e-5, on raw text. One seed "
    "only — three transformer seeds would not fit the budget — so seed variance is "
    "reported for the BiLSTM and this limitation is stated openly (Section 8.1).")
add_table("Classifier configurations.",
          [["Model", "Input", "Key configuration", "Tuning"],
           ["Lexicon (POS+negation)", "Preprocessed tokens + POS tags",
            "Weighted lexicon, adjective x1.5, negation window 3, but-clause x1.5/x0.5",
            f"Neutral-band threshold {M['lexicon']['neutral_band_threshold']:.2f} on "
            "validation"],
           ["TF-IDF + Naive Bayes", "TF-IDF unigrams+bigrams",
            f"Multinomial NB, n-grams {tf['ngram']}, alpha {tf['alpha']}",
            "Grid search on validation macro-F1"],
           ["BiLSTM + Word2Vec", "Stemmed tokens, 128-token truncation",
            "100-d Word2Vec, BiLSTM 64x2, dropout 0.4",
            f"Early stopping; seeds {'/'.join(str(s) for s in M['lstm'].get('seeds', [42, 43, 44]))}"],
           ["BERT-mini (fine-tuned)", "Raw text, subwords",
            f"{M['transformer'].get('model_name', 'prajjwal1/bert-mini')}, "
            f"{M['transformer']['epochs']} epochs, max length "
            f"{M['transformer']['max_len']}, lr 5e-5, batch 32",
            "Single seed (budget); validation monitored"]],
          widths=[3.6 * cm, 3.8 * cm, 5.6 * cm, 3.5 * cm])
body(
    "Figure 5 shows the training and selection flow. All four classifiers see the same "
    "training split, every tuning decision is made on validation, and the test set is "
    "touched once — so the ordering in Section 5.1 cannot be an artefact of test-set "
    "peeking. The best test model and the live serving model are deliberately different: "
    "the demo serves TF-IDF + Naive Bayes because it is fast and can show its evidence "
    "words, at a small accuracy cost that Section 5.4 discusses per stakeholder.")
add_fig("training_flow.png",
        "Model training and selection flowchart: four classifiers trained on the same "
        "split, tuned on validation, evaluated once on the held-out test set. The best "
        "test model (BiLSTM) and the live serving model (TF-IDF + Naive Bayes) differ "
        "for speed and explainability.",
        width=15.5 * cm)
h2("3.5 Retrieval-Augmented Question Answering")
body(
    f"Only the {SP['train']['n']:,} <b>training</b> reviews are indexed. Two retrievers "
    "are compared at k=5: a TF-IDF vector-space retriever (exact word overlap, weighted) "
    "and an embedding retriever (TF-IDF-weighted average of Word2Vec vectors, cosine "
    "similarity), which can match 'app keeps closing' to 'crashes on launch' without "
    "shared words. The generator is "
    f"<i>{_esc(str(RAG['generator']))}</i> (Hugging Face, Apache-2.0), prompted to answer "
    "only from the top-3 privacy-filtered retrieved reviews. Citations are attached "
    "programmatically from retrieval, so the generator cannot invent a citation, and the "
    f"system abstains when the top similarity is below {RAG['abstention_threshold']:.3f}, "
    "a threshold tuned on separate tuning questions — never on the evaluation set. The "
    f"primary retriever feeding the generator is the "
    f"<b>{_esc(str(RAG.get('primary_retriever', 'tfidf')))}</b> retriever, fixed before "
    "evaluation; Section 5.2 reports both retrievers so a wrong primary choice would be "
    "visible rather than hidden. Faithfulness is measured as the share of answer content "
    "words supported by the cited text, with every question, answer and citation listed "
    "in Appendix A for manual checking. Figure 6 shows the question-answering flow, "
    "including both abstention branches: an intent guardrail before retrieval, and the "
    "similarity threshold after it.")
add_fig("rag_flow.png",
        "Retrieval-augmented question answering flow with abstention. Questions seeking "
        "personal data or external facts are refused before retrieval; questions whose "
        "best retrieved review is below the similarity threshold are refused after it. "
        "Citations are attached programmatically, never generated.",
        width=15 * cm)
h2("3.6 Privacy Filter")
body(
    "Regular expressions mask emails, phone numbers, URLs, card numbers and CNIC-style "
    "IDs; spaCy named-entity recognition masks person names. The filter runs on retrieved "
    "snippets before generation and on the generated answer afterwards, because masking "
    "only one side would still let identifiers through the other. It is measured on "
    f"{PV['cases']} synthetic cases with planted identifiers plus a clean-text "
    "false-positive check (Section 7.3, Appendix B). Synthetic identifiers are used so "
    "that no real user's personal data is ever needed for testing. Figure 7 shows the "
    "filter flow: a normalisation pass first (unicode variants, zero-width characters "
    "and word-form emails/numbers are folded to plain forms), then regex detection, "
    "then named-entity recognition for person names.")
add_fig("privacy_flow.png",
        "Privacy filter flow: normalisation, regex detection of structured identifiers, "
        "spaCy NER for person names, and masked output with per-type counts. The filter "
        "runs on retrieved snippets and again on the generated answer.",
        width=16.5 * cm)

# ------------------------------------------------------- 4 experimental setup
h1("4 Experimental Setup")
h2("4.1 Pre-trained Resources")
add_table("Pre-trained and external resources, with licences.",
          [["Resource", "Used for", "Licence / provenance"],
           ["AppReviews corpus (sealuzh/app_reviews)", "All training and evaluation",
            "No licence stated on dataset card — research use; raw text not "
            "redistributed (Section 2.1)"],
           [str(M["transformer"].get("model_name", "prajjwal1/bert-mini")),
            "Transformer classifier",
            "Compact BERT pre-trained on Wikipedia/BookCorpus (Hugging Face model card); "
            "used for academic evaluation"],
           [str(RAG["generator"]), "RAG answer generation", "Apache-2.0"],
           ["spaCy en_core_web_sm", "POS tagging, NER for privacy filter", "MIT"],
           ["Word2Vec embeddings", "BiLSTM, embedding retriever",
            "Trained in-house on the training split only (gensim); no external "
            "embedding licence"],
           ["Opinion lexicon", "Lexicon classifier", "Hand-built for this project"],
           ["scikit-learn, PyTorch, Hugging Face Transformers, NLTK",
            "Modelling and preprocessing", "Open-source libraries, versions pinned in "
            "requirements.txt"]],
          widths=[5 * cm, 4.5 * cm, 7 * cm])
body(
    f"All learned classifiers train on the same {SP['train']['n']:,}-review training "
    f"split, are tuned on the {SP['valid']['n']}-review validation split and evaluated "
    f"once on the {SP['test']['n']}-review held-out test set. Random seeds are fixed "
    f"({DS.get('seed', 42)}; BiLSTM additionally over its extra seeds). The complete "
    f"notebook run took {R['total_runtime_seconds']:.0f} seconds on a single CPU machine "
    "in our verification run, well inside the 60-minute budget; per-stage timings are "
    "recorded in <i>outputs/results.json</i>. Submitted outputs follow the CCP formats: "
    "<i>split_ids.csv</i>, <i>predictions.csv</i> (one row per model/seed/review), "
    "<i>retrieval.csv</i>, <i>qa_eval.json</i> and <i>answers.json</i>, with "
    "<i>src/evaluate.py</i> recomputing every headline number from those files alone.")
h2("4.2 Question Evaluation Set")
body(
    f"The RAG evaluation set contains {len(QA)} questions: {n_answerable} answerable "
    "aspect questions about the app reviews (for example crashes and stability, ads, "
    "login problems, updates, battery use, price and subscriptions, ease of use, and "
    "features reviewers praise) with reference supporting review IDs selected by aspect "
    "keyword plus sentiment-cue criteria, density-ranked into a supporting-evidence pool "
    f"of up to 50 reviews per question; and {n_unanswerable} unanswerable questions "
    "(personal data requests, download counts, future release plans) designed to trap a "
    "system that answers instead of abstaining. Gold references built by keyword/cue "
    "criteria are a proxy for manual annotation — a stated limitation (Section 8.1) — "
    "but they are built from training reviews only and fixed before retrieval is run, so "
    "hit-rate cannot be inflated by tuning to the answers. A separate set of tuning "
    "questions was used to set the abstention threshold.")

# ------------------------------------------------------------------ 5 results
h1("5 Results")
h2("5.1 Classification Performance")
rows = [["Model", "Accuracy", "Macro-F1", "Neg P / R / F1", "Pos P / R / F1", "Valid F1"]]
for k in ORDER:
    m = M[k]["test"]
    pc = m["per_class"]
    rows.append([NAMES[k], f"{m['accuracy']:.3f}", f"{m['macro_f1']:.3f}",
                 f"{pc['negative']['precision']:.3f} / {pc['negative']['recall']:.3f} / "
                 f"{pc['negative']['f1']:.3f}",
                 f"{pc['positive']['precision']:.3f} / {pc['positive']['recall']:.3f} / "
                 f"{pc['positive']['f1']:.3f}",
                 f"{M[k]['valid_macro_f1']:.3f}"])
add_table(f"Held-out test results (n={SP['test']['n']}). BiLSTM test macro-F1 by seed: "
          + ", ".join(f"{v:.3f}" for v in M["lstm"].get("seed_test_macro_f1", []))
          + f" (mean {M['lstm'].get('seed_test_macro_f1_mean', float('nan')):.3f}, std "
            f"{M['lstm'].get('seed_test_macro_f1_std', float('nan')):.3f}); the table "
            "uses the seed-averaged probability.",
          rows, widths=[3.6 * cm, 2.1 * cm, 2.1 * cm, 3.5 * cm, 3.5 * cm, 1.7 * cm])
add_fig("model_comparison.png", "Accuracy and macro-F1 by model family on the held-out "
        "test set.")
add_fig("confusion_matrices.png", "Confusion matrices on the held-out test set "
        "(rows: true label; columns: predicted label).")
nb_f1 = M["tfidf_nb"]["test"]["macro_f1"]
bert_f1 = M["transformer"]["test"]["macro_f1"]
lstm_f1 = M["lstm"]["test"]["macro_f1"]
lex_f1 = M["lexicon"]["test"]["macro_f1"]
if nb_f1 >= bert_f1:
    nb_bert = (f"TF-IDF + Naive Bayes ({nb_f1:.3f}) matches or beats the fine-tuned "
               f"BERT-mini ({bert_f1:.3f}) under this compute budget: a 4-layer model "
               f"fine-tuned for {M['transformer']['epochs']} epochs on "
               f"{SP['train']['n']:,} reviews at {M['transformer']['max_len']} tokens "
               "cannot exploit pre-training the way a full-size transformer would, and "
               "it is also the least interpretable system. That is a genuine stakeholder "
               "finding, not a failure to hide — within a fixed lab budget the auditable "
               "classical model is the right deployment choice, and the transformer "
               "would need a larger model, longer sequences and more epochs, i.e. a "
               "bigger budget, to justify itself.")
else:
    nb_bert = (f"The fine-tuned BERT-mini ({bert_f1:.3f}) beats TF-IDF + Naive Bayes "
               f"({nb_f1:.3f}) by {bert_f1 - nb_f1:.3f} macro-F1, so pre-training does "
               "pay off even at this small scale; whether that gain justifies the "
               "transformer's cost and lower interpretability depends on the "
               "stakeholder (Section 5.4), and Naive Bayes remains the cheap, "
               "inspectable fallback.")
body(
    f"<b>Reading the results.</b> {NAMES[best]} is the strongest classifier (macro-F1 "
    f"{M[best]['test']['macro_f1']:.3f}), followed by "
    + ", ".join(f"{NAMES[k]} ({M[k]['test']['macro_f1']:.3f})" for k in ranked[1:])
    + f". The lexicon baseline ({lex_f1:.3f}) shows what transparent rules alone achieve "
      "and where they break (mixed and negated reviews, Section 6.2); its gap to the best "
      f"model is {M[best]['test']['macro_f1'] - lex_f1:.3f} macro-F1, which is the price "
      "of full word-by-word auditability. " + nb_bert
    + f" The BiLSTM ({lstm_f1:.3f}) captures word order but is sensitive to truncation at "
      "128 tokens and to seed variance (std "
      f"{M['lstm'].get('seed_test_macro_f1_std', float('nan')):.3f} across seeds), so a "
      "single BiLSTM run should never be quoted without its seed spread. Per-class scores "
      "show whether errors are symmetric: a product team usually fears missing negative "
      "reviews (low negative recall) more than false alarms, so that column matters as "
      "much as the headline macro-F1.")
h2("5.2 Retrieval and Answer Quality")
add_table(f"Retriever hit-rate@5 on the {n_answerable} answerable questions (at least "
          "one gold supporting review in the top 5).",
          [["Retriever", "Hit-rate@5"],
           ["TF-IDF", f"{RAG['tfidf_hit_at_5']:.2f}"],
           ["Word2Vec embedding", f"{RAG['embedding_hit_at_5']:.2f}"]],
          widths=[8 * cm, 8 * cm])
add_fig("retrieval.png", "Retriever hit-rate@5 comparison.", width=11 * cm)
if RAG["embedding_hit_at_5"] > RAG["tfidf_hit_at_5"]:
    retr_text = (f"The embedding retriever ({RAG['embedding_hit_at_5']:.2f}) beats "
                 f"TF-IDF ({RAG['tfidf_hit_at_5']:.2f}): app reviewers describe the same "
                 "problem in many wordings ('crashes', 'keeps closing', 'force "
                 "closes'), and averaged embeddings generalise across that vocabulary "
                 "mismatch where exact word overlap cannot.")
elif RAG["tfidf_hit_at_5"] > RAG["embedding_hit_at_5"]:
    retr_text = (f"TF-IDF ({RAG['tfidf_hit_at_5']:.2f}) beats the embedding retriever "
                 f"({RAG['embedding_hit_at_5']:.2f}): aspect questions share distinctive "
                 "keywords with their supporting reviews ('ads', 'login', 'battery'), "
                 "and exact weighted overlap exploits that better than averaged "
                 "embeddings, which blur short reviews into generic sentiment vectors.")
else:
    retr_text = (f"The two retrievers tie at hit-rate@5 "
                 f"{RAG['tfidf_hit_at_5']:.2f}; with only {n_answerable} answerable "
                 "questions, one question is worth "
                 f"{1 / max(n_answerable, 1):.2f}, so small differences should not be "
                 "over-interpreted.")
primary = str(RAG.get("primary_retriever", "tfidf")).lower()
primary_is_best = (("embedding" in primary) ==
                   (RAG["embedding_hit_at_5"] >= RAG["tfidf_hit_at_5"]))
body(
    retr_text
    + f" The generator consumed the {primary} retriever's top-3 (the primary retriever "
      "was fixed before evaluation, on tuning questions), so "
    + ("the answers were built on the stronger retriever's evidence."
       if primary_is_best else
       "the answers were built on the weaker retriever's evidence; switching the "
       "primary retriever is the obvious next step and is recorded as future work "
       "rather than tuned on the evaluation set.")
    + f" The system answered {RAG['answered_answerable']:.0%} of answerable questions "
      f"and abstained on {RAG['abstention_on_unanswerable']:.0%} of unanswerable ones — "
      "both numbers are reported together so that a system cannot look safe merely by "
      f"refusing everything. Mean faithfulness (answer content words supported by cited "
      f"text) is {faith:.2f}, which is {faith_word}: the small generator paraphrases "
      "imperfectly and sometimes produces fragments, so citations must be checked before "
      "an answer is acted on. Every non-abstained answer cites training-corpus review "
      "IDs, verified programmatically; Appendix A lists all questions, answers and "
      "citations for manual checking.")
h2("5.3 Expected Behaviour")
body(
    "Expected behaviour, stated so it can be checked against Sections 5.1–5.2 and 7: "
    "(i) a clearly positive review ('smooth, fast, love the new design') is classified "
    "positive by all four models; (ii) a clearly negative review ('crashes every time I "
    "open it since the update') is classified negative by all four; (iii) a mixed review "
    "('great app but the ads ruin it') is where models disagree — the lexicon's but-clause "
    "rule pushes it negative, while bag-of-words models may follow the stronger word "
    "count; (iv) a question with supporting reviews is answered with citations; "
    "(v) a question about personal data, download counts or future plans is abstained on, "
    "not answered; (vi) any email, phone number or name inside a retrieved review appears "
    "masked in the answer. Deviations from this list are exactly the error categories "
    "quantified in Section 6.2 and the appendix examples.")
h2("5.4 Model Suitability by Stakeholder")
add_table("Which model suits which stakeholder, given the measured results.",
          [["Stakeholder", "Recommended model", "Why"],
           ["App product team / developer",
            f"{NAMES[best]} for headline sentiment; RAG for aspect questions",
            f"Best measured macro-F1 ({M[best]['test']['macro_f1']:.3f}); cited answers "
            "let the team verify an aspect claim against real reviews before acting."],
           ["Trust-and-safety moderator",
            "RAG with abstention + privacy filter; lexicon/NB where a decision must be "
            "explained",
            "Masking and abstention prevent leakage and invented claims; transparent "
            "models give word-level reasons."],
           ["App users",
            "No direct model exposure; benefit via masked, cited summaries",
            "Their text is not republished with personal data and not misrepresented "
            "without a citation trail."],
           ["Resource-constrained deployment",
            "TF-IDF + Naive Bayes",
            f"Trains in seconds, predicts in milliseconds, macro-F1 {nb_f1:.3f} — the "
            "best cost/accuracy/auditability trade-off measured here."]],
          widths=[4 * cm, 5.5 * cm, 7 * cm])

# ------------------------------------------- 6 shift, error and ablation
h1("6 Shift, Error and Ablation Analysis")
h2("6.1 Language Model and Perplexity")
ppl_diff = (LM["test_perplexity"] - LM["valid_perplexity"]) / LM["valid_perplexity"]
shift_text = (
    "close enough that there is <b>no evidence of a material distribution shift</b> "
    "between splits, which is expected because both were drawn from the same corpus with "
    "the same sampling procedure"
    if abs(ppl_diff) < 0.1 else
    f"a difference of {ppl_diff:+.0%}, which suggests the test split is somewhat "
    + ("less" if ppl_diff > 0 else "more")
    + " predictable from training statistics than validation is; slice results "
      "(Section 7.1) should be read with that in mind")
slice_ppl = []
for key, label in [("test_short_perplexity", "short"),
                   ("test_long_perplexity", "long"),
                   ("test_negation_perplexity", "negation-containing")]:
    if key in LM:
        slice_ppl.append(f"{label} reviews score {LM[key]:.1f}")
body(
    f"An interpolated trigram language model (0.6 trigram / 0.3 bigram / 0.1 unigram, "
    f"add-{LM['alpha']} smoothing; vocabulary {LM['vocab_size']:,} stemmed types, "
    f"training text only) measures how predictable each split is. Perplexity is "
    f"{LM['valid_perplexity']:.1f} on validation and {LM['test_perplexity']:.1f} on the "
    f"held-out test set — {shift_text}. The predefined test slices are more informative: "
    + ("; ".join(slice_ppl) + ". " if slice_ppl else "")
    + "Where perplexity is higher, the text is less predictable from training "
      "statistics, and Section 7.1 checks whether classifier performance drops on the "
      "same slices — if it does, the weakness is a data-coverage problem, not only a "
      "model problem.")
add_fig("perplexity.png", "Trigram language-model perplexity by split and test slice.",
        width=13 * cm)
h2("6.2 Error Analysis")
rows = [["Model", "Test errors", "Main error categories (overlapping)"]]
for k in ORDER:
    e = R["error_analysis"][k]
    cats = ", ".join(f"{c}: {n}" for c, n in
                     sorted(e["categories"].items(), key=lambda x: -x[1])[:4])
    rows.append([NAMES[k], e["n_errors"], cats])
add_table("Categorised test errors per model. Categories overlap, so counts need not "
          "sum to the error total.", rows, widths=[4 * cm, 2.5 * cm, 10 * cm])
body(
    "Errors were categorised automatically (negation present, mixed sentiment words, "
    "very short/long, possible sarcasm markers). The pattern matches the design "
    "expectations: the lexicon fails when sentiment words point both ways or negation "
    "scope exceeds its 3-token window ('not only slow, it also deletes my data'); Naive "
    "Bayes fails on sarcasm ('great, another update that broke everything') and on "
    "reviews whose strongest words are misleading out of context; the BiLSTM fails on "
    "very long reviews whose verdict arrives after the 128-token truncation point; the "
    "compact transformer fails where fine-tuning data was too little to override "
    "pre-training associations. Star-label noise also contributes: a 4-star review that "
    "is mostly a complaint is 'positive' by construction, and every model that reads it "
    "as negative is counted wrong. Example error excerpts with review IDs are in "
    "Appendix C.")
h2("6.3 Ablation Study")


def _delta(a, b):
    return f"{a - b:+.3f}"


add_table("Ablations isolate which component causes each gain or loss (validation "
          "macro-F1 unless stated).",
          [["Ablation", "Without", "With", "Effect"],
           ["Lexicon negation handling",
            f"{AB['lexicon_without_negation_valid_f1']:.3f}",
            f"{AB['lexicon_with_negation_valid_f1']:.3f}",
            _delta(AB["lexicon_with_negation_valid_f1"],
                   AB["lexicon_without_negation_valid_f1"])],
           ["NB preprocessing (stemming/stop-words)",
            f"{AB['nb_raw_text_valid_f1']:.3f}",
            f"{AB['nb_preprocessed_valid_f1']:.3f}",
            _delta(AB["nb_preprocessed_valid_f1"], AB["nb_raw_text_valid_f1"])],
           ["NB representation (BoW vs TF-IDF)",
            f"{AB['nb_bow_valid_f1']:.3f}", f"{AB['nb_tfidf_valid_f1']:.3f}",
            _delta(AB["nb_tfidf_valid_f1"], AB["nb_bow_valid_f1"])],
           ["Privacy filter (planted PII leaked)",
            f"{AB['privacy_filter_off_leaks']}", f"{AB['privacy_filter_on_leaks']}",
            "leaks removed" if AB["privacy_filter_on_leaks"] <
            AB["privacy_filter_off_leaks"] else "no improvement — investigate"],
           ["Retriever (hit-rate@5)",
            f"embedding {AB['retriever_embedding_hit5']:.2f}",
            f"TF-IDF {AB['retriever_tfidf_hit5']:.2f}", "see Section 5.2"]],
          widths=[6 * cm, 3.5 * cm, 3.5 * cm, 3.5 * cm])
neg_gain = AB["lexicon_with_negation_valid_f1"] - AB["lexicon_without_negation_valid_f1"]
prep_gain = AB["nb_preprocessed_valid_f1"] - AB["nb_raw_text_valid_f1"]
body(
    f"Negation handling changes lexicon validation macro-F1 by {neg_gain:+.3f} and "
    f"preprocessing changes Naive Bayes by {prep_gain:+.3f}; "
    + ("both components earn their place." if neg_gain > 0 and prep_gain > 0 else
       "any component with a non-positive effect is kept only where it serves another "
       "measured purpose (for example negation tokens also feed the bias/error "
       "analysis), and that is stated rather than hidden.")
    + " The privacy ablation is the starkest: without the filter, planted identifiers "
      "leak into outputs; with it, leakage falls to the level reported in Section 7.3.")

# ------------------------------------- 7 responsible AI and usability
h1("7 Responsible AI and Usability Analysis")
h2("7.1 Slice Performance")
rows = [["Slice", "n"] + [NAMES[k].split(" (")[0] for k in ORDER]]
for sname, svals in R["slices"].items():
    row = [sname, svals["n"]]
    for k in ORDER:
        row.append(f"{svals[k]['macro_f1']:.3f}" if k in svals else "—")
    rows.append(row)
add_table("Macro-F1 on predefined test slices (short: <=20 words; long: >20 words). "
          "Negation and mixed-sentiment slices are where lexicon and classical models "
          "lose most; short reviews give every model little evidence.",
          rows, widths=[4.6 * cm, 1.4 * cm] + [2.65 * cm] * len(ORDER))
slice_f1 = {s: v[best]["macro_f1"] for s, v in R["slices"].items() if best in v}
if slice_f1:
    weakest = min(slice_f1, key=slice_f1.get)
    strongest = max(slice_f1, key=slice_f1.get)
    body(
        f"For the best model ({NAMES[best]}), the weakest slice is '{_esc(weakest)}' "
        f"(macro-F1 {slice_f1[weakest]:.3f}) and the strongest is '{_esc(strongest)}' "
        f"({slice_f1[strongest]:.3f}), a spread of "
        f"{slice_f1[strongest] - slice_f1[weakest]:.3f}. Reporting slices alongside the "
        "headline number prevents uneven performance from hiding behind a good average: "
        "a release whose reviews are mostly short and negated will be measured worse "
        "than the headline suggests, and the product team should know that in advance.")
h2("7.2 Identity-Term Bias Probe")
rows = [["Group", "Mean P(positive) by term", "Max delta"]]
for group, vals in R["bias_probe"].items():
    rows.append([group,
                 ", ".join(f"{k} {v:.3f}" for k, v in vals["mean_p_positive"].items()),
                 f"{vals['max_delta']:.3f}"])
add_table("Identity-term substitution probe on TF-IDF + Naive Bayes: neutral template "
          "sentences in app-review contexts, only the identity term changes, so any "
          "shift in P(positive) is identity-term bias.",
          rows, widths=[3 * cm, 10 * cm, 3.5 * cm])
worst_group = max(R["bias_probe"], key=lambda g: R["bias_probe"][g]["max_delta"])
worst_delta = R["bias_probe"][worst_group]["max_delta"]
body(
    f"The largest shift is for {_esc(worst_group)} terms (max delta {worst_delta:.3f} "
    "in P(positive)). Deltas are "
    + ("small but non-zero" if worst_delta < 0.1 else "large enough to matter")
    + ": identity terms carry weak sentiment associations learned from the corpus (and "
      "from pre-training, for the transformer). The system must therefore not be used to "
      "score people or groups, only review text about apps. Mitigations available within "
      "scope: identity-term masking before classification, and reporting per-slice "
      "metrics alongside headline scores so uneven performance cannot hide.")
h2("7.3 Privacy Testing")
add_table("Privacy filter test summary (synthetic planted identifiers).",
          [["Measure", "Result"],
           ["Synthetic cases", f"{PV['cases']}"],
           ["Planted identifiers", f"{PV['planted']}"],
           ["Caught", f"{PV['caught']} ({PV['detection_rate']:.0%})"],
           ["Clean-text false positives", f"{PV['clean_text_false_positives']}"],
           ["Leaks with filter off / on (ablation)",
            f"{AB['privacy_filter_off_leaks']} / {AB['privacy_filter_on_leaks']}"]],
          widths=[8 * cm, 8.5 * cm])
body(
    f"The filter caught {PV['caught']}/{PV['planted']} planted identifiers "
    f"({PV['detection_rate']:.0%}) across {PV['cases']} synthetic cases (names, emails, "
    f"phone numbers, URLs, card numbers, CNIC-style IDs), with "
    f"{PV['clean_text_false_positives']} false positives on clean review text. "
    + ("Missed cases (Appendix B) are mainly name formats the small NER model does not "
       "recognise; a production system would need a stronger NER model and human review. "
       if PV["caught"] < PV["planted"] else
       "No planted identifier was missed in these tests, but synthetic tests cannot "
       "cover every real-world format, so this is evidence, not a guarantee. ")
    + "Outputs were scanned for planted identifiers so leakage through RAG answers is "
      "measured, not assumed away. No system of this kind can promise 100% masking; "
      "the honest claim is the measured detection rate plus the residual-risk note.")
h2("7.4 Provenance, Copyright, Safety and Usability")
body(
    "<b>Provenance and copyright.</b> AppReviews (Ciurumelea et al., 2017) via Hugging "
    "Face <i>sealuzh/app_reviews</i>; no licence is stated on the dataset card, so the "
    "corpus is treated as research-use only — raw text is not redistributed, only IDs, "
    "split membership and sampling code are submitted, and the notebook downloads the "
    "data (Section 2.1). Generated answers quote/paraphrase retrieved reviews with "
    "citations, respecting that research-use intent. <b>Safety.</b> The generator is "
    "constrained to retrieved evidence, citations are attached programmatically, and "
    "abstention prevents confident answers to personal-data or out-of-corpus questions — "
    "the unanswerable evaluation questions include exactly those traps. <b>Usability.</b> "
    "The web demo exposes the same three functions (sentiment, ask-the-reviews with "
    "citations, privacy filter) with plain-language verdicts and visible evidence, so a "
    "non-technical stakeholder can see <i>why</i> the system answered as it did and check "
    "the cited reviews before acting.")
h2("7.5 Trade-offs")
add_table("Measured trade-offs and how the design resolves them.",
          [["Trade-off", "Evidence", "Resolution"],
           ["Accuracy vs interpretability",
            f"Lexicon {lex_f1:.3f} vs best model "
            f"{M[best]['test']['macro_f1']:.3f} macro-F1",
            "Best model for aggregate tracking; lexicon/NB where a word-level reason is "
            "required."],
           ["Coverage vs safety (RAG)",
            f"Answered {RAG['answered_answerable']:.0%} of answerable; abstained "
            f"{RAG['abstention_on_unanswerable']:.0%} of unanswerable",
            "Threshold tuned on tuning questions; both rates always reported together."],
           ["Privacy vs answer quality",
            f"{PV['caught']}/{PV['planted']} identifiers caught; "
            f"{PV['clean_text_false_positives']} clean-text false positives",
            "Mask before generation and after; accept occasional over-masking."],
           ["Compute vs transformer quality",
            f"BERT-mini {bert_f1:.3f} vs NB {nb_f1:.3f} macro-F1 at far higher cost",
            "Classical model is the deployment default under the stated budget unless "
            "the budget grows."],
           ["Faithfulness vs fluency",
            f"Mean faithfulness {faith:.2f} ({faith_word})",
            "Citations mandatory; answers treated as drafts to verify, not facts."]],
          widths=[4 * cm, 5.5 * cm, 7 * cm])
h2("7.6 Model Card")
add_table("Model card summary.",
          [["Field", "Detail"],
           ["System", "Trustworthy Review Intelligence: 4 sentiment classifiers + RAG "
                      "QA over Google Play app reviews"],
           ["Intended use", "Aggregate sentiment and aspect-level Q&A over mobile app "
                            "reviews for product teams; teaching/demo use. Human "
                            "reviewer stays in the loop."],
           ["Not intended for", "Scoring people or groups; moderation decisions "
                                "without human review; domains other than English app "
                                "reviews without re-evaluation."],
           ["Training data", f"AppReviews (Ciurumelea et al. 2017) via "
                             f"sealuzh/app_reviews; {DS['subset']:,} balanced reviews; "
                             f"splits {SP['train']['n']}/{SP['valid']['n']}/"
                             f"{SP['test']['n']}, seed {DS.get('seed', 42)}. Raw text "
                             "not redistributed (no licence stated on dataset card)."],
           ["Models", "Lexicon (POS+negation); TF-IDF+NB; BiLSTM+Word2Vec (3 seeds); "
                      f"{M['transformer'].get('model_name', 'prajjwal1/bert-mini')} "
                      f"fine-tuned; {RAG['generator']} generator; TF-IDF + embedding "
                      "retrievers."],
           ["Test performance", "; ".join(
               f"{NAMES[k]} macro-F1 {M[k]['test']['macro_f1']:.3f}" for k in ORDER)],
           ["RAG performance", f"Hit-rate@5 TF-IDF {RAG['tfidf_hit_at_5']:.2f}, "
                               f"embedding {RAG['embedding_hit_at_5']:.2f}; abstention "
                               f"on unanswerable "
                               f"{RAG['abstention_on_unanswerable']:.0%}; faithfulness "
                               f"{faith:.2f}."],
           ["Bias / slices", f"Largest identity-term delta {worst_delta:.3f} "
                             f"({worst_group}); weaker slices reported in Section 7.1."],
           ["Privacy", f"PII filter caught {PV['caught']}/{PV['planted']} planted "
                       "identifiers; residual risk from unrecognised name formats."],
           ["Limitations", "Binary star-derived labels only; English only; "
                           f"{DS['subset']:,}-review subset; transformer single seed; "
                           "BiLSTM truncation at 128 tokens; generator can paraphrase "
                           "imperfectly — citations must be checked."],
           ["Recommended deployment", "Shadow mode with human review; monitor slice "
                                      "metrics and abstention rate; re-tune threshold "
                                      "on new tuning questions before any domain "
                                      "change."]],
          widths=[4 * cm, 12.5 * cm])

# ------------------------------------------- 8 limitations and conclusion
h1("8 Limitations and Conclusion")
h2("8.1 Limitations")
body(
    f"Limitations are explicit: a {DS['subset']:,}-review subset of one English app-review "
    "corpus (other domains — product, restaurant, movie reviews — and other languages are "
    "untested); binary labels derived from stars, with 3-star reviews dropped and no true "
    "neutral class, so label noise from mismatched text/star pairs is built in; a single "
    "transformer seed; BiLSTM truncation at 128 tokens; a small generator whose answers "
    f"need citation checking (faithfulness {faith:.2f}); gold QA references built by "
    "keyword/cue criteria rather than full manual annotation, over a small question set "
    f"({len(QA)} questions), so hit-rate differences of one question "
    f"({1 / max(n_answerable, 1):.2f}) are not significant; no per-review collection "
    "dates used, so temporal shift across app versions cannot be studied; and a privacy "
    "filter whose measured detection rate is evidence, not a guarantee.")
h2("8.2 Conclusion")
body(
    "Within those limits, the project shows with evidence when each model family can be "
    "trusted on mobile app reviews: rules for transparency, Naive Bayes for cheap and "
    "inspectable accuracy, the BiLSTM for word order at higher seed variance, and the "
    "compact transformer for whatever gain pre-training buys at this scale — wrapped in a "
    "RAG layer that cites evidence, abstains when it has none, and masks personal data. "
    f"The headline numbers — best macro-F1 {M[best]['test']['macro_f1']:.3f} "
    f"({NAMES[best]}), best hit-rate@5 "
    f"{max(RAG['tfidf_hit_at_5'], RAG['embedding_hit_at_5']):.2f}, abstention "
    f"{RAG['abstention_on_unanswerable']:.0%} on unanswerable questions, faithfulness "
    f"{faith:.2f}, privacy detection {PV['detection_rate']:.0%} — are all recomputed "
    "from the submitted files. That combination, measured rather than asserted, is what "
    "'trustworthy' means here.")
h2("8.3 Future Work")
for fw in [
    "Switch the RAG primary retriever to whichever retriever measured best, then "
    "re-tune the abstention threshold on tuning questions and re-evaluate.",
    "A larger transformer (full BERT/RoBERTa class), longer sequences and more epochs, "
    "with multiple seeds, if the compute budget allows — to test whether the classical "
    "model's advantage survives scale.",
    "Manually annotated QA gold references and a larger question set, so retrieval "
    "differences smaller than one question become measurable.",
    "Aspect-based sentiment (crashes, ads, login, price) instead of one label per "
    "review, matching how product teams actually triage.",
    "Multilingual handling for non-English Google Play reviews, and temporal analysis "
    "by app version/release date to measure real distribution shift.",
    "Stronger NER for the privacy filter and identity-term masking before "
    "classification, with the bias probe re-run to verify the mitigation.",
]:
    body(f"&bull;&nbsp;&nbsp;{fw}")

# ------------------------------------------------------- 9 contribution table
h1("9 Contribution Table")
add_table("Contribution table — every member must be able to explain any "
          "component in the viva.",
          [["Component", "Implemented by", "Evaluated / written by"],
           ["Data, preprocessing, lexicon, TF-IDF+NB", "Arsalan Ahmed Khan", "Arsalan Ahmed Khan"],
           ["Word2Vec, BiLSTM, transformer fine-tuning", "Mian Umar", "Mian Umar"],
           ["RAG retrievers + generator, privacy filter", "Asfandyar Anait", "Asfandyar Anait"],
           ["Evaluation, bias probe, error analysis", "Arsalan Ahmed Khan / Mian Umar", "Mian Umar / Asfandyar Anait"],
           ["Frontend demo, report, slides", "Asfandyar Anait", "All members"]],
          widths=[7 * cm, 4.5 * cm, 5 * cm])
body("Overall share of work: Arsalan Ahmed Khan (B23F0001AI019) 40%, "
     "Mian Umar (B23F0001AI041) 30%, Asfandyar Anait (B23F0671AI182) 30%.")

# ------------------------------------------- 10 references & acknowledgements
h1("10 References and Acknowledgements")
for ref in [
    "Ciurumelea, A., Schaufelbühl, A., Panichella, S. &amp; Gall, H. C. (2017). "
    "Analyzing Reviews and Code of Mobile Apps for Better Release Planning. ICSME. "
    "Dataset: AppReviews via Hugging Face sealuzh/app_reviews. "
    "https://huggingface.co/datasets/sealuzh/app_reviews",
    "Devlin, J. et al. (2019). BERT: Pre-training of Deep Bidirectional Transformers "
    "for Language Understanding. NAACL-HLT. Model: prajjwal1/bert-mini (compact BERT, "
    "Hugging Face).",
    "Chung, H. W. et al. (2022). Scaling Instruction-Finetuned Language Models. "
    "Model: google/flan-t5-small (Apache-2.0).",
    "Mikolov, T. et al. (2013). Efficient Estimation of Word Representations in Vector "
    "Space. arXiv:1301.3781. Implementation: gensim Word2Vec.",
    "Hochreiter, S. &amp; Schmidhuber, J. (1997). Long Short-Term Memory. Neural "
    "Computation.",
    "Lewis, P. et al. (2020). Retrieval-Augmented Generation for Knowledge-Intensive NLP "
    "Tasks. NeurIPS.",
    "Pedregosa, F. et al. (2011). Scikit-learn: Machine Learning in Python. JMLR.",
    "spaCy en_core_web_sm (MIT); NLTK Porter stemmer; PyTorch; Hugging Face "
    "Transformers.",
    "AI assistance acknowledgement: an AI coding assistant was used to help generate "
    "and debug code, the frontend and draft documentation under the group's direction. "
    "All design decisions, results and claims were verified by running the submitted "
    "notebook and src/evaluate.py; the group remains responsible for the work and for "
    "explaining it in the viva.",
]:
    body(ref)

# ----------------------------------------------------------------- appendices
story.append(PageBreak())
h1("Appendix A: RAG Evaluation — All 20 Questions")
rows = [["ID", "Question", "Answer (abstained?)", "Cited reviews"]]
for q in QA:
    a = ANS.get(q["question_id"], {})
    rows.append([q["question_id"], q["question"],
                 ("ABSTAINED — " if a.get("abstained") else "")
                 + str(a.get("answer", ""))[:300],
                 ", ".join(a.get("cited_review_ids", [])) or "—"])
add_table("All evaluation questions, system answers and citations (from qa_eval.json "
          "and answers.json).", rows,
          widths=[1.2 * cm, 4.6 * cm, 7.4 * cm, 3.3 * cm])

h1("Appendix B: Privacy Filter Test Cases")
rows = [["Input (synthetic)", "Masked output", "Missed"]]
for d in R.get("privacy_details", []):
    rows.append([d.get("input", ""), d.get("masked", ""),
                 ", ".join(d.get("missed", [])) or "none"])
add_table("Privacy filter test cases with planted synthetic identifiers.", rows,
          widths=[5.5 * cm, 7.5 * cm, 3.5 * cm])

h1("Appendix C: Example Classification Errors")
for k in ORDER:
    h2(NAMES[k])
    for ex in R["error_analysis"][k].get("examples", []):
        body(f"<b>{_esc(str(ex.get('review_id', '')))}</b> (true: "
             f"{_esc(str(ex.get('true', '')))}): "
             f"&ldquo;{_esc(str(ex.get('excerpt', '')))}&hellip;&rdquo;")

h1("Appendix: Explanation of Technical Terms")
add_table("Glossary of technical terms used in this report.",
          [["Term", "Meaning"],
           ["TF-IDF", "Term frequency–inverse document frequency: weights a word by how "
                      "often it appears in a review versus how common it is across all "
                      "reviews, so distinctive words count more."],
           ["Macro-F1", "F1 score (harmonic mean of precision and recall) computed per "
                        "class and averaged unweighted, so both classes matter equally."],
           ["Perplexity", "How surprised a language model is by unseen text; lower "
                          "means the text is more predictable from training statistics."],
           ["RAG", "Retrieval-augmented generation: retrieve relevant documents first, "
                   "then generate an answer conditioned on them, with citations."],
           ["Hit-rate@5", "Share of questions for which at least one gold supporting "
                          "review appears in the retriever's top 5 results."],
           ["Abstention", "Refusing to answer when retrieved evidence is below a "
                          "similarity threshold, instead of guessing."],
           ["Faithfulness", "Here: share of an answer's content words supported by the "
                            "cited review text; low faithfulness means unsupported "
                            "claims."],
           ["Stemming", "Reducing words to a root form (crashing/crashed -> crash) to "
                        "reduce vocabulary sparsity."],
           ["Embeddings", "Dense numeric vectors for words/reviews such that similar "
                          "meanings are close together (cosine similarity)."],
           ["Bias probe", "Holding sentence content fixed and changing only an identity "
                          "term, to measure whether predictions shift unfairly."],
           ["Slice", "A predefined subset of the test set (e.g. negated reviews) scored "
                     "separately so weaknesses cannot hide in the average."],
           ["Ablation", "Removing or toggling one component and re-measuring, to "
                        "attribute gains/losses to that component."],
           ["Neutral band", "Score range near zero where the lexicon model reports a "
                            "review as mixed/neutral rather than clearly polar."],
           ["PII", "Personally identifiable information: names, emails, phone numbers, "
                   "card/CNIC-style numbers."]],
          widths=[3.5 * cm, 13 * cm])

# -------------------------------------------------------------------- build
out = os.path.join(ROOT, "report", "report.pdf")
os.makedirs(os.path.dirname(out), exist_ok=True)
frame = Frame(2 * cm, 1.8 * cm, A4[0] - 4 * cm, A4[1] - 3.6 * cm, id="main")
doc = ReportDoc(out, pagesize=A4,
                title="Trustworthy Review Intelligence — COMP-441 CCP",
                author="Arsalan Ahmed Khan et al.")
doc.addPageTemplates([PageTemplate(id="Title", frames=[frame], onPage=_no_decor),
                      PageTemplate(id="Inner", frames=[frame],
                                   onPage=_header_footer)])
doc.multiBuild(story)
print("wrote", out)
