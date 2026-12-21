"""Generate the flow/architecture diagrams for report/report.pdf.

Drawn with matplotlib patches in one consistent style (cobalt -> azure ->
cyan, matching the web demo) and saved as high-DPI PNGs in figures/.
Counts in the data funnel are the real pipeline counts, recomputed from
sealuzh/app_reviews with the exact filters in src/tri.py:
288,065 raw -> 264,869 after dropping 3-star -> 89,260 after >=50 chars
-> 88,759 after >=90% ASCII -> 87,830 after de-duplication
(61,727 positive / 26,103 negative) -> balanced 4,000 sample.
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse, FancyBboxPatch, Polygon

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(ROOT, "figures")
os.makedirs(FIG, exist_ok=True)

plt.rcParams["font.family"] = "DejaVu Sans"
INK = "#1A1A2E"
COBALT = "#1D4ED8"
AZURE = "#0284C7"
CYAN = "#0891B2"
LIGHT = "#EFF4FF"
LIGHT2 = "#E0F2FE"
LIGHT3 = "#ECFEFF"
GREY = "#475569"
EDGE = "#93C5FD"


def canvas(ymax=62, w=9.2):
    fig, ax = plt.subplots(figsize=(w, w * ymax / 100), dpi=300)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, ymax)
    ax.axis("off")
    fig.subplots_adjust(left=0.01, right=0.99, top=0.99, bottom=0.01)
    return fig, ax


def box(ax, x, y, w, h, text, fc=LIGHT, tc=INK, fs=10, bold_first=False,
        ec=EDGE, lw=1.2):
    ax.add_patch(FancyBboxPatch(
        (x, y), w, h, boxstyle="round,pad=0.25,rounding_size=1.6",
        fc=fc, ec=ec, lw=lw, zorder=2))
    lines = text.split("\n")
    if bold_first and len(lines) > 1:
        step = 2.75
        top = y + h / 2 + (len(lines) - 1) * step / 2
        ax.text(x + w / 2, top, lines[0], ha="center", va="center",
                fontsize=fs + 0.6, color=tc, fontweight="bold", zorder=3)
        ax.text(x + w / 2, top - step - (len(lines) - 2) * step / 2,
                "\n".join(lines[1:]), ha="center", va="center",
                fontsize=fs - 0.7, color=tc, zorder=3, linespacing=1.45)
    else:
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
                fontsize=fs, color=tc, zorder=3, linespacing=1.45,
                fontweight="bold" if bold_first else "normal")


def arrow(ax, x1, y1, x2, y2, color=COBALT, lw=1.6, style="-"):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle="-|>", color=color, lw=lw,
                                linestyle=style, shrinkA=1, shrinkB=1),
                zorder=1)


def label(ax, x, y, text, fs=9, color=GREY):
    ax.text(x, y, text, ha="center", va="center", fontsize=fs, color=color,
            style="italic", zorder=4,
            bbox=dict(fc="white", ec="none", pad=1.2))


def save(fig, name):
    fig.savefig(os.path.join(FIG, name), facecolor="white")
    plt.close(fig)
    print("wrote figures/" + name)


# ------------------------------------------------------------- 1 use case
def usecase():
    fig, ax = canvas(ymax=62)
    ax.add_patch(FancyBboxPatch((30, 4), 44, 54,
                                boxstyle="round,pad=0.3,rounding_size=2",
                                fc="#F8FAFF", ec=COBALT, lw=1.6, zorder=0))
    ax.text(52, 55.2, "Trustworthy Review Intelligence", ha="center",
            fontsize=11.5, fontweight="bold", color=COBALT)
    cases = [(52, 47, "Classify review\nsentiment"),
             (52, 36.5, "Ask aspect questions\n(cited answers, abstention)"),
             (52, 26, "Mask personal\ndata"),
             (52, 15.5, "Audit bias, slices\n& privacy")]
    for cx, cy, t in cases:
        ax.add_patch(Ellipse((cx, cy), 34, 8.6, fc=LIGHT, ec=AZURE,
                             lw=1.4, zorder=2))
        ax.text(cx, cy, t, ha="center", va="center", fontsize=10,
                color=INK, zorder=3, linespacing=1.35)

    def actor(x, y, name):
        ax.plot([x], [y + 4.6], "o", ms=13, mfc="white", mec=INK, mew=1.8,
                zorder=3)
        ax.plot([x, x], [y + 3.4, y - 0.6], color=INK, lw=1.8, zorder=3)
        ax.plot([x - 2.6, x + 2.6], [y + 2.2, y + 2.2], color=INK, lw=1.8,
                zorder=3)
        ax.plot([x, x - 2.4], [y - 0.6, y - 4.2], color=INK, lw=1.8, zorder=3)
        ax.plot([x, x + 2.4], [y - 0.6, y - 4.2], color=INK, lw=1.8, zorder=3)
        ax.text(x, y - 7.2, name, ha="center", va="center", fontsize=10,
                color=INK, fontweight="bold", linespacing=1.3)

    actor(12, 47, "App product\nteam")
    actor(12, 24, "Trust-and-safety\nmoderator")
    actor(88, 47, "Analyst /\nauditor")
    actor(88, 24, "App users\n(reviewers)")
    arrow(ax, 16, 47, 35.5, 47, lw=1.4)
    arrow(ax, 16, 45.5, 35.5, 38, lw=1.4)
    arrow(ax, 16, 26, 35.5, 27.5, lw=1.4)
    arrow(ax, 16, 22.5, 35.5, 16.5, lw=1.4)
    arrow(ax, 84, 47, 68.5, 47, lw=1.4)
    arrow(ax, 84, 45.5, 68.5, 17.5, lw=1.4)
    arrow(ax, 84, 26, 68.5, 26, lw=1.4, style=(0, (4, 2.5)), color=GREY)
    label(ax, 76.5, 29.3, "protected by", fs=8.5)
    arrow(ax, 84, 22.5, 68.5, 44.5, lw=1.2, style=(0, (4, 2.5)), color=GREY)
    label(ax, 80.5, 35, "reviews\nanalysed", fs=8.5)
    save(fig, "usecase_diagram.png")


# ---------------------------------------------------------- 2 architecture
def architecture():
    fig, ax = canvas(ymax=61)
    layers = [
        (49, "Presentation layer — web demo (GitHub Pages)",
         "Sentiment tool  •  Ask-the-reviews (citations)  •  Privacy tool  •  "
         "live status pill, browser fallback", COBALT),
        (36.5, "API layer — FastAPI backend (Render)",
         "/api/sentiment   /api/ask   /api/privacy   /api/health\n"
         "input length caps • CORS restricted to the demo origin", AZURE),
        (24, "Service layer — trained models & guardrails",
         "TF-IDF + Naive Bayes serving model  •  TF-IDF RAG index over 3,200 "
         "training reviews\nprivacy filter (regex + NER)  •  abstention "
         "threshold 0.08  •  citations attached in code", CYAN),
        (8, "Offline pipeline & data (this repository)",
         "AppReviews corpus → cleaning → 4,000 balanced reviews → 4 "
         "classifiers + RAG + audits\nsrc/evaluate.py recomputes every "
         "reported number  •  serving artifacts (.npz / JSON, no pickle)",
         INK),
    ]
    for y, title, sub, colour in layers:
        box(ax, 6, y, 88, 10.5, title + "\n" + sub, fc="white",
            ec=colour, lw=1.8, fs=10, bold_first=True)
        ax.add_patch(FancyBboxPatch(
            (6, y), 2.2, 10.5,
            boxstyle="round,pad=0.02,rounding_size=0.8",
            fc=colour, ec=colour, zorder=3))
    for y in (49, 36.5, 24):
        arrow(ax, 42, y, 42, y - 2.2)
    arrow(ax, 62, 18.5, 62, 24, style=(0, (4, 2.5)), color=GREY)
    label(ax, 70, 21.2, "artifacts deployed", fs=8.5)
    save(fig, "architecture_diagram.png")


# ------------------------------------------------------------ 3 data funnel
def funnel():
    fig, ax = canvas(ymax=66)
    steps = [
        ("288,065  raw Google Play reviews  (395 apps, 1–5 stars)", 94,
         COBALT),
        ("264,869  after dropping ambiguous 3-star reviews", 88, "#2563EB"),
        ("89,260  after minimum-length filter  (≥ 50 characters)", 82, AZURE),
        ("88,759  after English filter  (≥ 90% ASCII characters)", 76,
         "#0EA5E9"),
        ("87,830  after exact-duplicate removal  (61,727 pos / 26,103 neg)",
         72, CYAN),
        ("4,000  balanced sample, seed 42  (2,000 pos / 2,000 neg)", 68,
         "#0E7490"),
    ]
    y = 58.5
    for text, w, colour in steps:
        box(ax, (100 - w) / 2, y, w, 6.2, text, fc=colour, tc="white",
            fs=10.5, ec=colour)
        arrow(ax, 50, y, 50, y - 1.9)
        y -= 8.1
    label(ax, 50, 13.6, "stratified 80 : 10 : 10 split by label", fs=9)
    for x, t in [(6, "Train\n3,200"), (38, "Validation\n400"),
                 (70, "Test\n400")]:
        box(ax, x, 1, 24, 7.5, t, fc=LIGHT, ec=COBALT, fs=10.5,
            bold_first=True)
        arrow(ax, 50, 11.8, x + 12, 8.8)
    save(fig, "data_funnel.png")


# --------------------------------------------------------- 4 preprocessing
def preprocessing():
    fig, ax = canvas(ymax=40)
    steps = [
        ("Raw\nreview", LIGHT3),
        ("Clean\nHTML / URLs out\nn't → not, lowercase", LIGHT2),
        ("Tokenise\nalphabetic\nsequences", LIGHT),
        ("Stop-words out\nnegations &\nintensifiers kept", LIGHT),
        ("Porter\nstemming\ncrashes → crash", LIGHT2),
        ("Features\nTF-IDF 1–2g\nWord2Vec\nlexicon + POS", "#DBEAFE"),
    ]
    for i, (t, fc) in enumerate(steps):
        x = 0.6 + i * 16.8
        box(ax, x, 23, 14.8, 15.5, t, fc=fc, ec=AZURE, fs=9.6,
            bold_first=True)
        if i:
            arrow(ax, x - 2, 30.7, x, 30.7)
    box(ax, 34, 2, 32, 12,
        "BERT-mini path\nraw text → subword tokeniser\n(no stemming — "
        "matches pre-training)", fc="white", ec=CYAN, fs=9.8,
        bold_first=True)
    arrow(ax, 8, 23, 8, 8, color=CYAN)
    arrow(ax, 8, 8, 34, 8, color=CYAN)
    label(ax, 21, 11, "transformer bypass", fs=9, color=CYAN)
    arrow(ax, 66, 8, 92, 8, color=CYAN)
    arrow(ax, 92, 8, 92, 23, color=CYAN)
    save(fig, "preprocessing_flow.png")


# ------------------------------------------------------ 5 training/selection
def training():
    fig, ax = canvas(ymax=62)
    box(ax, 34, 54, 32, 6.5, "Training split — 3,200 reviews", fc=COBALT,
        tc="white", fs=10.5, ec=COBALT, bold_first=True)
    models = [(1, "Lexicon\nPOS + negation\nneutral band"),
              (26, "TF-IDF +\nNaive Bayes\ngrid search"),
              (51, "BiLSTM +\nWord2Vec\n3 seeds, early stop"),
              (76, "BERT-mini\nfine-tuned\nraw text, 1 seed")]
    for x, t in models:
        box(ax, x, 40, 23, 10.5, t, fc=LIGHT, ec=AZURE, fs=9.8,
            bold_first=True)
        arrow(ax, 50, 54, x + 11.5, 51.2)
    box(ax, 22, 29.5, 56, 7,
        "Validation split — 400 reviews\ntune thresholds & hyper-parameters "
        "only here", fc=LIGHT2, ec=AZURE, fs=10, bold_first=True)
    for x, _ in models:
        arrow(ax, x + 11.5, 40, 50, 37.2)
    box(ax, 22, 19, 56, 7,
        "Test split — 400 reviews, used once\naccuracy • macro-F1 • "
        "per-class precision / recall", fc=LIGHT3, ec=CYAN, fs=10,
        bold_first=True)
    arrow(ax, 50, 29.5, 50, 26.7)
    box(ax, 3, 4, 44, 11,
        "Best test result\nBiLSTM + Word2Vec — 85.5% accuracy",
        fc=COBALT, tc="white", fs=10.5, ec=COBALT, bold_first=True)
    box(ax, 53, 4, 44, 11,
        "Live serving model\nTF-IDF + Naive Bayes — 84.5%\nfast, "
        "explainable evidence words", fc="white", ec=COBALT, fs=10,
        bold_first=True)
    arrow(ax, 38, 19, 25, 15.7)
    arrow(ax, 62, 19, 75, 15.7)
    save(fig, "training_flow.png")


# ------------------------------------------------------------------ 6 RAG
def rag():
    fig, ax = canvas(ymax=68)
    box(ax, 36, 61, 28, 6, "User question", fc=COBALT, tc="white", fs=11,
        ec=COBALT, bold_first=True)
    cx, cy = 50, 52
    ax.add_patch(Polygon([(cx, cy + 5.5), (cx + 19, cy), (cx, cy - 5.5),
                          (cx - 19, cy)], closed=True, fc="#FEF9C3",
                         ec="#CA8A04", lw=1.5, zorder=2))
    ax.text(cx, cy, "Personal-data or\nexternal-fact intent?", ha="center",
            va="center", fontsize=9.8, color=INK, zorder=3, linespacing=1.35)
    arrow(ax, 50, 61, 50, 58.2)
    box(ax, 78, 48, 21, 8, "Abstain\n(no evidence\nin reviews)",
        fc="#FEF2F2", ec="#DC2626", fs=9.8, bold_first=True)
    arrow(ax, 69, 52, 78, 52, color="#DC2626")
    label(ax, 73.5, 54.6, "yes", fs=9, color="#DC2626")
    box(ax, 24, 37.5, 52, 7.5,
        "Retrieve top-5 training reviews\nTF-IDF retriever (embedding "
        "retriever compared)", fc=LIGHT, ec=AZURE, fs=10, bold_first=True)
    arrow(ax, 50, 46.5, 50, 45.7)
    label(ax, 54, 46.1, "no", fs=9)
    cx, cy = 50, 29.5
    ax.add_patch(Polygon([(cx, cy + 5.5), (cx + 19, cy), (cx, cy - 5.5),
                          (cx - 19, cy)], closed=True, fc="#FEF9C3",
                         ec="#CA8A04", lw=1.5, zorder=2))
    ax.text(cx, cy, "Top similarity\n≥ 0.08?", ha="center", va="center",
            fontsize=10, color=INK, zorder=3, linespacing=1.35)
    arrow(ax, 50, 37.5, 50, 35.7)
    arrow(ax, 69, 29.5, 88.5, 29.5, color="#DC2626")
    arrow(ax, 88.5, 29.5, 88.5, 48, color="#DC2626")
    label(ax, 74, 32.1, "no", fs=9, color="#DC2626")
    box(ax, 3, 6, 44, 10,
        "Privacy-mask top-3 snippets →\nFLAN-T5 answers from snippets only",
        fc=LIGHT2, ec=AZURE, fs=10, bold_first=True)
    box(ax, 53, 6, 44, 10,
        "Attach citations in code →\nmask answer → cited answer shown",
        fc=LIGHT3, ec=CYAN, fs=10, bold_first=True)
    arrow(ax, 42, 25, 25, 16.7)
    label(ax, 29, 22.5, "yes", fs=9)
    arrow(ax, 47, 11, 53, 11)
    save(fig, "rag_flow.png")


# -------------------------------------------------------------- 7 privacy
def privacy():
    fig, ax = canvas(ymax=42)
    steps = [
        ("Input\ntext", LIGHT3, AZURE),
        ("Normalise\nunicode, zero-width,\nword-form email /\nnumbers",
         LIGHT2, AZURE),
        ("Regex detection\nemail • phone • card\nCNIC • URL • handle",
         LIGHT, COBALT),
        ("NER detection\nperson names\n(spaCy)", LIGHT, COBALT),
        ("Masked output\n[EMAIL] [PHONE]\n[PERSON] … + counts",
         "#DBEAFE", COBALT),
    ]
    for i, (t, fc, ec) in enumerate(steps):
        x = 0.6 + i * 20.2
        box(ax, x, 24, 18.2, 16, t, fc=fc, ec=ec, fs=9.6, bold_first=True)
        if i:
            arrow(ax, x - 2, 32, x, 32)
    box(ax, 12, 3, 76, 12,
        "Applied twice in question answering\nto retrieved snippets "
        "before generation, and to the generated answer afterwards",
        fc="white", ec=CYAN, fs=10, bold_first=True)
    arrow(ax, 50, 24, 50, 15.7, color=CYAN, style=(0, (4, 2.5)))
    save(fig, "privacy_flow.png")


if __name__ == "__main__":
    usecase()
    architecture()
    funnel()
    preprocessing()
    training()
    rag()
    privacy()
