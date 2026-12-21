#!/usr/bin/env python3
"""Build COMP-441 TRI presentation to approved style guide
(~/workspace/custom-skills/presentation-design/SKILL.md, trained 2026-12-21).
Cobalt->azure->cyan on deep navy / off-white. No purple. Morph + fade entrances via XML.
Numbers: outputs/results.json (verified 2026-12-21)."""
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn
from lxml import etree

NAVY = RGBColor(0x0F, 0x1A, 0x38)
COBALT = RGBColor(0x1D, 0x4E, 0xD8)
AZURE = RGBColor(0x0E, 0xA5, 0xE9)
CYAN = RGBColor(0x22, 0xD3, 0xEE)
OFF = RGBColor(0xF8, 0xFA, 0xFC)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
INK = RGBColor(0x14, 0x24, 0x4A)
MUTE = RGBColor(0x5B, 0x6B, 0x8C)
MUTE_D = RGBColor(0xA9, 0xBE, 0xE8)
DISPLAY = "Arial"
BODY = "Arial"
W, H = 13.333, 7.5

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(W), Inches(H)
BLANK = prs.slide_layouts[6]
anim_targets = []


def slide():
    s = prs.slides.add_slide(BLANK)
    anim_targets.append([])
    return s


def _set_alpha(fill, pct):
    sf = fill._xPr.find(qn('a:solidFill'))
    if sf is None:
        return
    clr = sf.find(qn('a:srgbClr'))
    if clr is None:
        return
    a = etree.SubElement(clr, qn('a:alpha'))
    a.set('val', str(int(pct * 1000)))


def _add_shadow(sp):
    el = etree.fromstring(
        '<a:effectLst xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
        '<a:outerShdw blurRad="90000" dist="38100" dir="5400000" rotWithShape="0">'
        '<a:srgbClr val="0F1A38"><a:alpha val="28000"/></a:srgbClr></a:outerShdw></a:effectLst>')
    sp._element.spPr.append(el)


def rect(s, x, y, w, h, color=None, line=None, line_w=1.0, shape=MSO_SHAPE.RECTANGLE,
         alpha=None, shadow=False, radius=None):
    sp = s.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if radius is not None and shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        try:
            sp.adjustments[0] = radius
        except Exception:
            pass
    if color is None:
        sp.fill.background()
    else:
        sp.fill.solid(); sp.fill.fore_color.rgb = color
        if alpha is not None:
            _set_alpha(sp.fill, alpha)
    if line is None:
        sp.line.fill.background()
    else:
        sp.line.color.rgb = line; sp.line.width = Pt(line_w)
    sp.shadow.inherit = False
    if shadow:
        _add_shadow(sp)
    return sp


def grad_bg(s, c1="0F1A38", c2="1D4ED8", c3="0EA5E9"):
    sp = rect(s, 0, 0, W, H, NAVY)
    spPr = sp._element.spPr
    for tag in ('a:noFill', 'a:solidFill'):
        e = spPr.find(qn(tag))
        if e is not None:
            spPr.remove(e)
    grad = etree.fromstring(
        f'<a:gradFill xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" rotWithShape="1">'
        f'<a:gsLst>'
        f'<a:gs pos="0"><a:srgbClr val="{c1}"/></a:gs>'
        f'<a:gs pos="62000"><a:srgbClr val="{c2}"/></a:gs>'
        f'<a:gs pos="100000"><a:srgbClr val="{c3}"/></a:gs>'
        f'</a:gsLst><a:lin ang="8100000" scaled="1"/></a:gradFill>')
    ln = spPr.find(qn('a:ln'))
    if ln is not None:
        ln.addprevious(grad)
    else:
        spPr.append(grad)
    return sp


def orbs(s):
    for (x, y, d, c, a) in [(-1.6, -2.2, 5.2, AZURE, 16), (10.6, 4.6, 4.6, CYAN, 14),
                            (11.4, -1.4, 3.0, COBALT, 22), (-0.9, 5.6, 2.6, CYAN, 12)]:
        rect(s, x, y, d, d, c, shape=MSO_SHAPE.OVAL, alpha=a)


def text(s, x, y, w, h, runs, size=20, bold=False, color=WHITE, align=PP_ALIGN.LEFT,
         font=BODY, leading=1.15, anchor=MSO_ANCHOR.TOP, anim=True):
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    if isinstance(runs, str):
        runs = [runs]
    for i, para in enumerate(runs):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = leading
        if isinstance(para, str):
            para = [(para, {})]
        for txt, ov in para:
            r = p.add_run(); r.text = txt
            f = r.font
            f.name = ov.get('font', font)
            f.size = Pt(ov.get('size', size))
            f.bold = ov.get('bold', bold)
            f.color.rgb = ov.get('color', color)
            if ov.get('spacing'):
                r._r.get_or_add_rPr().set('spc', str(ov['spacing']))
    if anim:
        anim_targets[-1].append(tb.shape_id)
    return tb


def kicker(s, txt, x=0.6, y=0.5, color=AZURE):
    return text(s, x, y, 9, 0.4, [[(txt.upper(), {'spacing': 300})]],
                size=13, bold=True, color=color)


def heading(s, txt, y=0.92, color=INK, size=38, x=0.6, w=12.1):
    return text(s, x, y, w, 1.1, txt, size=size, bold=True, color=color, font=DISPLAY, leading=1.05)


def footer(s, n, dark=False):
    text(s, 12.35, 7.02, 0.5, 0.3, str(n), size=11, color=MUTE_D if dark else MUTE,
         align=PP_ALIGN.RIGHT, anim=False)
    text(s, 0.6, 7.02, 6, 0.3, "Trustworthy Review Intelligence · COMP-441",
         size=11, color=MUTE_D if dark else MUTE, anim=False)


def card(s, x, y, w, h, dark=False):
    c = rect(s, x, y, w, h, WHITE, line=CYAN if dark else RGBColor(0xD9, 0xE6, 0xF5),
             line_w=1.0, shape=MSO_SHAPE.ROUNDED_RECTANGLE,
             alpha=12 if dark else None, shadow=not dark, radius=0.07)
    anim_targets[-1].append(c.shape_id)
    return c


def chip(s, x, y, w, label, big):
    c = rect(s, x, y, w, 1.05, WHITE, line=CYAN, line_w=1.0,
             shape=MSO_SHAPE.ROUNDED_RECTANGLE, alpha=14, radius=0.16)
    anim_targets[-1].append(c.shape_id)
    text(s, x + 0.25, y + 0.13, w - 0.5, 0.5, big, size=26, bold=True, color=WHITE, font=DISPLAY)
    text(s, x + 0.25, y + 0.62, w - 0.5, 0.35, label, size=12.5, color=MUTE_D)


# 1 Title
s = slide(); grad_bg(s); orbs(s)
kicker(s, "COMP-441 · Natural Language Processing · CCP", y=0.65, color=CYAN)
text(s, 0.6, 1.25, 9.6, 2.6, ["Trustworthy", "Review Intelligence"],
     size=60, bold=True, font=DISPLAY, leading=1.02)
text(s, 0.6, 3.95, 8.6, 0.6, "Sentiment + evidence-based answers on mobile app reviews",
     size=21, color=MUTE_D)
text(s, 0.6, 5.15, 9.5, 1.4, [
    [("Arsalan Ahmed Khan ", {'bold': True}), ("(B23F0001AI019)", {'color': MUTE_D})],
    [("Mian Umar ", {'bold': True}), ("(B23F0001AI041)   ", {'color': MUTE_D}),
     ("Asfandyar Anait ", {'bold': True}), ("(B23F0671AI182)", {'color': MUTE_D})],
    [("BS Artificial Intelligence, 7th Semester · PAF-IAST", {'color': MUTE_D, 'size': 15})],
], size=18, leading=1.35)
chip(s, 9.55, 1.35, 3.15, "best test accuracy · LSTM", "85.5%")
chip(s, 9.95, 2.7, 2.75, "balanced app reviews", "4,000")
chip(s, 9.55, 4.05, 3.15, "live demo · backend connected", "LIVE")
footer(s, 1, dark=True)

# 2 Agenda
s = slide(); rect(s, 0, 0, W, H, OFF)
kicker(s, "Roadmap"); heading(s, "What we will show")
items = [("01", "The problem", "why app reviews need trust"),
         ("02", "Our system", "classify, ask, protect"),
         ("03", "Data + models", "4,000 reviews, four classifiers"),
         ("04", "Results", "accuracy, RAG, privacy, bias"),
         ("05", "Live demo", "working site + backend")]
for i, (num, t, d) in enumerate(items):
    y = 2.15 + i * 0.92
    text(s, 0.7, y, 1.3, 0.7, num, size=34, bold=True, color=AZURE, font=DISPLAY)
    text(s, 2.1, y + 0.04, 5.2, 0.6, t, size=24, bold=True, color=INK)
    text(s, 7.0, y + 0.12, 5.4, 0.5, d, size=17, color=MUTE)
footer(s, 2)

# 3 Problem
s = slide(); rect(s, 0, 0, W, H, OFF)
kicker(s, "The problem"); heading(s, "Reviews are everywhere.\nTrust is not.", size=36)
pains = [("288,065", "Google Play reviews in the corpus — nobody can read them all"),
         ("Star ratings", "hide the reason: crash, ads, update, or login?"),
         ("No evidence", "a confident answer can still be wrong — or leak personal data")]
for i, (big, d) in enumerate(pains):
    y = 1.95 + i * 1.62
    card(s, 6.7, y, 6.0, 1.42)
    rect(s, 6.7, y, 0.14, 1.42, AZURE)
    text(s, 7.15, y + 0.16, 5.4, 0.55, big, size=25, bold=True, color=COBALT, font=DISPLAY)
    text(s, 7.15, y + 0.72, 5.35, 0.6, d, size=15.5, color=MUTE, leading=1.15)
text(s, 0.6, 4.35, 5.6, 1.2, "Accuracy alone does not make a review system trustworthy.",
     size=20, bold=True, color=INK, leading=1.25)
footer(s, 3)

# 4 Solution
s = slide(); grad_bg(s); orbs(s)
kicker(s, "Our solution", color=CYAN)
text(s, 0.6, 1.05, 12.1, 1.6, "One system, three promises", size=44, bold=True, font=DISPLAY)
promises = [("CLASSIFY", ["positive or negative,", "with evidence words"]),
            ("ASK", ["answers cited from real", "reviews — or it abstains"]),
            ("PROTECT", ["personal data masked", "before anyone sees it"])]
for i, (t, d) in enumerate(promises):
    x = 0.6 + i * 4.18
    card(s, x, 2.75, 3.85, 2.9, dark=True)
    text(s, x + 0.35, 3.1, 3.2, 0.6, t, size=27, bold=True, color=CYAN, font=DISPLAY)
    text(s, x + 0.35, 3.95, 3.2, 1.0, d, size=19, color=WHITE, leading=1.3)
text(s, 0.6, 6.05, 12.1, 0.5, "Every claim in this deck is measured, not promised.",
     size=18, color=MUTE_D)
footer(s, 4, dark=True)

# 5 Data
s = slide(); rect(s, 0, 0, W, H, OFF)
kicker(s, "Data"); heading(s, "288,065 raw reviews to 4,000 we can defend", size=34)
steps = [("288,065", "AppReviews corpus · 395 apps", 7.4),
         ("87,830", "after dedupe + English + length filters", 6.1),
         ("4,000", "balanced · 2,000 negative / 2,000 positive", 4.8),
         ("3,200 / 400 / 400", "train / validation / test · seed 42", 3.6)]
for i, (big, d, w) in enumerate(steps):
    y = 2.25 + i * 1.12
    bar = rect(s, 0.6, y, w, 0.88, [COBALT, RGBColor(0x25, 0x63, 0xEB), AZURE, CYAN][i],
               shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.14, shadow=True)
    anim_targets[-1].append(bar.shape_id)
    text(s, 0.95, y + 0.17, 4.4, 0.55, big, size=25, bold=True, color=WHITE, font=DISPLAY)
    text(s, 0.6 + w + 0.3, y + 0.26, 12.7 - w, 0.5, d, size=16, color=MUTE)
text(s, 0.6, 6.55, 12.1, 0.4,
     "1-2 star negative · 4-5 star positive · 3-star dropped · licence not stated, recorded honestly",
     size=14.5, color=MUTE)
footer(s, 5)


# 6-7 How it works (Morph pair)
def flow_slide(n, highlight):
    s = slide(); rect(s, 0, 0, W, H, OFF)
    kicker(s, "How it works"); heading(s, "From review to trusted answer", size=36)
    nodes = [("Review", "raw text"), ("Clean", "tokenise · stem"), ("Classify", "4 models compared"),
             ("Retrieve", "evidence reviews"), ("Answer", "cited or abstain")]
    for i, (t, d) in enumerate(nodes):
        x = 0.6 + i * 2.52
        big = (i == highlight)
        y, h = (2.45, 2.5) if big else (2.85, 1.7)
        c = rect(s, x, y, 2.25, h, COBALT if big else WHITE,
                 line=None if big else RGBColor(0xD9, 0xE6, 0xF5),
                 shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.09, shadow=True)
        c.name = f"flow-node-{i}"
        anim_targets[-1].append(c.shape_id)
        tt = text(s, x + 0.2, y + 0.35, 1.9, 0.6, t, size=23 if big else 20, bold=True,
                  color=WHITE if big else INK, font=DISPLAY, align=PP_ALIGN.CENTER)
        tt.name = f"flow-title-{i}"
        td = text(s, x + 0.15, y + (1.15 if big else 0.95), 1.95, 0.6, d, size=14.5,
                  color=MUTE_D if big else MUTE, align=PP_ALIGN.CENTER)
        td.name = f"flow-desc-{i}"
        if i < 4:
            text(s, x + 2.22, 3.45, 0.35, 0.5, "›", size=30, bold=True, color=AZURE,
                 align=PP_ALIGN.CENTER, anim=False)
    footer(s, n)
    return s


s = flow_slide(6, 2)
text(s, 0.6, 5.6, 12.1, 0.6,
     "Lexicon · TF-IDF + Naive Bayes · LSTM + Word2Vec · BERT-mini — same split, same test.",
     size=18, color=MUTE, align=PP_ALIGN.CENTER)

s = flow_slide(7, 4)
panel = rect(s, 0.6, 5.35, 12.13, 1.45, WHITE, line=RGBColor(0xD9, 0xE6, 0xF5),
             shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.1, shadow=True)
anim_targets[-1].append(panel.shape_id)
models = [("Lexicon", 79.5), ("TF-IDF+NB", 84.5), ("BERT-mini", 85.3), ("LSTM", 85.5)]
for i, (name, v) in enumerate(models):
    x = 0.95 + i * 3.0
    text(s, x, 5.52, 2.7, 0.4, name, size=15, bold=True, color=INK)
    bg = rect(s, x, 5.98, 2.55, 0.28, RGBColor(0xE2, 0xEC, 0xFA),
              shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5)
    fg = rect(s, x, 5.98, 2.55 * v / 100, 0.28, COBALT if v == 85.5 else AZURE,
              shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5)
    anim_targets[-1] += [bg.shape_id, fg.shape_id]
    text(s, x, 6.32, 2.7, 0.4, f"{v}%", size=16, bold=True,
         color=COBALT if v == 85.5 else MUTE)
text(s, 9.2, 0.5, 3.55, 0.4, "TEST ACCURACY · n=400", size=12, bold=True, color=AZURE,
     align=PP_ALIGN.RIGHT)

# 8 Results
s = slide(); grad_bg(s, "0F1A38", "16337A", "0B6FA4"); orbs(s)
kicker(s, "Results", color=CYAN)
text(s, 0.6, 0.92, 12.1, 1.0, "Measured on 400 unseen reviews",
     size=38, bold=True, font=DISPLAY)
stats = [("85.5%", ["LSTM + Word2Vec", "best classifier"]),
         ("0.60", ["RAG hit@5", "TF-IDF retriever"]),
         ("5 / 5", ["correct abstentions", "unanswerable questions"])]
for i, (big, d) in enumerate(stats):
    x = 0.6 + i * 4.18
    card(s, x, 2.5, 3.85, 3.1, dark=True)
    text(s, x + 0.35, 2.95, 3.2, 1.2, big, size=58, bold=True, color=WHITE, font=DISPLAY)
    text(s, x + 0.35, 4.35, 3.2, 1.0, d, size=17, color=MUTE_D, leading=1.3)
text(s, 0.6, 6.1, 12.1, 0.5,
     "BERT-mini 85.3% · Naive Bayes 84.5% · Lexicon 79.5% — deep learning wins, barely.",
     size=17, color=MUTE_D)
footer(s, 8, dark=True)

# 9 Privacy + grounded answers
s = slide(); rect(s, 0, 0, W, H, OFF)
kicker(s, "Trust checks"); heading(s, "It protects people, not just scores", size=36)
card(s, 0.6, 2.2, 5.95, 3.9)
text(s, 1.0, 2.55, 5.2, 0.6, "Privacy filter", size=25, bold=True, color=COBALT, font=DISPLAY)
text(s, 1.0, 3.35, 5.3, 1.0, [[("19 / 20", {'size': 44, 'bold': True, 'color': INK, 'font': DISPLAY}),
                               ("  planted identifiers caught", {'size': 16, 'color': MUTE})]])
text(s, 1.0, 4.55, 5.2, 1.2, ["38 / 38 adversarial obfuscation tests pass.",
                               "Emails, phones, CNIC, cards — even spelled out."],
     size=16.5, color=MUTE, leading=1.3)
card(s, 6.8, 2.2, 5.95, 3.9)
text(s, 7.2, 2.55, 5.2, 0.6, "Grounded answers", size=25, bold=True, color=COBALT, font=DISPLAY)
text(s, 7.2, 3.35, 5.3, 1.0, [[("0.92", {'size': 44, 'bold': True, 'color': INK, 'font': DISPLAY}),
                               ("  answer faithfulness", {'size': 16, 'color': MUTE})]])
text(s, 7.2, 4.55, 5.2, 1.2, ["Every answer cites review IDs.",
                               "No evidence: it says so, instead of inventing."],
     size=16.5, color=MUTE, leading=1.3)
footer(s, 9)

# 10 Responsible AI
s = slide(); rect(s, 0, 0, W, H, OFF)
kicker(s, "Responsible AI"); heading(s, "Honest about the weak spots", size=36)
rows = [("Bias probe", "max delta 0.090 (nationality) — reported, not hidden"),
        ("Short reviews", "hardest slice — little text, little signal"),
        ("Licence", "dataset licence not stated — raw text stays out of the ZIP"),
        ("Ceiling", "star rating is a noisy label; 85.5% is not 100%")]
for i, (t, d) in enumerate(rows):
    y = 2.25 + i * 1.12
    card(s, 0.6, y, 12.13, 0.92)
    text(s, 1.0, y + 0.24, 3.1, 0.5, t, size=20, bold=True, color=COBALT)
    text(s, 4.3, y + 0.27, 8.1, 0.5, d, size=17.5, color=INK)
footer(s, 10)

# 11 Live demo
s = slide(); grad_bg(s); orbs(s)
kicker(s, "Live demo", color=CYAN)
text(s, 0.6, 1.0, 12.1, 1.0, "It is working. Right now.", size=44, bold=True, font=DISPLAY)
card(s, 0.6, 2.35, 12.13, 1.55, dark=True)
text(s, 1.05, 2.7, 11.3, 0.6, "arsalanahmedk.github.io/trustworthy-review-intelligence",
     size=27, bold=True, color=WHITE, font=DISPLAY)
text(s, 1.05, 3.35, 11.3, 0.4, "FastAPI backend on Render · trained model answers live",
     size=16, color=MUTE_D)
demo = [("84.5%", "Naive Bayes serves live — fast + explainable"),
        ("3 tools", "sentiment · ask · privacy mask"),
        ("Fallback", "browser demo if backend sleeps")]
for i, (big, d) in enumerate(demo):
    x = 0.6 + i * 4.18
    text(s, x, 4.5, 3.85, 0.7, big, size=32, bold=True, color=CYAN, font=DISPLAY)
    text(s, x, 5.3, 3.7, 0.8, d, size=16, color=MUTE_D, leading=1.25)
footer(s, 11, dark=True)

# 12 Conclusion
s = slide(); grad_bg(s, "0F1A38", "1D4ED8", "22D3EE"); orbs(s)
kicker(s, "Conclusion", color=CYAN)
text(s, 0.6, 0.95, 12.1, 1.3, ["Trust is a measurement,", "not a claim."], size=42,
     bold=True, font=DISPLAY, leading=1.08)
takes = ["4,000 real app reviews, cleaned and balanced",
         "LSTM 85.5% best — every model honestly compared",
         "Cited answers, abstention, privacy, bias — all tested"]
for i, t in enumerate(takes):
    y = 3.35 + i * 0.85
    d = rect(s, 0.65, y + 0.12, 0.32, 0.32, CYAN, shape=MSO_SHAPE.OVAL)
    anim_targets[-1].append(d.shape_id)
    text(s, 1.25, y, 11.4, 0.6, t, size=21, color=WHITE)
text(s, 0.6, 6.15, 12.1, 0.6, "Thank you — questions welcome.", size=22, bold=True, color=WHITE)
footer(s, 12, dark=True)

# 13 Credits
s = slide(); rect(s, 0, 0, W, H, OFF)
kicker(s, "Credits"); heading(s, "Sources & attribution", size=34)
text(s, 0.6, 2.1, 12.1, 4.2, [
    "Design inspired by SlidesCarnival templates (slidescarnival.com),",
    "used under Creative Commons Attribution 4.0 (CC BY 4.0).",
    "",
    "Dataset: AppReviews corpus — Ciurumelea et al. (2017), SEAL, University of Zurich,",
    "via Hugging Face sealuzh/app_reviews. Licence not stated on the dataset card;",
    "raw review text is not redistributed in the submission.",
    "",
    "All results measured by the project pipeline (outputs/results.json).",
], size=17, color=MUTE, leading=1.35)
footer(s, 13)

# Transitions + entrances via XML
P = "http://schemas.openxmlformats.org/presentationml/2006/main"
MC = "http://schemas.openxmlformats.org/markup-compatibility/2006"
MORPH_SLIDES = {6}  # 0-based: slide 7 morphs from slide 6


def add_transition(slide_el, morph=False):
    if morph:
        xml = (
            f'<mc:AlternateContent xmlns:mc="{MC}" xmlns:p="{P}" '
            f'xmlns:p14="http://schemas.microsoft.com/office/powerpoint/2010/main" '
            f'xmlns:p159="http://schemas.microsoft.com/office/powerpoint/2015/09/main">'
            f'<mc:Choice Requires="p159"><p:transition spd="med" p14:dur="700">'
            f'<p159:morph type="byObject"/></p:transition></mc:Choice>'
            f'<mc:Fallback><p:transition spd="med"><p:fade thruBlk="1"/></p:transition>'
            f'</mc:Fallback></mc:AlternateContent>')
    else:
        xml = f'<p:transition xmlns:p="{P}" spd="med"><p:fade thruBlk="1"/></p:transition>'
    el = etree.fromstring(xml)
    timing = slide_el.find(qn('p:timing'))
    if timing is not None:
        timing.addprevious(el)
    else:
        slide_el.append(el)


def add_entrances(slide_el, shape_ids):
    if not shape_ids:
        return
    pars = ""
    for i, sid in enumerate(shape_ids):
        delay = 120 * i
        pars += (
            f'<p:par><p:cTn id="{10 + i * 3}" presetID="10" presetClass="entr" presetSubtype="0" '
            f'fill="hold" grpId="0" nodeType="withEffect">'
            f'<p:stCondLst><p:cond delay="{delay}"/></p:stCondLst>'
            f'<p:childTnLst><p:set><p:cBhvr>'
            f'<p:cTn id="{11 + i * 3}" dur="1" fill="hold">'
            f'<p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn>'
            f'<p:tgtEl><p:spTgt spid="{sid}"/></p:tgtEl>'
            f'<p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst>'
            f'</p:cBhvr><p:to><p:strVal val="visible"/></p:to></p:set>'
            f'<p:animEffect transition="in" filter="fade"><p:cBhvr>'
            f'<p:cTn id="{12 + i * 3}" dur="550"/>'
            f'<p:tgtEl><p:spTgt spid="{sid}"/></p:tgtEl>'
            f'</p:cBhvr></p:animEffect></p:childTnLst></p:cTn></p:par>')
    xml = (
        f'<p:timing xmlns:p="{P}"><p:tnLst><p:par>'
        f'<p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst>'
        f'<p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq">'
        f'<p:childTnLst><p:par><p:cTn id="3" fill="hold">'
        f'<p:stCondLst><p:cond delay="indefinite" evt="onClick"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:stCondLst>'
        f'<p:childTnLst><p:par><p:cTn id="4" fill="hold">'
        f'<p:stCondLst><p:cond delay="0"/></p:stCondLst>'
        f'<p:childTnLst><p:par><p:cTn id="5" presetID="1" presetClass="entr" presetSubtype="0" '
        f'fill="hold" grpId="0" nodeType="clickEffect">'
        f'<p:stCondLst><p:cond delay="0"/></p:stCondLst>'
        f'<p:childTnLst>{pars}</p:childTnLst>'
        f'</p:cTn></p:par></p:childTnLst></p:cTn></p:par></p:childTnLst>'
        f'</p:cTn></p:par></p:childTnLst></p:cTn>'
        f'<p:prevCondLst><p:cond delay="indefinite" evt="onPrevClick"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>'
        f'<p:nextCondLst><p:cond delay="indefinite" evt="onNextClick"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst>'
        f'</p:seq></p:childTnLst></p:cTn></p:par></p:tnLst></p:timing>')
    slide_el.append(etree.fromstring(xml))


for i, s in enumerate(prs.slides):
    add_entrances(s._element, anim_targets[i][:14])
    add_transition(s._element, morph=(i in MORPH_SLIDES))

import os, shutil
out = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                    "..", "presentation", "slides.pptx"))
backup = out.replace("slides.pptx", "slides-old-backup.pptx")
if os.path.exists(out) and not os.path.exists(backup):
    shutil.copy(out, backup)
prs.save(out)
print("saved", out, os.path.getsize(out), "bytes,", len(prs.slides._sldIdLst), "slides")
