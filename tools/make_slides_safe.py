#!/usr/bin/env python3
"""SAFE rebuild of COMP-441 TRI presentation (2026-12-21, third attempt).

Previous deck was rejected by Microsoft PowerPoint ("can't read") three times
due to hand-authored XML (gradient-text element order, duplicate effectLst,
and one further unidentified construct). This version uses ONLY the
python-pptx native API: no hand-written XML, no custom timing/animEffect,
no Morph/AlternateContent, no manual gradFill/effectLst/shadow XML, no
custGeom. Gradients use the library's native fill.gradient() API
(python-pptx 1.0.2). The single exception is the slide transition, copied
verbatim from a real SlidesCarnival deck
(~/workspace/presentation-training/minimal-thesis-defense.pptx):
    <p:transition><p:fade/></p:transition>
inserted as the last child of <p:sld>, exactly where that deck has it.
No per-shape animations.

Design language unchanged: cobalt -> azure -> cyan, glass-ish layered cards,
big numbers, flow/funnel/bars as standard autoshapes. Numbers from
outputs/results.json (verified): LSTM 85.5, BERT-mini 85.3, NB 84.5,
lexicon 79.5, RAG hit@5 0.60, abstention 5/5, privacy 19/20 + 38/38,
faithfulness 0.92, bias delta 0.090, corpus 288,065 -> 87,830 -> 4,000.
"""
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from lxml import etree

NAVY = RGBColor(0x0B, 0x14, 0x30)
NAVY2 = RGBColor(0x0F, 0x1A, 0x38)
CARD_D = RGBColor(0x16, 0x26, 0x5A)   # glass-ish card on dark
CARD_D2 = RGBColor(0x1B, 0x30, 0x6E)
COBALT = RGBColor(0x1D, 0x4E, 0xD8)
AZURE = RGBColor(0x0E, 0xA5, 0xE9)
CYAN = RGBColor(0x22, 0xD3, 0xEE)
ICE = RGBColor(0xA5, 0xF3, 0xFC)
OFF = RGBColor(0xF6, 0xF9, 0xFD)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
INK = RGBColor(0x12, 0x20, 0x42)
MUTE = RGBColor(0x52, 0x63, 0x85)
MUTE_D = RGBColor(0xB4, 0xC6, 0xEC)
LINE_L = RGBColor(0xC9, 0xDD, 0xF5)
FONT = "Arial"
W, H = 13.333, 7.5
TOTAL = 13

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(W), Inches(H)
BLANK = prs.slide_layouts[6]
page = [0]


def slide(dark=False):
    s = prs.slides.add_slide(BLANK)
    page[0] += 1
    # background
    bg = shape(s, MSO_SHAPE.RECTANGLE, 0, 0, W, H,
               grad=(NAVY, NAVY2) if dark else (OFF, RGBColor(0xE8, 0xF2, 0xFC)),
               angle=35)
    # decorative orbs (layered solid ovals, native API only)
    if dark:
        shape(s, MSO_SHAPE.OVAL, 10.6, -2.2, 4.6, 4.6, fill=RGBColor(0x12, 0x2B, 0x66))
        shape(s, MSO_SHAPE.OVAL, 11.5, -1.3, 2.8, 2.8, fill=RGBColor(0x14, 0x3A, 0x7A))
        shape(s, MSO_SHAPE.OVAL, -1.6, 5.6, 3.4, 3.4, fill=RGBColor(0x10, 0x24, 0x58))
        shape(s, MSO_SHAPE.OVAL, 12.35, 0.55, 0.16, 0.16, fill=CYAN)
        shape(s, MSO_SHAPE.OVAL, 0.55, 6.55, 0.13, 0.13, fill=AZURE)
    else:
        shape(s, MSO_SHAPE.OVAL, 11.2, -2.4, 4.2, 4.2, fill=RGBColor(0xDB, 0xEC, 0xFD))
        shape(s, MSO_SHAPE.OVAL, -1.8, 5.9, 3.2, 3.2, fill=RGBColor(0xE2, 0xF0, 0xFE))
        shape(s, MSO_SHAPE.OVAL, 12.35, 0.55, 0.16, 0.16, fill=AZURE)
    footer(s, dark)
    return s


def shape(s, kind, x, y, w, h, fill=None, grad=None, angle=45.0,
          line=None, line_w=1.0, adj=None):
    sh = s.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    if adj is not None:
        try:
            sh.adjustments[0] = adj
        except Exception:
            pass
    if grad is not None:
        sh.fill.gradient()
        sh.fill.gradient_stops[0].color.rgb = grad[0]
        sh.fill.gradient_stops[0].position = 0.0
        sh.fill.gradient_stops[1].color.rgb = grad[1]
        sh.fill.gradient_stops[1].position = 1.0
        sh.fill.gradient_angle = angle
    elif fill is not None:
        sh.fill.solid()
        sh.fill.fore_color.rgb = fill
    else:
        sh.fill.background()
    if line is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = line
        sh.line.width = Pt(line_w)
    sh.shadow.inherit = False
    sh.text_frame.word_wrap = True
    return sh


def card(s, x, y, w, h, dark=False, grad=None):
    """Glass-ish layered card: offset under-layer + main rounded rect."""
    shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, x + 0.07, y + 0.09, w, h,
          fill=RGBColor(0x0A, 0x1E, 0x4A) if dark else RGBColor(0xD6, 0xE6, 0xFA),
          adj=0.07)
    return shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h,
                 fill=None if grad else (CARD_D if dark else WHITE),
                 grad=grad,
                 line=CYAN if dark else AZURE, line_w=1.4, adj=0.07)


def text(s, x, y, w, h, paras, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP,
         line_spacing=1.0, space_after=0):
    """paras: list of paragraphs; each is list of (txt, size, bold, colour)."""
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, runs in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        p.space_after = Pt(space_after)
        for txt, size, bold, colour in runs:
            r = p.add_run()
            r.text = txt
            r.font.name = FONT
            r.font.size = Pt(size)
            r.font.bold = bold
            r.font.color.rgb = colour
    return tb


def header(s, kicker, title, dark=False, title_size=40):
    shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, 0.7, 0.62, 0.55, 0.09,
          grad=(COBALT, CYAN), adj=0.5)
    text(s, 1.42, 0.47, 10.5, 0.4,
         [[(kicker, 15, True, CYAN if dark else COBALT)]])
    text(s, 0.7, 0.92, 12.0, 1.5,
         [[(title, title_size, True, WHITE if dark else INK)]],
         line_spacing=1.02)


def footer(s, dark=False):
    c = MUTE_D if dark else MUTE
    text(s, 0.7, 7.02, 8.0, 0.3,
         [[("Trustworthy Review Intelligence · COMP-441", 11, False, c)]])
    text(s, 12.0, 7.02, 0.65, 0.3,
         [[("%02d" % page[0], 11, True, c)]], align=PP_ALIGN.RIGHT)
    shape(s, MSO_SHAPE.RECTANGLE, 0.7, 7.38, 11.93, 0.045,
          fill=RGBColor(0x24, 0x3A, 0x6E) if dark else LINE_L)
    shape(s, MSO_SHAPE.RECTANGLE, 0.7, 7.38, 11.93 * page[0] / TOTAL, 0.045,
          grad=(COBALT, CYAN), angle=0)


def chip(s, x, y, w, big, small):
    card(s, x, y, w, 1.25, dark=True)
    text(s, x + 0.25, y + 0.14, w - 0.5, 0.62,
         [[(big, 34, True, CYAN)]], align=PP_ALIGN.CENTER)
    text(s, x + 0.15, y + 0.82, w - 0.3, 0.35,
         [[(small, 12.5, False, MUTE_D)]], align=PP_ALIGN.CENTER)


# ---------------------------------------------------------------- slide 1
s = slide(dark=True)
text(s, 0.7, 0.75, 12.0, 0.4,
     [[("COMP-441 · NATURAL LANGUAGE PROCESSING · CCP", 15, True, CYAN)]])
text(s, 0.7, 1.35, 12.2, 2.3,
     [[("Trustworthy", 66, True, WHITE)],
      [("Review ", 66, True, WHITE), ("Intelligence", 66, True, CYAN)]],
     line_spacing=1.0)
text(s, 0.7, 3.55, 11.5, 0.6,
     [[("Sentiment + evidence-based answers on mobile app reviews",
        24, False, MUTE_D)]])
chip(s, 0.7, 4.45, 3.7, "85.5%", "best test accuracy · LSTM")
chip(s, 4.8, 4.45, 3.7, "4,000", "balanced app reviews")
chip(s, 8.9, 4.45, 3.7, "LIVE", "live demo · backend connected")
text(s, 0.7, 6.05, 12.0, 0.75,
     [[("Arsalan Ahmed Khan (B23F0001AI019)   ·   Mian Umar (B23F0001AI041)"
        "   ·   Asfandyar Anait (B23F0671AI182)", 15, True, WHITE)],
      [("BS Artificial Intelligence, 7th Semester · PAF-IAST",
        14, False, MUTE_D)]], space_after=4)

# ---------------------------------------------------------------- slide 2
s = slide()
header(s, "ROADMAP", "What we will show")
rows = [("01", "The problem", "why app reviews need trust"),
        ("02", "Our system", "classify, ask, protect"),
        ("03", "Data + models", "4,000 reviews, four classifiers"),
        ("04", "Results", "accuracy, RAG, privacy, bias"),
        ("05", "Live demo", "working site + backend")]
for i, (n, t, d) in enumerate(rows):
    y = 2.15 + i * 0.92
    card(s, 0.7, y, 11.93, 0.78)
    disc = shape(s, MSO_SHAPE.OVAL, 0.95, y + 0.13, 0.52, 0.52,
                 grad=(COBALT, AZURE))
    text(s, 0.95, y + 0.24, 0.52, 0.35, [[(n, 15, True, WHITE)]],
         align=PP_ALIGN.CENTER)
    text(s, 1.85, y + 0.2, 4.6, 0.45, [[(t, 21, True, INK)]])
    text(s, 6.6, y + 0.26, 5.7, 0.4, [[(d, 16, False, MUTE)]])

# ---------------------------------------------------------------- slide 3
s = slide()
header(s, "THE PROBLEM", "Reviews are everywhere. Trust is not.",
       title_size=38)
text(s, 0.7, 1.78, 12.0, 0.5,
     [[("Accuracy alone does not make a review system trustworthy.",
        20, False, MUTE)]])
cards = [("288,065", "Google Play reviews in the corpus — nobody can read them all"),
         ("Star ratings", "hide the reason: crash, ads, update, or login?"),
         ("No evidence", "a confident answer can still be wrong — or leak personal data")]
for i, (t, d) in enumerate(cards):
    x = 0.7 + i * 4.13
    card(s, x, 2.7, 3.83, 3.3)
    shape(s, MSO_SHAPE.OVAL, x + 0.35, 3.05, 0.62, 0.62, grad=(COBALT, CYAN))
    text(s, x + 0.35, 3.18, 0.62, 0.4,
         [[(str(i + 1), 20, True, WHITE)]], align=PP_ALIGN.CENTER)
    text(s, x + 0.35, 3.95, 3.2, 0.75, [[(t, 30, True, INK)]])
    text(s, x + 0.35, 4.75, 3.2, 1.1, [[(d, 16.5, False, MUTE)]],
         line_spacing=1.15)

# ---------------------------------------------------------------- slide 4
s = slide(dark=True)
header(s, "OUR SOLUTION", "One system, three promises", dark=True)
cards = [("CLASSIFY", "positive or negative,\nwith evidence words"),
         ("ASK", "answers cited from real\nreviews — or it abstains"),
         ("PROTECT", "personal data masked\nbefore anyone sees it")]
for i, (t, d) in enumerate(cards):
    x = 0.7 + i * 4.13
    card(s, x, 2.45, 3.83, 3.15, dark=True)
    shape(s, MSO_SHAPE.OVAL, x + 0.35, 2.8, 0.66, 0.66, grad=(COBALT, CYAN))
    text(s, x + 0.35, 3.75, 3.2, 0.55, [[(t, 27, True, WHITE)]])
    shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, x + 0.37, 4.38, 0.85, 0.08,
          grad=(COBALT, CYAN), adj=0.5)
    text(s, x + 0.35, 4.62, 3.25, 0.9,
         [[(ln, 17, False, MUTE_D)] for ln in d.split("\n")],
         line_spacing=1.15)
text(s, 0.7, 6.05, 12.0, 0.5,
     [[("Every claim in this deck is measured, not promised.",
        20, True, ICE)]], align=PP_ALIGN.CENTER)

# ---------------------------------------------------------------- slide 5
s = slide()
header(s, "DATA", "288,065 raw reviews to 4,000 we can defend", title_size=38)
funnel = [("288,065", "AppReviews corpus · 395 apps", 11.93, COBALT),
          ("87,830", "after dedupe + English + length filters", 9.4, AZURE),
          ("4,000", "balanced · 2,000 negative / 2,000 positive", 6.9, CYAN),
          ("3,200 / 400 / 400", "train / validation / test · seed 42", 4.6,
           RGBColor(0x0E, 0x7C, 0xC3))]
for i, (n, d, w, c) in enumerate(funnel):
    y = 2.2 + i * 0.98
    shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, 0.7, y, w, 0.8,
          grad=(COBALT, c), angle=0, adj=0.16)
    text(s, 1.05, y + 0.17, 3.6, 0.5, [[(n, 25, True, WHITE)]])
    text(s, 0.7 + w + 0.3 if w < 9 else 4.9, y + 0.24, 5.6, 0.45,
         [[(d, 15.5, False, WHITE if w >= 9 else MUTE)]])
text(s, 0.7, 6.35, 12.0, 0.4,
     [[("1-2 star negative · 4-5 star positive · 3-star dropped · "
        "licence not stated, recorded honestly", 15, False, MUTE)]])

# ---------------------------------------------------------------- slides 6-7
def flow_slide(highlight, with_bars):
    s = slide()
    header(s, "HOW IT WORKS", "From review to trusted answer")
    steps = [("01", "Review", "raw text"), ("02", "Clean", "tokenise · stem"),
             ("03", "Classify", "4 models compared"),
             ("04", "Retrieve", "evidence reviews"),
             ("05", "Answer", "cited or abstain")]
    for i, (n, t, d) in enumerate(steps):
        x = 0.7 + i * 2.48
        hot = (i == highlight)
        card(s, x, 2.35, 2.28, 1.95, grad=(COBALT, AZURE) if hot else None)
        text(s, x + 0.22, 2.55, 1.9, 0.35,
             [[(n, 14, True, ICE if hot else AZURE)]])
        text(s, x + 0.22, 2.92, 1.95, 0.5,
             [[(t, 23, True, WHITE if hot else INK)]])
        text(s, x + 0.22, 3.5, 1.95, 0.65,
             [[(d, 14, False, ICE if hot else MUTE)]], line_spacing=1.1)
        if i < 4:
            text(s, x + 2.24, 3.05, 0.3, 0.4,
                 [[("›", 26, True, AZURE)]], align=PP_ALIGN.CENTER)
    if not with_bars:
        text(s, 0.7, 5.1, 12.0, 0.6,
             [[("Lexicon · TF-IDF + Naive Bayes · LSTM + Word2Vec · BERT-mini",
                 22, True, INK)],
              [("same split, same test", 17, False, MUTE)]],
             align=PP_ALIGN.CENTER, space_after=6)
    else:
        text(s, 0.7, 4.62, 12.0, 0.35,
             [[("TEST ACCURACY · n=400", 14, True, COBALT)]],
             align=PP_ALIGN.CENTER)
        models = [("Lexicon", 79.5), ("TF-IDF+NB", 84.5),
                  ("BERT-mini", 85.3), ("LSTM", 85.5)]
        base, top = 6.55, 5.15
        for i, (name, acc) in enumerate(models):
            x = 1.7 + i * 2.75
            h = (acc - 70) / 20.0 * (base - top)
            best = name == "LSTM"
            if best:
                shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, x - 0.28, top - 0.52,
                      2.06, base - top + 0.62, fill=RGBColor(0xE3, 0xF1, 0xFE),
                      line=AZURE, line_w=1.4, adj=0.08)
                badge = shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, x + 0.12,
                              top - 0.78, 1.26, 0.4, grad=(COBALT, CYAN),
                              adj=0.5)
                text(s, x + 0.12, top - 0.72, 1.26, 0.32,
                     [[("★ BEST", 13, True, WHITE)]], align=PP_ALIGN.CENTER)
            shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, x, base - h, 1.5, h,
                  grad=(COBALT, CYAN) if best else (AZURE, ICE),
                  angle=90, adj=0.1)
            text(s, x - 0.25, base - h - 0.42, 2.0, 0.38,
                 [[("%.1f%%" % acc, 19 if best else 16, True,
                    COBALT if best else MUTE)]], align=PP_ALIGN.CENTER)
            text(s, x - 0.25, base + 0.08, 2.0, 0.35,
                 [[(name, 15, best, INK if best else MUTE)]],
                 align=PP_ALIGN.CENTER)
    return s


flow_slide(highlight=2, with_bars=False)   # slide 6: Classify highlighted
flow_slide(highlight=4, with_bars=True)    # slide 7: Answer + accuracy bars

# ---------------------------------------------------------------- slide 8
s = slide(dark=True)
header(s, "RESULTS", "Measured on 400 unseen reviews", dark=True)
big = [("85.5%", "LSTM + Word2Vec\nbest classifier", True),
       ("0.60", "RAG hit@5\nTF-IDF retriever", False),
       ("5 / 5", "correct abstentions\nunanswerable questions", False)]
for i, (n, d, best) in enumerate(big):
    x = 0.7 + i * 4.13
    card(s, x, 2.5, 3.83, 3.0, dark=True)
    if best:
        shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, x + 1.13, 2.78, 1.56, 0.44,
              grad=(COBALT, CYAN), adj=0.5)
        text(s, x + 1.13, 2.86, 1.56, 0.32,
             [[("★ BEST", 14, True, WHITE)]], align=PP_ALIGN.CENTER)
    text(s, x + 0.2, 3.35, 3.43, 1.0,
         [[(n, 56, True, CYAN)]], align=PP_ALIGN.CENTER)
    text(s, x + 0.2, 4.5, 3.43, 0.8,
         [[(ln, 16.5, False, MUTE_D)] for ln in d.split("\n")],
         align=PP_ALIGN.CENTER, line_spacing=1.15)
text(s, 0.7, 5.95, 12.0, 0.5,
     [[("BERT-mini 85.3% · Naive Bayes 84.5% · Lexicon 79.5% — "
        "deep learning wins, barely.", 18, False, ICE)]],
     align=PP_ALIGN.CENTER)

# ---------------------------------------------------------------- slide 9
s = slide()
header(s, "TRUST CHECKS", "It protects people, not just scores")
card(s, 0.7, 2.4, 5.85, 3.9)
text(s, 1.1, 2.75, 5.1, 0.5, [[("Privacy filter", 26, True, INK)]])
text(s, 1.1, 3.4, 5.1, 0.8,
     [[("19 / 20", 44, True, COBALT),
       ("  planted identifiers caught", 16, False, MUTE)]])
text(s, 1.1, 4.5, 5.1, 1.4,
     [[("38 / 38 adversarial obfuscation tests pass.", 17, False, MUTE)],
      [("Emails, phones, CNIC, cards — even spelled out.", 17, False, MUTE)]],
     line_spacing=1.2, space_after=5)
card(s, 6.78, 2.4, 5.85, 3.9)
text(s, 7.18, 2.75, 5.1, 0.5, [[("Grounded answers", 26, True, INK)]])
text(s, 7.18, 3.4, 5.1, 0.8,
     [[("0.92", 44, True, COBALT),
       ("  answer faithfulness", 16, False, MUTE)]])
text(s, 7.18, 4.5, 5.1, 1.4,
     [[("Every answer cites review IDs.", 17, False, MUTE)],
      [("No evidence: it says so, instead of inventing.", 17, False, MUTE)]],
     line_spacing=1.2, space_after=5)

# ---------------------------------------------------------------- slide 10
s = slide()
header(s, "RESPONSIBLE AI", "Honest about the weak spots")
rows = [("Bias probe", "max delta 0.090 (nationality) — reported, not hidden"),
        ("Short reviews", "hardest slice — little text, little signal"),
        ("Licence", "dataset licence not stated — raw text stays out of the ZIP"),
        ("Ceiling", "star rating is a noisy label; 85.5% is not 100%")]
for i, (t, d) in enumerate(rows):
    y = 2.25 + i * 1.08
    card(s, 0.7, y, 11.93, 0.92)
    shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, 0.7, y, 0.14, 0.92,
          grad=(COBALT, CYAN), angle=90, adj=0.5)
    text(s, 1.2, y + 0.26, 3.4, 0.45, [[(t, 21, True, INK)]])
    text(s, 4.8, y + 0.3, 7.5, 0.45, [[(d, 17, False, MUTE)]])

# ---------------------------------------------------------------- slide 11
s = slide(dark=True)
header(s, "LIVE DEMO", "It is working. Right now.", dark=True)
card(s, 0.7, 2.35, 11.93, 1.55, dark=True)
shape(s, MSO_SHAPE.OVAL, 1.15, 2.85, 0.3, 0.3, fill=CYAN)
text(s, 1.7, 2.68, 10.6, 0.6,
     [[("arsalanahmedk.github.io/trustworthy-review-intelligence",
        27, True, WHITE)]])
text(s, 1.7, 3.32, 10.6, 0.4,
     [[("FastAPI backend on Render · trained model answers live",
        16, False, MUTE_D)]])
stats = [("84.5%", "Naive Bayes serves live — fast + explainable"),
         ("3 tools", "sentiment · ask · privacy mask"),
         ("Fallback", "browser demo if backend sleeps")]
for i, (n, d) in enumerate(stats):
    x = 0.7 + i * 4.13
    card(s, x, 4.35, 3.83, 1.95, dark=True)
    text(s, x + 0.35, 4.62, 3.2, 0.65, [[(n, 34, True, CYAN)]])
    text(s, x + 0.35, 5.38, 3.2, 0.75, [[(d, 15.5, False, MUTE_D)]],
         line_spacing=1.15)

# ---------------------------------------------------------------- slide 12
s = slide(dark=True)
text(s, 0.7, 0.7, 12.0, 0.4, [[("CONCLUSION", 15, True, CYAN)]])
text(s, 0.7, 1.25, 12.2, 1.9,
     [[("Trust is a ", 54, True, WHITE), ("measurement,", 54, True, CYAN)],
      [("not a claim.", 54, True, WHITE)]], line_spacing=1.05)
shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, 0.72, 3.15, 1.6, 0.09,
      grad=(COBALT, CYAN), adj=0.5)
takes = ["4,000 real app reviews, cleaned and balanced",
         "LSTM 85.5% best — every model honestly compared",
         "Cited answers, abstention, privacy, bias — all tested"]
for i, t in enumerate(takes):
    y = 3.55 + i * 0.82
    card(s, 0.7, y, 11.93, 0.68, dark=True)
    shape(s, MSO_SHAPE.OVAL, 0.98, y + 0.16, 0.36, 0.36, grad=(COBALT, CYAN))
    text(s, 0.98, y + 0.2, 0.36, 0.3, [[("✓", 14, True, WHITE)]],
         align=PP_ALIGN.CENTER)
    text(s, 1.6, y + 0.17, 10.8, 0.4, [[(t, 19, False, WHITE)]])
text(s, 0.7, 6.2, 12.0, 0.5,
     [[("Thank you — questions welcome.", 24, True, ICE)]])

# ---------------------------------------------------------------- slide 13
s = slide()
header(s, "CREDITS", "Sources & attribution")
card(s, 0.7, 2.3, 11.93, 4.1)
text(s, 1.15, 2.7, 11.0, 3.4,
     [[("Design inspired by SlidesCarnival templates (slidescarnival.com),",
        18, False, INK)],
      [("used under Creative Commons Attribution 4.0 (CC BY 4.0).",
        18, False, INK)],
      [("", 12, False, INK)],
      [("Dataset: AppReviews corpus — Ciurumelea et al. (2017), SEAL, "
        "University of Zurich,", 18, False, INK)],
      [("via Hugging Face sealuzh/app_reviews. Licence not stated on the "
        "dataset card;", 18, False, INK)],
      [("raw review text is not redistributed in the submission.",
        18, False, INK)],
      [("", 12, False, INK)],
      [("All results measured by the project pipeline (outputs/results.json).",
        18, False, INK)]],
     line_spacing=1.25, space_after=3)

# ------------------------------------------------- verbatim Fade transition
# Copied exactly from minimal-thesis-defense.pptx (SlidesCarnival):
#   <p:transition><p:fade/></p:transition>
# placed as last child of <p:sld>, same position as in that deck.
P_NS = "http://schemas.openxmlformats.org/presentationml/2006/main"
for sl in prs.slides:
    trans = etree.fromstring(
        '<p:transition xmlns:p="%s"><p:fade/></p:transition>' % P_NS)
    sl._element.append(trans)

import os
out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "..", "presentation")
prs.save(os.path.join(out_dir, "slides-safe.pptx"))
prs.save(os.path.join(out_dir, "slides.pptx"))

# 1-slide diagnostic: title slide only, same method
diag = Presentation()
diag.slide_width, diag.slide_height = Inches(W), Inches(H)
ds = diag.slides.add_slide(diag.slide_layouts[6])
shape(ds, MSO_SHAPE.RECTANGLE, 0, 0, W, H, grad=(NAVY, NAVY2), angle=35)
text(ds, 0.7, 0.75, 12.0, 0.4,
     [[("COMP-441 · NATURAL LANGUAGE PROCESSING · CCP", 15, True, CYAN)]])
text(ds, 0.7, 1.35, 12.2, 2.3,
     [[("Trustworthy", 66, True, WHITE)],
      [("Review ", 66, True, WHITE), ("Intelligence", 66, True, CYAN)]],
     line_spacing=1.0)
text(ds, 0.7, 3.55, 11.5, 0.6,
     [[("Diagnostic file — if this opens, the safe method works.",
        24, False, MUTE_D)]])
trans = etree.fromstring(
    '<p:transition xmlns:p="%s"><p:fade/></p:transition>' % P_NS)
ds._element.append(trans)
diag.save(os.path.join(out_dir, "slides-diagnostic-1slide.pptx"))
print("saved slides-safe.pptx, slides.pptx, slides-diagnostic-1slide.pptx;",
      len(prs.slides.__iter__.__self__._sldIdLst), "slides")
