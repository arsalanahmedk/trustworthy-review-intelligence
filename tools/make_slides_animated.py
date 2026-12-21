#!/usr/bin/env python3
"""Add spec-exact Fade entrance animations to the safe deck.

Input : presentation/slides-safe.pptx  (python-pptx native + Fade transition)
Output: presentation/slides-animated.pptx

Only addition per slide is one <p:timing> element as the LAST child of
<p:sld> (schema order: cSld, clrMapOvr, transition, timing), using the
exact structure PowerPoint writes for Fade entrances
(presetID=10, presetClass="entr", animEffect transition="in" filter="fade",
preceded by a p:set visibility primer). One click per slide: first effect
is clickEffect, the rest are withEffect with staggered stCondLst delays,
so heading -> cards cascade automatically after a single click.
Background / decor / footer / progress shapes are not animated.
Design, content and numbers are untouched.
"""
from pptx import Presentation
from pptx.oxml import parse_xml
from pptx.oxml.ns import nsdecls

SRC = "presentation/slides-safe.pptx"
DST = "presentation/slides-animated.pptx"
EMU_IN = 914400
DUR = 550          # ms per fade
STEP = 140         # ms stagger between groups


def is_content(shape, slide_w, slide_h):
    """Exclude background, decor ovals, footer and progress bar."""
    if shape.width >= slide_w * 0.99 and shape.height >= slide_h * 0.99:
        return False                                   # full-slide background
    if shape.top < 0 or shape.left < 0:
        return False                                   # off-slide decor orbs
    if shape.top >= 6.9 * EMU_IN:
        return False                                   # footer + progress
    text = shape.text_frame.text.strip() if shape.has_text_frame else ""
    if not text and shape.width < 0.25 * EMU_IN and shape.height < 0.25 * EMU_IN:
        return False                                   # tiny decor dots
    return True


def group_shapes(shapes):
    """Group consecutive shapes whose boxes overlap (card + its texts)."""
    groups, cur, box = [], [], None
    for sh in shapes:
        b = (sh.left, sh.top, sh.left + sh.width, sh.top + sh.height)
        pad = 0.05 * EMU_IN
        overlaps = box and not (b[0] > box[2] + pad or b[2] < box[0] - pad
                                or b[1] > box[3] + pad or b[3] < box[1] - pad)
        if cur and overlaps and len(cur) < 8:
            cur.append(sh)
            box = (min(box[0], b[0]), min(box[1], b[1]),
                   max(box[2], b[2]), max(box[3], b[3]))
        else:
            if cur:
                groups.append(cur)
            cur, box = [sh], b
    if cur:
        groups.append(cur)
    return groups


def effect_xml(spid, delay, node_type, nid):
    """One Fade entrance effect; nid is a one-item list counter."""
    def n():
        nid[0] += 1
        return nid[0]
    return f"""
      <p:par>
        <p:cTn id="{n()}" presetID="10" presetClass="entr" presetSubtype="0"
               fill="hold" grpId="0" nodeType="{node_type}">
          <p:stCondLst><p:cond delay="{delay}"/></p:stCondLst>
          <p:childTnLst>
            <p:set>
              <p:cBhvr>
                <p:cTn id="{n()}" dur="1" fill="hold">
                  <p:stCondLst><p:cond delay="0"/></p:stCondLst>
                </p:cTn>
                <p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl>
                <p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst>
              </p:cBhvr>
              <p:to><p:strVal val="visible"/></p:to>
            </p:set>
            <p:animEffect transition="in" filter="fade">
              <p:cBhvr>
                <p:cTn id="{n()}" dur="{DUR}" fill="hold"/>
                <p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl>
              </p:cBhvr>
            </p:animEffect>
          </p:childTnLst>
        </p:cTn>
      </p:par>"""


def timing_xml(groups):
    nid = [4]  # 1 tmRoot, 2 mainSeq, 3 click-step par, 4 inner par
    step = STEP if len(groups) <= 8 else 90  # keep dense slides snappy
    effects, first = [], True
    for gi, group in enumerate(groups):
        for sh in group:
            effects.append(effect_xml(
                sh.shape_id, gi * step,
                "clickEffect" if first else "withEffect", nid))
            first = False
    return parse_xml(f"""
<p:timing {nsdecls('p')}>
  <p:tnLst>
    <p:par>
      <p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot">
        <p:childTnLst>
          <p:seq concurrent="1" nextAc="seek">
            <p:cTn id="2" dur="indefinite" nodeType="mainSeq">
              <p:childTnLst>
                <p:par>
                  <p:cTn id="3" fill="hold">
                    <p:stCondLst>
                      <p:cond delay="indefinite" evt="onClick">
                        <p:tgtEl><p:sldTgt/></p:tgtEl>
                      </p:cond>
                    </p:stCondLst>
                    <p:childTnLst>
                      <p:par>
                        <p:cTn id="4" fill="hold">
                          <p:stCondLst><p:cond delay="0"/></p:stCondLst>
                          <p:childTnLst>{''.join(effects)}
                          </p:childTnLst>
                        </p:cTn>
                      </p:par>
                    </p:childTnLst>
                  </p:cTn>
                </p:par>
              </p:childTnLst>
            </p:cTn>
            <p:prevCondLst>
              <p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond>
            </p:prevCondLst>
            <p:nextCondLst>
              <p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond>
            </p:nextCondLst>
          </p:seq>
        </p:childTnLst>
      </p:cTn>
    </p:par>
  </p:tnLst>
</p:timing>""")


def main():
    prs = Presentation(SRC)
    for i, slide in enumerate(prs.slides, 1):
        content = [s for s in slide.shapes
                   if is_content(s, prs.slide_width, prs.slide_height)]
        groups = group_shapes(content)
        slide._element.append(timing_xml(groups))  # timing = last child
        step = STEP if len(groups) <= 8 else 90
        print(f"slide {i:2d}: {len(content)} shapes animated "
              f"in {len(groups)} cascade groups "
              f"(delays 0..{(len(groups)-1)*step} ms)")
    prs.save(DST)
    print("saved", DST)


if __name__ == "__main__":
    main()
