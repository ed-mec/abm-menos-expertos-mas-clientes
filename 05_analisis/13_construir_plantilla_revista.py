# -*- coding: utf-8 -*-
"""
MANUSCRITO EN EL FORMATO DE LA PLANTILLA DE LA REVISTA
======================================================

Qué hace
--------
Toma el texto del artículo (01_manuscrito/manuscrito.md, ya generado por 07_construir_manuscrito.py) y lo vuelca
dentro de la plantilla Word de la revista (01_manuscrito/plantilla_revista.docx), que aporta el encabezado, los
márgenes, las tipografías, los tamaños, el estilo de las tablas (con la leyenda dentro de la tabla, en la última fila)
y el orden de secciones (Abstract estructurado, Resumen, Introducción, Metodología, Resultados, Discusión,
Conclusiones, declaraciones y Referencias).

Resultado: 01_manuscrito/manuscrito_formato_revista.docx

Cómo se usa (desde 05_analisis, después de 07_construir_manuscrito.py)
    python 13_construir_plantilla_revista.py

Notas
-----
* La numeración de secciones del manuscrito (1 Introducción, 2 Marco teórico, 3 Modelo y métodos, ...) se
  reorganiza a la de la plantilla: el marco teórico pasa a ser la subsección 1.1 de la Introducción, y las
  secciones siguientes se corren una posición (2 Metodología, 3 Resultados, 4 Discusión, 5 Conclusiones).
  Las referencias internas («sección 3.7») se actualizan solas.
* Los datos de autoría, afiliaciones, encabezado de la revista y fechas se dejan como en la plantilla.
* Lo que debe completar el equipo de autores (financiación, conflicto de intereses, contribución de cada autor)
  queda marcado con corchetes y resaltado en amarillo.
"""
import copy
import json
import os
import re
import subprocess
import sys

from docx import Document
from docx.enum.text import WD_COLOR_INDEX
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
MS = os.path.join(RAIZ, "01_manuscrito")
PLANTILLA = os.path.join(MS, "plantilla_revista.docx")
SALIDA = os.path.join(MS, "manuscrito_formato_revista.docx")

TNR = "Times New Roman"

# ----------------------------------------------------------------------------- idioma (--lang es | en)
IDIOMAS = {
    "es": dict(entrada="manuscrito.md", salida="manuscrito_formato_revista.docx", tabla="Tabla ", nota="Nota", nota_rotulo="Nota:",
               marco="Marco teórico y literatura relacionada", metodologia="Metodología",
               omitir=("Resumen", "Declaración de transparencia y disponibilidad de datos", "Referencias", "Material suplementario"),
               declaraciones=("Agradecimientos", "Financiación", "Conflicto de intereses", "Declaración de contribución de los autores"),
               datos_titulo="Declaración de disponibilidad de datos", datos_md="Declaración de transparencia y disponibilidad de datos",
               referencias="Referencias", ref_md="Referencias", apendices="Apéndices",
               apendice_intro="El material suplementario (archivo material_suplementario.docx) reúne los detalles exactos que no caben en el artículo:",
               apendice_lista=[("Apéndice A", "Protocolo ODD y Tablas S1 a S5 (roles, agentes, parámetros, transiciones y criterios de sostenibilidad)."),
                               ("Apéndice B", "Verificación del modelo (Tabla S6)."),
                               ("Apéndice C", "Resultados completos (Tablas S7 a S11)."),
                               ("Apéndice D", "ANOVA y comparaciones por pares (Tablas S12 a S15)."),
                               ("Apéndice E", "Figuras suplementarias S1 a S5."),
                               ("Apéndice F", "Tablas y figuras trasladadas del artículo para cumplir el límite de extensión (Tablas S16 a S21 y Figuras S6 a S11)."),
                               ("Apéndice G", "Análisis de la revisión: descomposición de A, ANOVA con bloques, intervalos bootstrap, estabilidad del η² y robustez de umbrales (Tablas S22 a S26).")]),
    "en": dict(entrada="manuscript_en.md", salida="manuscript_journal_format_en.docx", tabla="Table ", nota="Note", nota_rotulo="Note:",
               marco="Literature review", metodologia="Methodology",
               omitir=("Abstract", "Resumen", "Transparency and data availability statement", "References", "Supplementary material"),
               declaraciones=(),
               datos_titulo="Statement of data consent", datos_md="Transparency and data availability statement",
               referencias="References", ref_md="References", apendices="Appendices",
               apendice_intro="The supplementary material (file supplementary_material.docx) contains the details that do not fit in the article:",
               apendice_lista=[("Appendix A", "Model description: ODD protocol and Tables S1 to S6 (roles, agents, parameters, transitions, rule components and sustainability criteria)."),
                               ("Appendix B", "Verification and reproducibility: verification log, extreme conditions, qualitative patterns and full test-suite results (Tables S7 to S10)."),
                               ("Appendix C", "Full results of the main, provider-share and sensitivity experiments (Tables S11 to S16)."),
                               ("Appendix D", "Paired inference and variance decomposition (Tables S17 to S23)."),
                               ("Appendix E", "Factorial experiment on the components of the entry rule (Tables S24 to S26)."),
                               ("Appendix F", "Robustness of the sustainability thresholds (Tables S27 and S28)."),
                               ("Appendix G", "Individual runs and scale equivalence (Tables S29 to S32)."),
                               ("Appendix H", "Supplementary figures S1 to S11.")]),
}
L = IDIOMAS["es"]

# ----------------------------------------------------------------------------- textos que no vienen del manuscrito
TITULO_ES = "Menos expertos, más clientes: un modelo basado en agentes de organizaciones de red sostenibles"
TITULO_EN = "Fewer experts, more customers: an agent-based model of sustainable network organizations"

ABSTRACT_EN = [
    ("Objective", "To determine, within an agent-based model of an intermediated service network with finite demand and "
                  "capacity-limited providers, how the rule for entering the provider role and each of its components affect "
                  "the network's operational and economic sustainability, including provider welfare."),
    ("Design/Methodology/Approach", "A Python agent-based model of 500 people over 60 months compares universal entry, a fixed "
                                    "expert core and entry conditioned on competence and demand pressure. Four experiments "
                                    "(8,820 runs with common random numbers) include a factorial design that varies supply "
                                    "control, candidate selection, training length and certification threshold. Six "
                                    "sustainability criteria were fixed in advance; inference uses paired differences by seed."),
    ("Results/Discussion", "Universal entry produced about 49 provider exits per run and a median provider income 236–313 "
                           "monetary units below demand-conditioned entry, and none of its runs was sustainable (84% and 13% "
                           "under conditioned entry for simple and complex services). Supply control accounted for 64–88% of the "
                           "variation in provider outcomes; selection, training and certification for about 5% or less each. "
                           "Training mainly affected customers, and with complex services the conditioned rule was limited by "
                           "the lag of long training."),
    ("Conclusions", "Within the model, what protects providers is a mechanism that keeps supply in line with demand, not the "
                    "screening of candidates. The results are conditional on uncalibrated assumptions and need empirical calibration."),
    ("Originality/Value", "The study examines a non-price entry decision that the platform literature has rarely addressed, "
                          "separates access to the provider role from access to income, defines a measurable network "
                          "sustainability that includes provider welfare, and identifies the effect of each rule component "
                          "with a factorial counterfactual design."),
]
KEYWORDS_EN = "agent-based model, intermediated service network, supplier entry, operational sustainability, provider welfare, simulation"

PENDIENTE = "[Por completar por los autores]"


# ----------------------------------------------------------------------------- utilidades de formato
def pandoc_json(md_texto):
    r = subprocess.run(["pandoc", "-f", "markdown", "-t", "json"], input=md_texto.encode("utf-8"),
                       capture_output=True, check=True)
    return json.loads(r.stdout.decode("utf-8"))


def borrar(el):
    el.getparent().remove(el)


def set_text(par, texto):
    """Cambia el texto de un párrafo conservando el formato de su primer run."""
    runs = par.runs
    runs[0].text = texto
    for r in runs[1:]:
        borrar(r._r)


def fmt_run(run, size=10, bold=None, italic=None, font=None, sup=False, sub=False, mono=False, highlight=False):
    f = run.font
    if size:
        f.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    if mono:
        f.name = "Courier New"
        rpr = run._r.get_or_add_rPr()
        rf = rpr.find(qn("w:rFonts"))
        rf.set(qn("w:cs"), "Courier New"); rf.set(qn("w:eastAsia"), "Courier New")
    elif font:
        f.name = font
        rf = run._r.get_or_add_rPr().find(qn("w:rFonts"))
        rf.set(qn("w:cs"), font); rf.set(qn("w:eastAsia"), font)
    if sup:
        f.superscript = True
    if sub:
        f.subscript = True
    if highlight:
        f.highlight_color = WD_COLOR_INDEX.YELLOW


def set_par(par, align=None, before=None, after=None, left=None, hanging=None, keep_next=False, outline=None):
    pf = par.paragraph_format
    if align is not None:
        par.alignment = align
    if before is not None:
        pf.space_before = Pt(before)
    if after is not None:
        pf.space_after = Pt(after)
    if left is not None:
        pf.left_indent = Cm(left)
    if hanging is not None:
        pf.first_line_indent = Cm(-hanging)
    if keep_next:
        pf.keep_with_next = True
    if outline is not None:
        ppr = par._p.get_or_add_pPr()
        o = OxmlElement("w:outlineLvl"); o.set(qn("w:val"), str(outline)); ppr.append(o)


# ----------------------------------------------------------------------------- inline (AST de pandoc -> runs)
def inlines(par, items, size=10, bold=False, italic=False, font=None, highlight=False):
    """Escribe en `par` los elementos en línea de pandoc, respetando negrita, cursiva, código, sup y sub."""
    for it in items:
        t = it["t"]
        if t == "Str":
            fmt_run(par.add_run(it["c"]), size, bold, italic, font, highlight=highlight)
        elif t == "Space":
            fmt_run(par.add_run(" "), size, bold, italic, font, highlight=highlight)
        elif t in ("SoftBreak",):
            fmt_run(par.add_run(" "), size, bold, italic, font, highlight=highlight)
        elif t == "LineBreak":
            par.add_run().add_break()
        elif t == "Strong":
            inlines(par, it["c"], size, True, italic, font, highlight)
        elif t == "Emph":
            inlines(par, it["c"], size, bold, True, font, highlight)
        elif t == "Quoted":
            a, b = ("“", "”") if it["c"][0]["t"] == "DoubleQuote" else ("‘", "’")
            fmt_run(par.add_run(a), size, bold, italic, font)
            inlines(par, it["c"][1], size, bold, italic, font, highlight)
            fmt_run(par.add_run(b), size, bold, italic, font)
        elif t == "Code":
            fmt_run(par.add_run(it["c"][1]), max(size - 1, 8), bold, italic, mono=True)
        elif t == "Superscript":
            for sub in it["c"]:
                if sub["t"] == "Str":
                    fmt_run(par.add_run(sub["c"]), size, bold, italic, font, sup=True)
        elif t == "Subscript":
            for sub in it["c"]:
                if sub["t"] == "Str":
                    fmt_run(par.add_run(sub["c"]), size, bold, italic, font, sub=True)
        elif t == "Cite":
            inlines(par, it["c"][1], size, bold, italic, font, highlight)
        elif t in ("Span", "Link"):
            inlines(par, it["c"][1] if t == "Span" else it["c"][1], size, bold, italic, font, highlight)
        elif t == "Math":
            fmt_run(par.add_run(it["c"][1]), size, bold, italic, font)
        else:
            raise ValueError("elemento en línea no previsto: " + t)


def texto_plano(items):
    out = []
    for it in items:
        t = it["t"]
        if t == "Str":
            out.append(it["c"])
        elif t in ("Space", "SoftBreak"):
            out.append(" ")
        elif t in ("Strong", "Emph", "Superscript", "Subscript"):
            out.append(texto_plano(it["c"]))
        elif t == "Code":
            out.append(it["c"][1])
        elif t == "Quoted":
            out.append(texto_plano(it["c"][1]))
        elif t in ("Span", "Link", "Cite"):
            out.append(texto_plano(it["c"][1]))
    return "".join(out)


# ----------------------------------------------------------------------------- constructor del documento
class Constructor:
    def __init__(self, doc):
        self.doc = doc
        self.body = doc.element.body
        self.sect = self.body.find(qn("w:sectPr"))

    def _nuevo(self):
        """Párrafo nuevo, justo antes del sectPr final."""
        p = self.doc.add_paragraph()      # python-docx lo agrega antes del sectPr
        return p

    # -- títulos
    def h1(self, texto):
        p = self._nuevo()
        fmt_run(p.add_run(texto), 16, True, False, TNR)
        set_par(p, 0, 10, 10, keep_next=True, outline=0)

    def h2(self, texto):
        p = self._nuevo()
        fmt_run(p.add_run(texto), 15, True, True, TNR)
        set_par(p, 0, 10, 10, keep_next=True, outline=1)

    def etiqueta(self, texto):
        """Rótulo en versalitas (como «Tables» o «Figures» en la plantilla)."""
        p = self._nuevo()
        r = p.add_run(texto); fmt_run(r, 9, True, False, TNR); r.font.small_caps = True
        set_par(p, 0, 10, 0, keep_next=True)

    # -- texto
    def parrafo(self, items, size=10, justificar=True, before=9, after=9, bold=False, highlight=False):
        p = self._nuevo()
        inlines(p, items, size, bold, False, None, highlight)
        set_par(p, 3 if justificar else 0, before, after)
        return p

    def parrafo_texto(self, texto, **kw):
        return self.parrafo([{"t": "Str", "c": texto}], **kw)

    def vineta(self, items):
        p = self._nuevo()
        inlines(p, items, 10)
        set_par(p, 3, 4.5, 4.5, left=0.55, hanging=0.4)
        # viñeta con la numeración de la plantilla (numId 1)
        ppr = p._p.get_or_add_pPr()
        numpr = OxmlElement("w:numPr")
        il = OxmlElement("w:ilvl"); il.set(qn("w:val"), "0")
        ni = OxmlElement("w:numId"); ni.set(qn("w:val"), "1")
        numpr.append(il); numpr.append(ni)
        ppr.insert(0, numpr)

    def referencia(self, items):
        p = self._nuevo()
        inlines(p, items, 10)
        set_par(p, 0, 0, 6, left=1.0, hanging=1.0)   # alineado a la izquierda: evita espacios estirados en las URL

    # -- figuras
    def figura(self, ruta, leyenda_items):
        p = self._nuevo()
        p.add_run().add_picture(ruta, width=Cm(16.0))
        set_par(p, 1, 10, 4, keep_next=True)
        c = self._nuevo()
        inlines(c, leyenda_items, 10, False, False, TNR)
        set_par(c, 3, 0, 12)

    # -- tablas (estilo de la plantilla: borde gris, encabezado en negrita, leyenda en la última fila)
    def tabla(self, filas, anchos, leyenda_items, alinear):
        ncol = len(filas[0])
        t = self.doc.add_table(rows=0, cols=ncol)
        tbl = t._tbl
        tblpr = tbl.tblPr
        for hijo in list(tblpr):
            if hijo.tag in (qn("w:tblStyle"), qn("w:tblW"), qn("w:tblBorders"), qn("w:tblLayout"), qn("w:tblLook"), qn("w:tblInd")):
                tblpr.remove(hijo)
        w = OxmlElement("w:tblW"); w.set(qn("w:w"), str(sum(anchos))); w.set(qn("w:type"), "dxa"); tblpr.append(w)
        ind = OxmlElement("w:tblInd"); ind.set(qn("w:w"), "0"); ind.set(qn("w:type"), "dxa"); tblpr.append(ind)
        bd = OxmlElement("w:tblBorders")
        for lado in ("top", "left", "bottom", "right", "insideH", "insideV"):
            b = OxmlElement("w:" + lado)
            b.set(qn("w:val"), "single"); b.set(qn("w:sz"), "4"); b.set(qn("w:space"), "0"); b.set(qn("w:color"), "929292")
            bd.append(b)
        tblpr.append(bd)
        lay = OxmlElement("w:tblLayout"); lay.set(qn("w:type"), "fixed"); tblpr.append(lay)
        grid = tbl.find(qn("w:tblGrid"))
        for gc, ancho in zip(grid.findall(qn("w:gridCol")), anchos):
            gc.set(qn("w:w"), str(ancho))

        def margenes(tc, sup, izq):
            tcpr = tc.get_or_add_tcPr()
            mar = OxmlElement("w:tcMar")
            for lado, val in (("top", sup), ("left", izq), ("bottom", 0 if sup > 80 else 80), ("right", izq)):
                e = OxmlElement("w:" + lado); e.set(qn("w:w"), str(val)); e.set(qn("w:type"), "dxa"); mar.append(e)
            tcpr.append(mar)

        for i, fila in enumerate(filas):
            r = t.add_row()
            trpr = r._tr.get_or_add_trPr()
            cs = OxmlElement("w:cantSplit"); trpr.append(cs)
            if i == 0:
                th = OxmlElement("w:tblHeader"); trpr.append(th)    # el encabezado se repite en cada página
            for j, celda in enumerate(r.cells):
                celda.width = Cm(anchos[j] / 567)
                tcw = celda._tc.get_or_add_tcPr().find(qn("w:tcW"))
                tcw.set(qn("w:w"), str(anchos[j])); tcw.set(qn("w:type"), "dxa")
                margenes(celda._tc, 80, 80)
                par = celda.paragraphs[0]
                texto = fila[j]
                inlines(par, texto, 9, bold=(i == 0), font=TNR)
                set_par(par, 0 if (j == 0 or alinear[j] == "l") else 1, 0, 0)
                par.paragraph_format.line_spacing = 1.0

        # fila de leyenda (sin bordes, combinada), como en la plantilla
        r = t.add_row()
        trpr = r._tr.get_or_add_trPr(); trpr.append(OxmlElement("w:cantSplit"))
        c0 = r.cells[0].merge(r.cells[-1])
        tcpr = c0._tc.get_or_add_tcPr()
        bd2 = OxmlElement("w:tcBorders")
        for lado in ("top", "left", "bottom", "right"):
            b = OxmlElement("w:" + lado); b.set(qn("w:val"), "nil"); bd2.append(b)
        tcpr.append(bd2)
        margenes(c0._tc, 135, 0)
        par = c0.paragraphs[0]
        inlines(par, leyenda_items, 11, font=TNR)
        set_par(par, 3, 0, 0)
        # párrafo vacío de separación
        sep = self._nuevo(); set_par(sep, 0, 0, 6)


# ----------------------------------------------------------------------------- lectura del manuscrito
MAPA_SEC = {"1": "1", "2": "1.1", "3": "2", "4": "3", "5": "4", "6": "5"}


def nuevo_numero(num):
    """'3.7' -> '2.7'; '4' -> '3'; '2' -> '1.1'."""
    if num in MAPA_SEC:
        return MAPA_SEC[num]
    pri, resto = num.split(".", 1)
    return MAPA_SEC[pri] + "." + resto


def remapear_referencias(md):
    """Actualiza «sección 3.7», «secciones 4.4, 4.7 y 4.10» a la numeración de la plantilla."""
    patron = re.compile(r"((?:secci[oó]n(?:es)?|[Ss]ections?)\s+)(\d+(?:\.\d+)?(?:(?:,\s*|\s+(?:y|and)\s+)\d+(?:\.\d+)?)*)")

    def f(m):
        nums = re.sub(r"\d+(?:\.\d+)?", lambda n: nuevo_numero(n.group(0)), m.group(2))
        return m.group(1) + nums
    return patron.sub(f, md)


def dividir_secciones(md):
    """Devuelve (front, [(titulo, nivel, texto_md)]). Divide por encabezados # y ##."""
    lineas = md.split("\n")
    # se descarta el YAML inicial
    if lineas[0].strip() == "---":
        fin = lineas.index("---", 1)
        lineas = lineas[fin + 1:]
    secs, actual = [], None
    for ln in lineas:
        m = re.match(r"^(#{1,2})\s+(.*)$", ln)
        if m:
            actual = [m.group(2).strip(), len(m.group(1)), []]
            secs.append(actual)
        elif actual is not None:
            actual[2].append(ln)
    return [(t, n, "\n".join(c).strip()) for t, n, c in secs]


def anchos_columnas(filas, total=9638):
    """Reparte el ancho de la tabla según el largo del texto de cada columna (con mínimos y máximos)."""
    n = len(filas[0])
    pesos = []
    for j in range(n):
        largo = max(len(texto_plano(f[j])) for f in filas)
        pesos.append(min(max(largo, 6), 70) ** 0.8)
    s = sum(pesos)
    a = [int(total * p / s) for p in pesos]
    # mínimo: que quepa la palabra más larga del encabezado (aprox. 110 twips por letra a 9 pt, más márgenes)
    for j in range(n):
        palabra = max((len(w) for w in texto_plano(filas[0][j]).split()), default=4)
        a[j] = max(a[j], (palabra + 2) * 110 + 160)
    exceso = sum(a) - total
    if exceso > 0:
        k = a.index(max(a)); a[k] -= exceso
    else:
        a[-1] -= exceso
    return a


def bloques_a_documento(cons, bloques, ruta_base, estado):
    """Recorre los bloques de pandoc y los escribe en el documento."""
    i = 0
    while i < len(bloques):
        b = bloques[i]
        t = b["t"]
        if t == "Para" or t == "Plain":
            items = b["c"]
            # leyenda de tabla: «**Tabla N.** ...» seguida de una tabla
            if (items and items[0]["t"] == "Strong" and texto_plano(items[0]["c"]).startswith(L["tabla"])
                    and i + 1 < len(bloques) and bloques[i + 1]["t"] == "Table"):
                leyenda = items
                tabla = bloques[i + 1]
                nota = None
                if (i + 2 < len(bloques) and bloques[i + 2]["t"] == "Para" and bloques[i + 2]["c"]
                        and bloques[i + 2]["c"][0]["t"] == "Emph" and texto_plano(bloques[i + 2]["c"][0]["c"]).startswith(L["nota"])):
                    nota = bloques[i + 2]["c"]
                    i += 1
                escribir_tabla(cons, tabla, leyenda, nota)
                i += 2
                continue
            cons.parrafo(items)
        elif t == "BulletList":
            for it in b["c"]:
                cons.vineta(it[0]["c"])
        elif t == "OrderedList":
            # las enumeraciones del texto «(1) ... (2) ...» se escriben como párrafos normales, con su numeración
            inicio, estilo, delim = b["c"][0][0], b["c"][0][1]["t"], b["c"][0][2]["t"]
            for k, it in enumerate(b["c"][1], inicio):
                pref = f"({k}) " if delim == "TwoParens" else f"{k}. "
                cons.parrafo([{"t": "Str", "c": pref}] + it[0]["c"])
        elif t == "Figure":
            leyenda = b["c"][1][1][0]["c"]
            # buscar la imagen dentro del bloque
            def buscar(x):
                if isinstance(x, dict):
                    if x.get("t") == "Image":
                        return x
                    for v in x.values():
                        r = buscar(v)
                        if r:
                            return r
                elif isinstance(x, list):
                    for v in x:
                        r = buscar(v)
                        if r:
                            return r
                return None
            im = buscar(b["c"][2])
            ruta = os.path.normpath(os.path.join(ruta_base, im["c"][2][0]))
            estado["figuras"] += 1
            cons.figura(ruta, leyenda)
        elif t == "Table":
            raise ValueError("tabla sin leyenda")
        elif t == "HorizontalRule":
            pass
        else:
            raise ValueError("bloque no previsto: " + t)
        i += 1


def escribir_tabla(cons, tabla, leyenda_items, nota_items):
    _, _, colspecs, head, bodies, _ = tabla["c"]
    def fila(f):
        return [c[4][0]["c"] if c[4] else [] for c in f[1]]
    filas = [fila(f) for f in head[1]]
    for cuerpo in bodies:
        for f in cuerpo[3]:
            filas.append(fila(f))
    alinear = ["l"] * len(filas[0])
    # leyenda: «**Tabla N.** texto» + «Nota: texto», con el formato de la plantilla (rótulo en negrita)
    ley = list(leyenda_items)
    if nota_items:
        resto = nota_items[1:]
        while resto and resto[0]["t"] in ("Space", "SoftBreak"):
            resto = resto[1:]
        if resto and resto[0]["t"] == "Str" and resto[0]["c"].startswith("."):
            resto[0] = {"t": "Str", "c": resto[0]["c"][1:]}
        ley += [{"t": "Space"}, {"t": "Strong", "c": [{"t": "Str", "c": L["nota_rotulo"]}]}, {"t": "Space"}] + resto
    cons.tabla(filas, anchos_columnas(filas), ley, alinear)


# ----------------------------------------------------------------------------- programa principal
def main(lang="es"):
    global L, SALIDA
    L = IDIOMAS[lang]
    SALIDA = os.path.join(MS, L["salida"])
    if not os.path.exists(PLANTILLA):
        sys.exit("Falta la plantilla: " + PLANTILLA)
    md = open(os.path.join(MS, L["entrada"]), encoding="utf-8").read()
    md = remapear_referencias(md)
    secs = dividir_secciones(md)
    por_titulo = {t: (n, c) for t, n, c in secs}

    doc = Document(PLANTILLA)
    P = doc.paragraphs

    # ---------------- portada: título, abstract estructurado, resumen, palabras clave
    set_text(P[0], "RESEARCH ARTICLE")
    set_text(P[1], TITULO_ES if lang == "es" else TITULO_EN)
    set_text(P[2], TITULO_EN if lang == "es" else TITULO_ES)   # título en el otro idioma, en cursiva
    if lang == "en":
        P[5].runs[1].text = " Universidad Nacional de Colombia, Sede La Paz, Colombia."
        for k in (6, 7):   # afiliaciones de los coautores: pendientes (no se conocen)
            for rr in P[k].runs[1:]:
                rr.text = ""
            rr = P[k].add_run(" [Affiliation to be completed: Department, Institution, Country.]"); rr.font.size = Pt(10); rr.font.name = TNR
            rr.font.highlight_color = WD_COLOR_INDEX.YELLOW
        for rr in P[8].runs[1:]:
            rr.text = ""
        rr = P[8].add_run("Corresponding author: ebeleno@unal.edu.co"); rr.font.size = Pt(10); rr.font.name = TNR
        for hp in doc.sections[0].header.paragraphs:
            for hr in hp.runs:
                if hr.text == "Journal Name":
                    hr.text = "DecisionTech Review"
    for r in P[4].runs:      # autores, tal como los completó el autor en su versión
        if r.text == "Paula Zuluaga":
            r.text = "Paula Zuluaga Arango"
        elif r.text == "Oscar ":
            r.text = "Oscar Eduardo Meza Aguirre "
    # Abstract: se reemplaza el párrafo de ejemplo por los cinco apartados estructurados
    abs_par = P[12]
    etiquetas = P[13:18]
    borrar(abs_par._p)
    for par, (rotulo, texto) in zip(etiquetas, ABSTRACT_EN):
        for r in list(par.runs):
            borrar(r._r)
        a = par.add_run(rotulo); fmt_run(a, 10, True, False, TNR)
        b = par.add_run(". " + texto); fmt_run(b, 10, False, False, TNR)
        set_par(par, 3, 0, 4)
    # palabras clave en inglés
    kw = P[18]
    for r in list(kw.runs):
        borrar(r._r)
    fmt_run(kw.add_run("Keywords"), 10, True, False, TNR)
    fmt_run(kw.add_run(": " + KEYWORDS_EN), 10, False, False, TNR)
    # Resumen en español
    set_text(P[19], "Resumen")
    # el resumen en español sale siempre de la versión en español
    md_es = remapear_referencias(open(os.path.join(MS, "manuscrito.md" if lang == "es" else "manuscript_en.md"), encoding="utf-8").read())
    cuerpo_res = {t: c for t, n, c in dividir_secciones(md_es)}["Resumen"]
    parrafos = [x.strip() for x in cuerpo_res.split("\n\n") if x.strip()]
    texto_res = parrafos[0]
    ast = pandoc_json(texto_res)["blocks"][0]["c"]
    res_par = P[20]
    for r in list(res_par.runs):
        borrar(r._r)
    inlines(res_par, ast, 10)
    set_par(res_par, 3, 0, 0)
    pc = P[21]
    for r in list(pc.runs):
        borrar(r._r)
    fmt_run(pc.add_run("Palabras clave"), 10, True, False, TNR)
    fmt_run(pc.add_run(": modelo basado en agentes, red de servicios intermediada, entrada de proveedores, "
                       "sostenibilidad operativa, bienestar del proveedor, simulación."), 10, False, False, TNR)

    # ---------------- se conserva la plantilla de la tabla (no hace falta) y se borra todo desde la Introducción
    p_intro = P[25]
    cuerpo = doc.element.body
    sect = cuerpo.find(qn("w:sectPr"))
    borrando = False
    for el in list(cuerpo):
        if el is p_intro._p:
            borrando = True
        if borrando and el is not sect:
            cuerpo.remove(el)

    cons = Constructor(doc)
    estado = {"figuras": 0}
    ruta_base = MS

    def bloques_de(texto):
        return pandoc_json(texto)["blocks"]

    # ---------------- Introducción (+ marco teórico como 1.1)
    def seccion(titulo_md, nuevo_titulo, nivel):
        n, contenido = por_titulo[titulo_md]
        (cons.h1 if nivel == 1 else cons.h2)(nuevo_titulo)
        bloques_a_documento(cons, bloques_de(contenido), ruta_base, estado)

    def numerado(titulo):
        m = re.match(r"^(\d+(?:\.\d+)?)\.?\s+(.*)$", titulo)
        return m.group(1), m.group(2)

    for titulo, nivel, contenido in secs:
        if titulo in L["omitir"]:
            continue
        num, nombre = numerado(titulo)
        nuevo = nuevo_numero(num)
        nivel_nuevo = 1 if "." not in nuevo else 2
        if nuevo == "1.1":
            nombre = L["marco"]
        if nuevo == "2":
            nombre = L["metodologia"]
        (cons.h1 if nivel_nuevo == 1 else cons.h2)(f"{nuevo}. {nombre}" if nivel_nuevo == 1 else f"{nuevo} {nombre}")
        if contenido:
            bloques_a_documento(cons, bloques_de(contenido), ruta_base, estado)

    # ---------------- declaraciones finales según la plantilla
    # el autor retiró los textos de relleno en su versión; se conservan los títulos para que los complete
    for titulo in L["declaraciones"]:
        cons.h1(titulo)
    if lang == "en":
        cons.h1("Contribution statement")
        cons.parrafo_texto("Following the CRediT taxonomy: Edinson Beleno Ardila: conceptualization, methodology, software, "
                           "validation, formal analysis, investigation, data curation, visualization and writing – original draft. "
                           "Paula Zuluaga Arango and Oscar Eduardo Meza Aguirre: conceptualization, methodology, validation, "
                           "supervision and writing – review and editing.")
    cons.h1(L["datos_titulo"])
    bl = bloques_de(por_titulo[L["datos_md"]][1])
    bloques_a_documento(cons, bl, ruta_base, estado)

    # ---------------- referencias
    cons.h1(L["referencias"])
    for bloque in bloques_de(por_titulo[L["ref_md"]][1]):
        cons.referencia(bloque["c"])

    # ---------------- apéndices
    cons.h1(L["apendices"])
    cons.parrafo_texto(L["apendice_intro"])
    for a, txt in L["apendice_lista"]:
        cons.vineta([{"t": "Strong", "c": [{"t": "Str", "c": a + ":"}]}, {"t": "Space"}, {"t": "Str", "c": txt}])

    doc.core_properties.title = TITULO_ES if lang == "es" else TITULO_EN
    doc.save(SALIDA)
    print("Guardado:", SALIDA, "| figuras insertadas:", estado["figuras"])


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", choices=["es", "en"], default="es")
    main(ap.parse_args().lang)
