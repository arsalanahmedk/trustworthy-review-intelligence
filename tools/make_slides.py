#!/usr/bin/env python3
"""Build COMP-441 TRI presentation to approved style guide
(~/workspace/custom-skills/presentation-design/SKILL.md, trained 2026-12-21).
Polish pass 2026-12-21 evening: layered aurora backgrounds, glass cards with
gradient borders, gradient numerals, drawn glyph icons, orbit rings, dot
grids, progress footer. Cobalt->azure->cyan, no purple. Morph + fade
entrances via XML. Numbers: outputs/results.json (verified 2026-12-21)."""
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn
from lxml import etree

NAVY = RGBColor(0x0B, 0x14, 0x30)
NAVY2 = RGBColor(0x0F, 0x1A, 0x38)
COBALT = RGBColor(0x1D, 0x4E, 0xD8)
AZURE = RGBColor(0x0E, 0xA5, 0xE9)
CYAN = RGBColor(0x22, 0xD3, 0xEE)
ICE = RGBColor(0xA5, 0xF3, 0xFC)
OFF = RGBColor(0xF6, 0xF9, 0xFD)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
INK = RGBColor(0x12, 0x20, 0x42)
MUTE = RGBColor(0x52, 0x63, 0x85)
MUTE_D = RGBColor(0xB4, 0xC6, 0xEC)
LINE_L = RGBColor(0xD7, 0xE5, 0xF7)
DISPLAY = "Arial"
BODY = "Arial"
W, H = 13.333, 7.5
TOTAL = 13

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(W), Inches(H)
BLANK = prs.slide_layouts[6]
anim_targets = []


def slide():
    s = prs.slides.add_slide(BLANK)
    anim_targets.append([])
    return s


def _alpha_el(clr, pct):
    a = etree.SubElement(clr, qn('a:alpha'))
    a.set('val', str(int(pct * 1000)))


def _set_alpha(fill, pct):
    sf = fill._xPr.find(qn('a:solidFill'))
    if sf is None:
        return
    clr = sf.find(qn('a:srgbClr'))
    if clr is not None:
        _alpha_el(clr, pct)


def _add_effect(sp, inner):
    """Append an effect into the shape's SINGLE a:effectLst.
    CT_ShapeProperties allows exactly one effectLst; python-pptx shapes
    already carry an empty one, and appending a second makes PowerPoint
    reject the file ('can't read') while LibreOffice tolerates it."""
    spPr = sp._element.spPr
    effs = spPr.findall(qn('a:effectLst'))
    if effs:
        eff = effs[0]
        for extra in effs[1:]:
            for child in list(extra):
                eff.append(child)
            spPr.remove(extra)
    else:
        eff = etree.fromstring(
            '<a:effectLst xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"/>')
        spPr.append(eff)
    eff.append(etree.fromstring(
        '<a:wrap xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
        + inner + '</a:wrap>')[0])


def _shadow(sp, blur=110000, dist=42000, alpha=30000):
    _add_effect(sp,
        f'<a:outerShdw blurRad="{blur}" dist="{dist}" dir="5400000" rotWithShape="0">'
        f'<a:srgbClr val="0B1430"><a:alpha val="{alpha}"/></a:srgbClr></a:outerShdw>')


def _glow(sp, color="22D3EE", rad=90000, alpha=55000):
    _add_effect(sp,
        f'<a:glow rad="{rad}"><a:srgbClr val="{color}"><a:alpha val="{alpha}"/>'
        '</a:srgbClr></a:glow>')


def grad_xml(stops, ang=8100000):
    """stops: list of (pos0-100000, hex, alphaPct|None)"""
    gs = ""
    for pos, hexv, a in stops:
        alpha = f'<a:alpha val="{int(a * 1000)}"/>' if a is not None else ""
        gs += f'<a:gs pos="{pos}"><a:srgbClr val="{hexv}">{alpha}</a:srgbClr></a:gs>'
    return (f'<a:gradFill xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
            f'rotWithShape="1"><a:gsLst>{gs}</a:gsLst>'
            f'<a:lin ang="{ang}" scaled="1"/></a:gradFill>')


def set_grad_fill(sp, stops, ang=8100000):
    spPr = sp._element.spPr
    for tag in ('a:noFill', 'a:solidFill', 'a:gradFill'):
        e = spPr.find(qn(tag))
        if e is not None:
            spPr.remove(e)
    grad = etree.fromstring(grad_xml(stops, ang))
    ln = spPr.find(qn('a:ln'))
    if ln is not None:
        ln.addprevious(grad)
    else:
        # insert after prstGeom/custGeom
        geom = spPr.find(qn('a:prstGeom'))
        if geom is not None:
            geom.addnext(grad)
        else:
            spPr.append(grad)


def set_grad_line(sp, stops, w_pt=1.25, ang=2700000):
    spPr = sp._element.spPr
    old = spPr.find(qn('a:ln'))
    if old is not None:
        spPr.remove(old)
    gs = ""
    for pos, hexv, a in stops:
        alpha = f'<a:alpha val="{int(a * 1000)}"/>' if a is not None else ""
        gs += f'<a:gs pos="{pos}"><a:srgbClr val="{hexv}">{alpha}</a:srgbClr></a:gs>'
    ln = etree.fromstring(
        f'<a:ln xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
        f'w="{int(w_pt * 12700)}"><a:gradFill rotWithShape="1"><a:gsLst>{gs}</a:gsLst>'
        f'<a:lin ang="{ang}" scaled="1"/></a:gradFill></a:ln>')
    # a:ln goes after fill elements, before effectLst
    eff = spPr.find(qn('a:effectLst'))
    if eff is not None:
        eff.addprevious(ln)
    else:
        spPr.append(ln)


def rect(s, x, y, w, h, color=None, line=None, line_w=1.0, shape=MSO_SHAPE.RECTANGLE,
         alpha=None, shadow=False, radius=None, name=None, rot=None):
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
        _shadow(sp)
    if name:
        sp.name = name
    if rot is not None:
        sp.rotation = rot
    return sp


def grad_rect(s, x, y, w, h, stops, ang=8100000, shape=MSO_SHAPE.RECTANGLE,
              radius=None, shadow=False, name=None):
    sp = rect(s, x, y, w, h, NAVY, shape=shape, radius=radius, shadow=shadow, name=name)
    set_grad_fill(sp, stops, ang)
    return sp


# ---------- backgrounds ----------
def dark_bg(s, variant=0):
    grad_rect(s, 0, 0, W, H,
              [(0, "0B1430", None), (48000, "12255C", None),
               (82000, "1D4ED8", None), (100000, "0B6FA4", None)],
              ang=3000000 + variant * 900000)
    # aurora glow orbs: layered translucent circles
    orbs = [(-2.4, -3.0, 7.0, AZURE), (10.2, 4.2, 6.2, CYAN),
            (11.6, -2.0, 4.4, COBALT), (-1.4, 5.4, 3.6, CYAN)]
    if variant % 2:
        orbs = [(9.8, -3.2, 7.2, AZURE), (-2.6, 4.0, 6.0, CYAN),
                (-1.8, -1.8, 4.2, COBALT), (11.8, 5.2, 3.4, CYAN)]
    for (x, y, d, c) in orbs:
        for scale, a in [(1.0, 7), (0.72, 10), (0.45, 14)]:
            dd = d * scale
            rect(s, x + (d - dd) / 2, y + (d - dd) / 2, dd, dd, c,
                 shape=MSO_SHAPE.OVAL, alpha=a)
    # orbit rings + dots, top-right
    cx, cy = (11.9, 0.9) if variant % 2 == 0 else (1.1, 6.9)
    for r, a in [(1.15, 34), (1.7, 22), (2.3, 13)]:
        ring = rect(s, cx - r, cy - r, 2 * r, 2 * r, None,
                    line=CYAN, line_w=1.0, shape=MSO_SHAPE.OVAL)
        _set_alpha(ring.line.fill, a) if False else None
        ln = ring._element.spPr.find(qn('a:ln'))
        clr = ln.find(qn('a:solidFill')).find(qn('a:srgbClr'))
        _alpha_el(clr, a)
    for (dx, dy, d) in [(1.15, 0, 0.13), (-0.85, 1.47, 0.10), (0.4, -2.26, 0.09)]:
        dot = rect(s, cx + dx - d / 2, cy + dy - d / 2, d, d, CYAN,
                   shape=MSO_SHAPE.OVAL, alpha=85)
        _glow(dot, rad=60000, alpha=60000)
    dot_grid(s, 0.55, 6.55, cols=9, rows=3, color=CYAN, alpha=26)


def light_bg(s):
    rect(s, 0, 0, W, H, OFF)
    # soft azure wash top-right + cyan wash bottom-left
    for (x, y, d, c) in [(10.4, -3.4, 6.4, AZURE), (-2.8, 4.6, 5.6, CYAN)]:
        for scale, a in [(1.0, 6), (0.68, 9), (0.42, 12)]:
            dd = d * scale
            rect(s, x + (d - dd) / 2, y + (d - dd) / 2, dd, dd, c,
                 shape=MSO_SHAPE.OVAL, alpha=a)
    # gradient top rule
    grad_rect(s, 0, 0, W, 0.07,
              [(0, "1D4ED8", None), (55000, "0EA5E9", None), (100000, "22D3EE", None)],
              ang=0)
    dot_grid(s, 11.55, 0.42, cols=7, rows=4, color=AZURE, alpha=30)


def dot_grid(s, x, y, cols, rows, color, alpha, gap=0.21, d=0.045):
    for r in range(rows):
        for c in range(cols):
            rect(s, x + c * gap, y + r * gap, d, d, color,
                 shape=MSO_SHAPE.OVAL, alpha=alpha)


# ---------- text ----------
def text(s, x, y, w, h, runs, size=20, bold=False, color=WHITE, align=PP_ALIGN.LEFT,
         font=BODY, leading=1.15, anchor=MSO_ANCHOR.TOP, anim=True, name=None):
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
            if ov.get('grad'):
                rPr = r._r.get_or_add_rPr()
                for tag in ('a:solidFill', 'a:gradFill'):
                    e = rPr.find(qn(tag))
                    if e is not None:
                        rPr.remove(e)
                # OOXML CT_TextCharacterProperties order: fill BEFORE latin/ea/cs.
                # Appending gradFill after a:latin makes PowerPoint reject the
                # whole file ("can't read") though LibreOffice tolerates it.
                grad = etree.fromstring(grad_xml(ov['grad'], ang=0))
                latin = rPr.find(qn('a:latin'))
                if latin is not None:
                    latin.addprevious(grad)
                else:
                    rPr.append(grad)
    if anim:
        anim_targets[-1].append(tb.shape_id)
    if name:
        tb.name = name
    return tb


GRAD_TXT = [(0, "7DD3FC", None), (55000, "22D3EE", None), (100000, "A5F3FC", None)]
GRAD_TXT_D = [(0, "1D4ED8", None), (60000, "0EA5E9", None), (100000, "0891B2", None)]


def kicker(s, txt, x=0.62, y=0.52, dark=False):
    grad_rect(s, x, y + 0.05, 0.42, 0.09,
              [(0, "1D4ED8", None), (100000, "22D3EE", None)], ang=0,
              shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5)
    return text(s, x + 0.58, y - 0.06, 9.5, 0.4,
                [[(txt.upper(), {'spacing': 320})]],
                size=12.5, bold=True, color=CYAN if dark else AZURE)


def heading(s, runs, y=0.94, size=39, x=0.6, w=12.15, dark=False):
    if isinstance(runs, str):
        runs = [[(runs, {})]]
    return text(s, x, y, w, 1.25, runs, size=size, bold=True,
                color=WHITE if dark else INK, font=DISPLAY, leading=1.04)


def footer(s, n, dark=False):
    c = MUTE_D if dark else MUTE
    text(s, 0.6, 7.08, 6, 0.3, "Trustworthy Review Intelligence · COMP-441",
         size=10.5, color=c, anim=False)
    # progress track + fill
    rect(s, 9.3, 7.16, 2.9, 0.055, CYAN if dark else LINE_L,
         shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5, alpha=28 if dark else None)
    grad_rect(s, 9.3, 7.16, 2.9 * n / TOTAL, 0.055,
              [(0, "1D4ED8", None), (100000, "22D3EE", None)], ang=0,
              shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5)
    text(s, 12.32, 7.02, 0.45, 0.3, f"{n:02d}", size=11.5, bold=True,
         color=CYAN if dark else AZURE, align=PP_ALIGN.RIGHT, anim=False)


# ---------- cards / chips ----------
def glass_card(s, x, y, w, h, dark=False, radius=0.075, name=None):
    if dark:
        c = rect(s, x, y, w, h, WHITE, shape=MSO_SHAPE.ROUNDED_RECTANGLE,
                 alpha=18, radius=radius, name=name)
        # visible glass: brighter diagonal sheen over the navy
        set_grad_fill(c, [(0, "FFFFFF", 26), (45000, "BAE6FD", 16),
                          (100000, "0EA5E9", 20)], ang=2700000)
        set_grad_line(c, [(0, "A5F3FC", 100), (55000, "22D3EE", 80),
                          (100000, "38BDF8", 55)], w_pt=2.0)
        _shadow(c, blur=160000, dist=56000, alpha=42000)
        # inner top highlight
        rect(s, x + 0.18, y + 0.07, w - 0.36, 0.05, WHITE,
             shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5, alpha=55)
    else:
        c = rect(s, x, y, w, h, WHITE, shape=MSO_SHAPE.ROUNDED_RECTANGLE,
                 radius=radius, name=name)
        # visible glass on light bg: icy gradient fill, not flat white
        set_grad_fill(c, [(0, "FFFFFF", 96), (55000, "E0F2FE", 92),
                          (100000, "BAE6FD", 88)], ang=2700000)
        set_grad_line(c, [(0, "0EA5E9", 95), (55000, "38BDF8", 80),
                          (100000, "1D4ED8", 65)], w_pt=1.9)
        _shadow(c, blur=130000, dist=46000, alpha=30000)
        rect(s, x + 0.18, y + 0.07, w - 0.36, 0.045, AZURE,
             shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5, alpha=42)
    anim_targets[-1].append(c.shape_id)
    return c


def chip(s, x, y, w, label, big, name=None):
    c = rect(s, x, y, w, 1.08, WHITE, shape=MSO_SHAPE.ROUNDED_RECTANGLE,
             alpha=22, radius=0.17, name=name)
    set_grad_fill(c, [(0, "FFFFFF", 28), (100000, "0EA5E9", 20)], ang=2700000)
    set_grad_line(c, [(0, "A5F3FC", 100), (100000, "22D3EE", 70)], w_pt=1.8)
    _glow(c, rad=70000, alpha=38000)
    anim_targets[-1].append(c.shape_id)
    # live dot
    dot = rect(s, x + w - 0.42, y + 0.2, 0.14, 0.14, CYAN, shape=MSO_SHAPE.OVAL)
    _glow(dot, rad=55000, alpha=70000)
    text(s, x + 0.27, y + 0.13, w - 0.55, 0.55,
         [[(big, {'grad': GRAD_TXT})]], size=27, bold=True, font=DISPLAY)
    text(s, x + 0.27, y + 0.66, w - 0.5, 0.35, label, size=12, color=MUTE_D)


# ---------- drawn glyph icons (shapes only) ----------
def icon_disc(s, cx, cy, d=0.78, dark=False):
    disc = grad_rect(s, cx - d / 2, cy - d / 2, d, d,
                     [(0, "1D4ED8", None), (100000, "0EA5E9", None)], ang=2700000,
                     shape=MSO_SHAPE.OVAL)
    _glow(disc, rad=65000, alpha=38000 if dark else 26000)
    ring = rect(s, cx - d / 2 - 0.09, cy - d / 2 - 0.09, d + 0.18, d + 0.18, None,
                line=CYAN, line_w=1.0, shape=MSO_SHAPE.OVAL)
    ln = ring._element.spPr.find(qn('a:ln'))
    _alpha_el(ln.find(qn('a:solidFill')).find(qn('a:srgbClr')), 45)
    anim_targets[-1].append(disc.shape_id)
    return disc


def glyph_bars(s, cx, cy):
    for i, hh in enumerate([0.2, 0.34, 0.48]):
        rect(s, cx - 0.24 + i * 0.19, cy + 0.24 - hh, 0.13, hh, WHITE,
             shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.35)


def glyph_chat(s, cx, cy):
    rect(s, cx - 0.27, cy - 0.24, 0.54, 0.4, WHITE,
         shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.32)
    rect(s, cx - 0.16, cy + 0.1, 0.2, 0.2, WHITE,
         shape=MSO_SHAPE.ISOSCELES_TRIANGLE, rot=180)
    for i in range(3):
        rect(s, cx - 0.16 + i * 0.16, cy - 0.09, 0.085, 0.085, COBALT,
             shape=MSO_SHAPE.OVAL)


def glyph_shield(s, cx, cy):
    from pptx.util import Emu
    fb = s.shapes.build_freeform(Emu(int((cx - 0.24) * 914400)),
                                 Emu(int((cy - 0.3) * 914400)), scale=1.0)
    pts = [(cx + 0.24, cy - 0.3), (cx + 0.24, cy + 0.02), (cx, cy + 0.34),
           (cx - 0.24, cy + 0.02)]
    fb.add_line_segments([(Emu(int(px * 914400)), Emu(int(py * 914400)))
                          for px, py in pts], close=True)
    sp = fb.convert_to_shape()
    sp.fill.solid(); sp.fill.fore_color.rgb = WHITE
    sp.line.fill.background(); sp.shadow.inherit = False
    # check mark
    rect(s, cx - 0.13, cy - 0.02, 0.2, 0.07, COBALT,
         shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5, rot=45)
    rect(s, cx - 0.04, cy - 0.13, 0.3, 0.07, COBALT,
         shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5, rot=-50)


def glyph_layers(s, cx, cy):
    for i, a in enumerate([100, 65, 38]):
        rect(s, cx - 0.26, cy - 0.2 + i * 0.17, 0.52, 0.3, WHITE,
             shape=MSO_SHAPE.DIAMOND, alpha=a)


def glyph_star(s, cx, cy):
    rect(s, cx - 0.27, cy - 0.26, 0.54, 0.52, WHITE, shape=MSO_SHAPE.STAR_5_POINT)


def glyph_alert(s, cx, cy):
    rect(s, cx - 0.28, cy - 0.26, 0.56, 0.52, WHITE,
         shape=MSO_SHAPE.ISOSCELES_TRIANGLE)
    rect(s, cx - 0.035, cy - 0.08, 0.07, 0.2, COBALT,
         shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5)
    rect(s, cx - 0.04, cy + 0.16, 0.08, 0.08, COBALT, shape=MSO_SHAPE.OVAL)


# 1 Title
s = slide(); dark_bg(s, 0)
kicker(s, "COMP-441 · Natural Language Processing · CCP", y=0.68, dark=True)
text(s, 0.6, 1.22, 9.7, 2.7,
     [[("Trustworthy", {})],
      [("Review ", {}), ("Intelligence", {'grad': GRAD_TXT})]],
     size=63, bold=True, font=DISPLAY, leading=1.0)
grad_rect(s, 0.63, 3.62, 1.7, 0.09,
          [(0, "1D4ED8", None), (100000, "22D3EE", None)], ang=0,
          shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5)
text(s, 0.6, 3.95, 8.7, 0.6,
     "Sentiment + evidence-based answers on mobile app reviews",
     size=21, color=MUTE_D)
text(s, 0.6, 5.2, 9.5, 1.4, [
    [("Arsalan Ahmed Khan ", {'bold': True}), ("(B23F0001AI019)", {'color': MUTE_D})],
    [("Mian Umar ", {'bold': True}), ("(B23F0001AI041)   ", {'color': MUTE_D}),
     ("Asfandyar Anait ", {'bold': True}), ("(B23F0671AI182)", {'color': MUTE_D})],
    [("BS Artificial Intelligence, 7th Semester · PAF-IAST",
      {'color': MUTE_D, 'size': 15})],
], size=18, leading=1.4)
chip(s, 9.5, 1.3, 3.2, "best test accuracy · LSTM", "85.5%", name="!!stat-acc")
chip(s, 9.95, 2.68, 2.75, "balanced app reviews", "4,000", name="!!stat-data")
chip(s, 9.5, 4.06, 3.2, "live demo · backend connected", "LIVE", name="!!stat-live")
footer(s, 1, dark=True)

# 2 Agenda
s = slide(); light_bg(s)
kicker(s, "Roadmap")
heading(s, [[("What we will ", {}), ("show", {'grad': GRAD_TXT_D})]])
items = [("01", "The problem", "why app reviews need trust"),
         ("02", "Our system", "classify, ask, protect"),
         ("03", "Data + models", "4,000 reviews, four classifiers"),
         ("04", "Results", "accuracy, RAG, privacy, bias"),
         ("05", "Live demo", "working site + backend")]
# connecting spine
rect(s, 1.06, 2.5, 0.045, 3.75, AZURE, alpha=30,
     shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5)
for i, (num, t, d) in enumerate(items):
    y = 2.12 + i * 0.94
    glass_card(s, 1.75, y, 10.95, 0.8, radius=0.16)
    disc = grad_rect(s, 0.72, y + 0.06, 0.68, 0.68,
                     [(0, "1D4ED8", None), (100000, "22D3EE", None)], ang=2700000,
                     shape=MSO_SHAPE.OVAL)
    _glow(disc, rad=50000, alpha=24000)
    anim_targets[-1].append(disc.shape_id)
    text(s, 0.72, y + 0.22, 0.68, 0.4, num, size=17, bold=True, color=WHITE,
         font=DISPLAY, align=PP_ALIGN.CENTER)
    text(s, 2.2, y + 0.2, 4.6, 0.5, t, size=23, bold=True, color=INK)
    text(s, 7.1, y + 0.27, 5.3, 0.45, d, size=16.5, color=MUTE)
footer(s, 2)

# 3 Problem
s = slide(); light_bg(s)
kicker(s, "The problem")
heading(s, [[("Reviews are everywhere.", {})],
            [("Trust is ", {}), ("not.", {'grad': GRAD_TXT_D})]], size=40)
text(s, 0.6, 3.3, 5.5, 1.6,
     [[("Accuracy alone does not make a review system ", {}),
       ("trustworthy.", {'bold': True, 'color': COBALT})]],
     size=21, color=INK, leading=1.3)
grad_rect(s, 0.63, 4.75, 1.3, 0.08,
          [(0, "1D4ED8", None), (100000, "22D3EE", None)], ang=0,
          shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5)
pains = [(glyph_layers, "288,065", "Google Play reviews in the corpus — nobody can read them all"),
         (glyph_star, "Star ratings", "hide the reason: crash, ads, update, or login?"),
         (glyph_alert, "No evidence", "a confident answer can still be wrong — or leak personal data")]
for i, (glyph, big, d) in enumerate(pains):
    y = 1.92 + i * 1.64
    glass_card(s, 6.55, y, 6.18, 1.46)
    icon_disc(s, 7.28, y + 0.73, d=0.82)
    glyph(s, 7.28, y + 0.73)
    text(s, 8.0, y + 0.18, 4.55, 0.55, big, size=25, bold=True, color=COBALT,
         font=DISPLAY)
    text(s, 8.0, y + 0.74, 4.5, 0.62, d, size=15, color=MUTE, leading=1.16)
footer(s, 3)

# 4 Solution
s = slide(); dark_bg(s, 1)
kicker(s, "Our solution", dark=True)
heading(s, [[("One system, ", {}), ("three promises", {'grad': GRAD_TXT})]],
        y=1.0, size=46, dark=True)
promises = [(glyph_bars, "CLASSIFY", ["positive or negative,", "with evidence words"]),
            (glyph_chat, "ASK", ["answers cited from real", "reviews — or it abstains"]),
            (glyph_shield, "PROTECT", ["personal data masked", "before anyone sees it"])]
for i, (glyph, t, d) in enumerate(promises):
    x = 0.6 + i * 4.18
    # stacked-card depth behind
    back = rect(s, x + 0.14, 2.62, 3.85, 3.05, AZURE,
                shape=MSO_SHAPE.ROUNDED_RECTANGLE, alpha=14, radius=0.075)
    glass_card(s, x, 2.48, 3.85, 3.05, dark=True)
    icon_disc(s, x + 0.72, 3.22, d=0.9, dark=True)
    glyph(s, x + 0.72, 3.22)
    text(s, x + 0.38, 3.92, 3.2, 0.6, t, size=27, bold=True, font=DISPLAY,
         color=WHITE)
    grad_rect(s, x + 0.4, 4.52, 0.85, 0.07,
              [(0, "1D4ED8", None), (100000, "22D3EE", None)], ang=0,
              shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5)
    text(s, x + 0.38, 4.68, 3.25, 0.9, d, size=17.5, color=MUTE_D, leading=1.28)
text(s, 0.6, 6.1, 12.1, 0.5,
     "Every claim in this deck is measured, not promised.",
     size=18, color=MUTE_D)
footer(s, 4, dark=True)

# 5 Data funnel
s = slide(); light_bg(s)
kicker(s, "Data")
heading(s, [[("288,065 raw reviews to ", {}),
             ("4,000 we can defend", {'grad': GRAD_TXT_D})]], size=36)
steps = [("288,065", "AppReviews corpus · 395 apps", 7.55,
          [(0, "12255C", None), (100000, "1D4ED8", None)]),
         ("87,830", "after dedupe + English + length filters", 6.25,
          [(0, "1D4ED8", None), (100000, "2563EB", None)]),
         ("4,000", "balanced · 2,000 negative / 2,000 positive", 4.95,
          [(0, "2563EB", None), (100000, "0EA5E9", None)]),
         ("3,200 / 400 / 400", "train / validation / test · seed 42", 3.7,
          [(0, "0EA5E9", None), (100000, "22D3EE", None)])]
for i, (big, d, w, stops) in enumerate(steps):
    y = 2.28 + i * 1.1
    bar = grad_rect(s, 0.6, y, w, 0.86, stops, ang=0,
                    shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5, shadow=True)
    anim_targets[-1].append(bar.shape_id)
    # glossy top sheen
    rect(s, 0.85, y + 0.09, w - 0.5, 0.16, WHITE,
         shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5, alpha=22)
    text(s, 1.0, y + 0.18, 4.6, 0.55, big, size=25, bold=True, color=WHITE,
         font=DISPLAY)
    if i < 3:
        text(s, 0.95, y + 0.8, 0.5, 0.35, "⌄", size=20, bold=True, color=AZURE,
             align=PP_ALIGN.CENTER, anim=False)
    text(s, 0.6 + w + 0.32, y + 0.25, 12.65 - w, 0.5, d, size=16, color=MUTE)
text(s, 0.6, 6.62, 12.1, 0.4,
     "1-2 star negative · 4-5 star positive · 3-star dropped · licence not stated, recorded honestly",
     size=14.5, color=MUTE)
footer(s, 5)


# 6-7 How it works (Morph pair)
def flow_slide(n, highlight):
    s = slide(); light_bg(s)
    kicker(s, "How it works")
    heading(s, [[("From review to ", {}), ("trusted answer", {'grad': GRAD_TXT_D})]],
            size=38)
    nodes = [("Review", "raw text"), ("Clean", "tokenise · stem"),
             ("Classify", "4 models compared"), ("Retrieve", "evidence reviews"),
             ("Answer", "cited or abstain")]
    # connector spine behind nodes
    grad_rect(s, 1.2, 3.62, 10.9, 0.07,
              [(0, "1D4ED8", 40), (100000, "22D3EE", 40)], ang=0,
              shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5)
    for i, (t, d) in enumerate(nodes):
        x = 0.6 + i * 2.52
        big = (i == highlight)
        y, h = (2.38, 2.55) if big else (2.82, 1.72)
        if big:
            c = grad_rect(s, x, y, 2.25, h,
                          [(0, "12255C", None), (60000, "1D4ED8", None),
                           (100000, "0EA5E9", None)], ang=2700000,
                          shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.09,
                          shadow=True, name=f"flow-node-{i}")
            _glow(c, rad=80000, alpha=30000)
            rect(s, x + 0.16, y + 0.08, 1.93, 0.04, WHITE,
                 shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5, alpha=30)
            # step badge
            badge = rect(s, x + 0.82, y - 0.3, 0.6, 0.6, CYAN, shape=MSO_SHAPE.OVAL)
            _glow(badge, rad=55000, alpha=55000)
            text(s, x + 0.82, y - 0.17, 0.6, 0.4, str(i + 1), size=19, bold=True,
                 color=NAVY2, font=DISPLAY, align=PP_ALIGN.CENTER, anim=False)
        else:
            c = glass_card(s, x, y, 2.25, h, radius=0.09, name=f"flow-node-{i}")
            text(s, x + 0.2, y + 0.14, 1.85, 0.35, f"0{i + 1}", size=13,
                 bold=True, color=AZURE, align=PP_ALIGN.CENTER, anim=False)
        anim_targets[-1].append(c.shape_id)
        tt = text(s, x + 0.15, y + (0.52 if big else 0.52), 1.95, 0.6, t,
                  size=24 if big else 20, bold=True,
                  color=WHITE if big else INK, font=DISPLAY,
                  align=PP_ALIGN.CENTER, name=f"flow-title-{i}")
        td = text(s, x + 0.13, y + (1.3 if big else 1.06), 2.0, 0.6, d, size=14.5,
                  color=MUTE_D if big else MUTE, align=PP_ALIGN.CENTER,
                  name=f"flow-desc-{i}")
        if i < 4:
            text(s, x + 2.2, 3.42, 0.38, 0.5, "›", size=30, bold=True,
                 color=AZURE, align=PP_ALIGN.CENTER, anim=False)
    footer(s, n)
    return s


s = flow_slide(6, 2)
glass_card(s, 2.35, 5.5, 8.65, 0.92, radius=0.16)
text(s, 2.6, 5.74, 8.15, 0.55,
     [[("Lexicon · TF-IDF + Naive Bayes · LSTM + Word2Vec · BERT-mini",
        {'bold': True, 'color': INK})],
      [("same split, same test", {'color': MUTE, 'size': 14})]],
     size=16.5, align=PP_ALIGN.CENTER, leading=1.2)

s = flow_slide(7, 4)
glass_card(s, 0.6, 5.3, 12.13, 1.52)
models = [("Lexicon", 79.5), ("TF-IDF+NB", 84.5), ("BERT-mini", 85.3), ("LSTM", 85.5)]
for i, (name, v) in enumerate(models):
    x = 0.98 + i * 3.0
    best = (v == 85.5)
    if best:
        # highlight panel so the winning model reads at a glance
        panel = rect(s, x - 0.16, 5.36, 2.88, 1.36, AZURE,
                     shape=MSO_SHAPE.ROUNDED_RECTANGLE, alpha=14, radius=0.12)
        set_grad_line(panel, [(0, "0EA5E9", 100), (100000, "1D4ED8", 85)],
                      w_pt=2.0)
        _glow(panel, rad=60000, alpha=30000)
        anim_targets[-1].append(panel.shape_id)
        pill = grad_rect(s, x + 1.62, 5.44, 1.02, 0.36,
                         [(0, "1D4ED8", None), (100000, "0EA5E9", None)],
                         ang=0, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5)
        _glow(pill, rad=45000, alpha=45000)
        anim_targets[-1].append(pill.shape_id)
        text(s, x + 1.62, 5.49, 1.02, 0.3, "★ BEST", size=11.5, bold=True,
             color=WHITE, align=PP_ALIGN.CENTER, anim=False)
    text(s, x, 5.48, 2.7, 0.4,
         [[(name, {'bold': True, 'color': COBALT if best else INK})]],
         size=17 if best else 15.5)
    rect(s, x, 5.94, 2.55, 0.3, RGBColor(0xE2, 0xEC, 0xFA),
         shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5)
    fg = grad_rect(s, x, 5.94, 2.55 * v / 100, 0.3,
                   [(0, "1D4ED8", None), (100000, "22D3EE", None)] if best
                   else [(0, "2563EB", None), (100000, "0EA5E9", None)],
                   ang=0, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5)
    if best:
        _glow(fg, rad=50000, alpha=40000)
    anim_targets[-1].append(fg.shape_id)
    rect(s, x + 0.08, 5.98, 2.55 * v / 100 - 0.16, 0.09, WHITE,
         shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5, alpha=30)
    text(s, x, 6.28, 2.7, 0.4, f"{v}%", size=21 if best else 17, bold=True,
         color=COBALT if best else MUTE)
text(s, 9.2, 0.52, 3.55, 0.4, "TEST ACCURACY · n=400", size=12, bold=True,
     color=AZURE, align=PP_ALIGN.RIGHT)


# 8 Results
s = slide(); dark_bg(s, 0)
kicker(s, "Results", dark=True)
heading(s, [[("Measured on ", {}), ("400 unseen reviews", {'grad': GRAD_TXT})]],
        y=0.94, size=40, dark=True)
stats = [("85.5%", ["LSTM + Word2Vec", "best classifier"], "!!stat-acc"),
         ("0.60", ["RAG hit@5", "TF-IDF retriever"], "!!stat-rag"),
         ("5 / 5", ["correct abstentions", "unanswerable questions"], "!!stat-abs")]
for i, (big, d, nm) in enumerate(stats):
    x = 0.6 + i * 4.18
    back = rect(s, x + 0.14, 2.66, 3.85, 3.05, AZURE,
                shape=MSO_SHAPE.ROUNDED_RECTANGLE, alpha=14, radius=0.075)
    glass_card(s, x, 2.52, 3.85, 3.05, dark=True, name=nm)
    if i == 0:
        # winning classifier gets a clear badge instead of the plain dot
        pill = grad_rect(s, x + 2.42, 2.72, 1.18, 0.4,
                         [(0, "1D4ED8", None), (100000, "22D3EE", None)],
                         ang=0, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5)
        _glow(pill, rad=50000, alpha=50000)
        anim_targets[-1].append(pill.shape_id)
        text(s, x + 2.42, 2.78, 1.18, 0.32, "★ BEST", size=12, bold=True,
             color=WHITE, align=PP_ALIGN.CENTER, anim=False)
    else:
        dot = rect(s, x + 3.28, 2.82, 0.15, 0.15, CYAN, shape=MSO_SHAPE.OVAL)
        _glow(dot, rad=55000, alpha=65000)
    text(s, x + 0.38, 3.0, 3.3, 1.25, [[(big, {'grad': GRAD_TXT})]],
         size=62, bold=True, font=DISPLAY)
    grad_rect(s, x + 0.42, 4.28, 0.85, 0.07,
              [(0, "1D4ED8", None), (100000, "22D3EE", None)], ang=0,
              shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5)
    text(s, x + 0.38, 4.52, 3.25, 0.9, d, size=17, color=MUTE_D, leading=1.3)
text(s, 0.6, 6.12, 12.1, 0.5,
     [[("BERT-mini 85.3% · Naive Bayes 84.5% · Lexicon 79.5% — ", {}),
       ("deep learning wins, barely.", {'bold': True, 'color': WHITE})]],
     size=17, color=MUTE_D)
footer(s, 8, dark=True)

# 9 Privacy + grounded answers
s = slide(); light_bg(s)
kicker(s, "Trust checks")
heading(s, [[("It protects people, ", {}), ("not just scores", {'grad': GRAD_TXT_D})]],
        size=38)
checks = [(glyph_shield, "Privacy filter", "19 / 20", "planted identifiers caught",
           ["38 / 38 adversarial obfuscation tests pass.",
            "Emails, phones, CNIC, cards — even spelled out."]),
          (glyph_chat, "Grounded answers", "0.92", "answer faithfulness",
           ["Every answer cites review IDs.",
            "No evidence: it says so, instead of inventing."])]
for i, (glyph, title, big, sub, lines) in enumerate(checks):
    x = 0.6 + i * 6.2
    glass_card(s, x, 2.18, 5.93, 4.0)
    icon_disc(s, x + 0.72, 2.92, d=0.9)
    glyph(s, x + 0.72, 2.92)
    text(s, x + 1.42, 2.66, 4.3, 0.6, title, size=26, bold=True, color=COBALT,
         font=DISPLAY)
    text(s, x + 0.42, 3.62, 5.2, 1.0,
         [[(big, {'size': 52, 'bold': True, 'font': DISPLAY, 'grad': GRAD_TXT_D}),
           (f"  {sub}", {'size': 15.5, 'color': MUTE})]])
    grad_rect(s, x + 0.45, 4.72, 0.85, 0.07,
              [(0, "1D4ED8", None), (100000, "22D3EE", None)], ang=0,
              shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5)
    text(s, x + 0.42, 4.95, 5.15, 1.1, lines, size=16.5, color=MUTE, leading=1.32)
footer(s, 9)

# 10 Responsible AI
s = slide(); light_bg(s)
kicker(s, "Responsible AI")
heading(s, [[("Honest about the ", {}), ("weak spots", {'grad': GRAD_TXT_D})]],
        size=38)
rows = [("Bias probe", "max delta 0.090 (nationality) — reported, not hidden"),
        ("Short reviews", "hardest slice — little text, little signal"),
        ("Licence", "dataset licence not stated — raw text stays out of the ZIP"),
        ("Ceiling", "star rating is a noisy label; 85.5% is not 100%")]
for i, (t, d) in enumerate(rows):
    y = 2.22 + i * 1.13
    glass_card(s, 0.6, y, 12.13, 0.94, radius=0.13)
    grad_rect(s, 0.6, y, 0.14, 0.94,
              [(0, "1D4ED8", None), (100000, "22D3EE", None)], ang=2700000,
              shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5)
    text(s, 1.05, y + 0.26, 3.0, 0.5, t, size=20, bold=True, color=COBALT)
    text(s, 4.25, y + 0.29, 8.15, 0.5, d, size=17.5, color=INK)
footer(s, 10)

# 11 Live demo
s = slide(); dark_bg(s, 1)
kicker(s, "Live demo", dark=True)
heading(s, [[("It is working. ", {}), ("Right now.", {'grad': GRAD_TXT})]],
        y=0.98, size=46, dark=True)
glass_card(s, 0.6, 2.32, 12.13, 1.6, dark=True, name="!!stat-live")
dot = rect(s, 1.08, 2.78, 0.17, 0.17, CYAN, shape=MSO_SHAPE.OVAL)
_glow(dot, rad=60000, alpha=75000)
text(s, 1.48, 2.62, 11.0, 0.65,
     "arsalanahmedk.github.io/trustworthy-review-intelligence",
     size=28, bold=True, color=WHITE, font=DISPLAY)
text(s, 1.48, 3.32, 11.0, 0.4,
     "FastAPI backend on Render · trained model answers live",
     size=16, color=MUTE_D)
demo = [("84.5%", "Naive Bayes serves live — fast + explainable"),
        ("3 tools", "sentiment · ask · privacy mask"),
        ("Fallback", "browser demo if backend sleeps")]
for i, (big, d) in enumerate(demo):
    x = 0.6 + i * 4.18
    glass_card(s, x, 4.42, 3.85, 1.72, dark=True)
    text(s, x + 0.35, 4.66, 3.3, 0.7, [[(big, {'grad': GRAD_TXT})]],
         size=33, bold=True, font=DISPLAY)
    text(s, x + 0.35, 5.42, 3.3, 0.65, d, size=15.5, color=MUTE_D, leading=1.22)
footer(s, 11, dark=True)

# 12 Conclusion
s = slide(); dark_bg(s, 0)
kicker(s, "Conclusion", dark=True)
text(s, 0.6, 0.92, 12.1, 1.85,
     [[("Trust is a ", {}), ("measurement,", {'grad': GRAD_TXT})],
      [("not a claim.", {})]],
     size=56, bold=True, font=DISPLAY, leading=1.04)
grad_rect(s, 0.62, 2.82, 1.25, 0.09,
          [(0, "1D4ED8", None), (100000, "22D3EE", None)], ang=0,
          shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5)
takes = ["4,000 real app reviews, cleaned and balanced",
         "LSTM 85.5% best — every model honestly compared",
         "Cited answers, abstention, privacy, bias — all tested"]
for i, t in enumerate(takes):
    y = 3.22 + i * 0.92
    glass_card(s, 0.6, y, 11.05, 0.76, dark=True, radius=0.18)
    disc = grad_rect(s, 0.88, y + 0.16, 0.4, 0.4,
                     [(0, "1D4ED8", None), (100000, "22D3EE", None)], ang=2700000,
                     shape=MSO_SHAPE.OVAL)
    _glow(disc, rad=45000, alpha=45000)
    rect(s, 0.99, y + 0.36, 0.15, 0.055, WHITE,
         shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5, rot=45)
    rect(s, 1.06, y + 0.28, 0.22, 0.055, WHITE,
         shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5, rot=-50)
    text(s, 1.55, y + 0.19, 9.8, 0.5, t, size=20, color=WHITE)
text(s, 0.6, 6.24, 12.1, 0.6,
     [[("Thank you — ", {'bold': True}), ("questions welcome.", {'color': MUTE_D})]],
     size=25, color=WHITE)
footer(s, 12, dark=True)

# 13 Credits
s = slide(); light_bg(s)
kicker(s, "Credits")
heading(s, [[("Sources & ", {}), ("attribution", {'grad': GRAD_TXT_D})]], size=36)
glass_card(s, 0.6, 2.05, 12.13, 4.35)
text(s, 1.1, 2.45, 11.2, 3.8, [
    [("Design inspired by SlidesCarnival templates (slidescarnival.com),",
      {'color': INK})],
    "used under Creative Commons Attribution 4.0 (CC BY 4.0).",
    "",
    [("Dataset: AppReviews corpus — Ciurumelea et al. (2017), SEAL, University of Zurich,",
      {'color': INK})],
    "via Hugging Face sealuzh/app_reviews. Licence not stated on the dataset card;",
    "raw review text is not redistributed in the submission.",
    "",
    "All results measured by the project pipeline (outputs/results.json).",
], size=17, color=MUTE, leading=1.38)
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
        delay = 110 * i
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

# Safety sweep: enforce OOXML child-element order PowerPoint is strict about.
_RPR_ORDER = ['ln', 'noFill', 'solidFill', 'gradFill', 'blipFill', 'pattFill',
              'grpFill', 'effectLst', 'effectDag', 'highlight', 'uLnTx', 'uLn',
              'uFillTx', 'uFill', 'latin', 'ea', 'cs', 'sym', 'hlinkClick',
              'hlinkMouseOver', 'rtl', 'extLst']
for s in prs.slides:
    for tag in ('a:rPr', 'a:defRPr', 'a:endParaRPr'):
        for el in s._element.iter(qn(tag)):
            kids = list(el)
            kids_sorted = sorted(
                kids, key=lambda c: _RPR_ORDER.index(
                    etree.QName(c).localname)
                if etree.QName(c).localname in _RPR_ORDER else 99)
            if kids != kids_sorted:
                for c in kids:
                    el.remove(c)
                for c in kids_sorted:
                    el.append(c)

# Safety sweep 2: exactly one a:effectLst per spPr (PowerPoint rejects dupes).
for s in prs.slides:
    for spPr in s._element.iter(qn('p:spPr')):
        effs = spPr.findall(qn('a:effectLst'))
        if len(effs) > 1:
            for extra in effs[1:]:
                for child in list(extra):
                    effs[0].append(child)
                spPr.remove(extra)

import os
out = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                    "..", "presentation", "slides.pptx"))
prs.save(out)
print("saved", out, os.path.getsize(out), "bytes,", len(prs.slides._sldIdLst), "slides")
