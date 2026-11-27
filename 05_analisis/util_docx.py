# -*- coding: utf-8 -*-
"""Formato común de los documentos Word (manuscrito y suplemento)."""
import math
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_ORIENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement


def _borde(celda):
    tcPr = celda._tc.get_or_add_tcPr()
    b = OxmlElement("w:tcBorders")
    for lado in ("top", "left", "bottom", "right"):
        e = OxmlElement(f"w:{lado}"); e.set(qn("w:val"), "single"); e.set(qn("w:sz"), "4"); e.set(qn("w:color"), "999999"); b.append(e)
    tcPr.append(b)


def _sombra(celda, color="E7ECF1"):
    tcPr = celda._tc.get_or_add_tcPr()
    sh = OxmlElement("w:shd"); sh.set(qn("w:val"), "clear"); sh.set(qn("w:color"), "auto"); sh.set(qn("w:fill"), color); tcPr.append(sh)


def _fijar_anchos(t, total_cm):
    ncol = len(t.columns)
    mx = [1] * ncol
    for row in t.rows:
        for j, c in enumerate(row.cells):
            mx[j] = max(mx[j], len(c.text))
    pesos = [max(1.3, math.sqrt(m)) for m in mx]
    tot = sum(pesos)
    anchos = [total_cm * p / tot for p in pesos]
    t.autofit = False
    tblPr = t._tbl.tblPr
    for e in tblPr.findall(qn("w:tblW")): tblPr.remove(e)
    w = OxmlElement("w:tblW"); w.set(qn("w:w"), str(int(total_cm / 2.54 * 1440))); w.set(qn("w:type"), "dxa"); tblPr.append(w)
    lay = OxmlElement("w:tblLayout"); lay.set(qn("w:type"), "fixed"); tblPr.append(lay)
    for j, gc in enumerate(t._tbl.tblGrid.findall(qn("w:gridCol"))):
        gc.set(qn("w:w"), str(int(anchos[j] / 2.54 * 1440)))
    for row in t.rows:
        for j, c in enumerate(row.cells):
            c.width = Cm(anchos[j])


def formatear(ruta, horizontal=False):
    doc = Document(ruta)
    sec = doc.sections[0]
    if horizontal:
        sec.orientation = WD_ORIENT.LANDSCAPE
        sec.page_width = Cm(27.94); sec.page_height = Cm(21.59)
        ancho = 27.94 - 4.4
    else:
        sec.page_width = Cm(21.59); sec.page_height = Cm(27.94)
        ancho = 21.59 - 4.4
    sec.left_margin = sec.right_margin = Cm(2.2); sec.top_margin = sec.bottom_margin = Cm(2.2)
    est = {s.name: s for s in doc.styles}
    for name in ["Normal", "Body Text", "First Paragraph", "Compact"]:
        if name in est:
            est[name].font.name = "Calibri"; est[name].font.size = Pt(10.5)
    for name, size in [("Title", 18), ("Subtitle", 11), ("Heading 1", 14), ("Heading 2", 12), ("Heading 3", 11)]:
        if name in est:
            st = est[name]; st.font.name = "Calibri"; st.font.size = Pt(size); st.font.color.rgb = RGBColor(0x1F, 0x2D, 0x3D)
    for t in doc.tables:
        _fijar_anchos(t, ancho)
        ncol = len(t.columns)
        fs = 7 if ncol >= 6 else 8
        for i, row in enumerate(t.rows):
            trPr = row._tr.get_or_add_trPr(); trPr.append(OxmlElement("w:cantSplit"))
            for c in row.cells:
                _borde(c)
                if i == 0:
                    _sombra(c)
                for p in c.paragraphs:
                    p.paragraph_format.space_after = Pt(0); p.paragraph_format.space_before = Pt(0)
                    for r in p.runs:
                        r.font.size = Pt(fs); r.font.name = "Calibri"
                        if i == 0:
                            r.bold = True
    for p in doc.paragraphs:
        if p.style.name in ("Image Caption", "Captioned Figure"):
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for r in p.runs:
                r.font.size = Pt(9)
    doc.save(ruta)
