# -*- coding: utf-8 -*-
"""Convierte el manuscrito (manuscrito.md, ya con tablas y figuras) a LaTeX: 01_manuscrito/latex/manuscrito.tex (+ figuras/ y PDF).
Compila con pdfLaTeX (o XeLaTeX/LuaLaTeX). Requiere pandoc y, para el PDF, latexmk."""
import os, re, shutil, subprocess

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
MAN = os.path.join(RAIZ, "01_manuscrito"); LAT = os.path.join(MAN, "latex"); FIG = os.path.join(RAIZ, "06_figuras")
os.makedirs(os.path.join(LAT, "figuras"), exist_ok=True)
s = open(os.path.join(MAN, "manuscrito.md"), encoding="utf-8").read()

# ---- figuras: leyenda sin numeración manual (LaTeX numera) y ruta local
usadas = re.findall(r"\(\.\./06_figuras/([^)]+)\)", s)
s = re.sub(r"!\[\*\*Figura (\d+)\.\*\* (.*?)\]\(\.\./06_figuras/([^)]+)\)\{width=100%\}", r"![\2](figuras/\3){#fig:\1 width=100%}", s)
for f in usadas:
    shutil.copy(os.path.join(FIG, f), os.path.join(LAT, "figuras", f))

n_tablas = len(re.findall(r"\*\*Tabla \d+\.\*\*", s))
# ---- tablas: "**Tabla N.** leyenda" + tabla  ->  tabla + ": leyenda" (pie/encabezado numerado por LaTeX)
s = re.sub(r"\*\*Tabla (\d+)\.\*\* ([^\n]+)\n\n((?:\|[^\n]*\n)+)", lambda m: m.group(3) + "\n: " + m.group(2) + " {#tbl:" + m.group(1) + "}\n", s)

# ---- referencias cruzadas automáticas (la numeración la asigna LaTeX por orden de aparición)
s = re.sub(r"Figuras (\d+) y (\d+)", r"Figuras \\ref{fig:\1} y \\ref{fig:\2}", s)
s = re.sub(r"Figura (\d+)(?!\d)", r"Figura \\ref{fig:\1}", s)
s = re.sub(r"Tabla (\d+)(?!\d)", r"Tabla \\ref{tbl:\1}", s)

# ---- encabezados: quitar numeración manual; secciones sin número con {-}
def enc(m):
    nivel, resto = m.group(1), m.group(2)
    m2 = re.match(r"^\d+(?:\.\d+)*\.?\s+(.*)$", resto)
    if m2:
        return f"{nivel} {m2.group(1)}"
    return f"{nivel} {resto} {{-}}"
s = re.sub(r"^(#{1,3}) (.+)$", enc, s, flags=re.M)

# ---- caracteres que pdfLaTeX no admite -> comandos LaTeX
for a, b in [("η²", r"\ensuremath{\eta^2}"), ("10⁻⁷", r"10\ensuremath{^{-7}}"), ("η", r"\ensuremath{\eta}"), ("λ", r"\ensuremath{\lambda}"), ("κ", r"\ensuremath{\kappa}"),
             ("−", r"\ensuremath{-}"), ("≥", r"\ensuremath{\geq}"), ("≤", r"\ensuremath{\leq}"), ("≈", r"\ensuremath{\approx}")]:
    s = s.replace(a, b)
# la ecuación ya está en modo matemático: deshacer \ensuremath dentro de $$...$$
def limpia(m):
    return m.group(0).replace(r"\ensuremath{-}", "-")
s = re.sub(r"\$\$.*?\$\$", limpia, s, flags=re.S)
open(os.path.join(LAT, "_tmp.md"), "w", encoding="utf-8").write(s)

hdr = r"""\usepackage{etoolbox}
\usepackage[section]{placeins}
\usepackage{caption}
\captionsetup{font=small,labelfont=bf,justification=raggedright,singlelinecheck=false}
\addto\captionsspanish{\renewcommand{\tablename}{Tabla}\renewcommand{\figurename}{Figura}}
\AtBeginEnvironment{longtable}{\footnotesize\setlength{\tabcolsep}{3pt}}
\usepackage{microtype}
\linespread{1.08}
\setlength{\parskip}{4pt}
\setlength{\parindent}{0pt}
"""
open(os.path.join(LAT, "_encabezado.tex"), "w", encoding="utf-8").write(hdr)
subprocess.run(["pandoc", "_tmp.md", "-s", "--from", "markdown+pipe_tables+yaml_metadata_block+raw_tex+tex_math_dollars", "--to", "latex", "--number-sections",
                "-V", "documentclass=article", "-V", "classoption=11pt", "-V", "geometry:margin=2.5cm", "-V", "colorlinks=true", "-V", "linkcolor=black", "-V", "urlcolor=blue",
                "-H", "_encabezado.tex", "-o", "manuscrito.tex"], cwd=LAT, check=True)

# ---- referencias con sangría francesa
t = open(os.path.join(LAT, "manuscrito.tex"), encoding="utf-8").read()
# etiquetas de tablas (pandoc deja el identificador como texto en las leyendas de tablas)
t, n_lab = re.subn(r"\s*\\\{\\#tbl:(\d+)\\\}\}\\tabularnewline", r"}\\label{tbl:\1}\\tabularnewline", t)
assert n_lab == n_tablas, (n_lab, n_tablas)
i = t.index("\\label{referencias}")
i = t.index("\n", t.index("addcontentsline", i)) + 1
j = t.index("\\hypertarget{material-suplementario}")
bloque = t[i:j].strip("\n")
pars = [p.strip() for p in re.split(r"\n\s*\n", bloque) if p.strip()]
nuevo = "\n\\begingroup\\small\\setlength{\\parskip}{3pt}\n" + "\n\n".join("\\hangindent=1.5em\\hangafter=1\\noindent " + p for p in pars) + "\n\\endgroup\n\n"
t = t[:i] + nuevo + t[j:]
t = t.replace("\\usepackage{lmodern}", "\\IfFileExists{lmodern.sty}{\\usepackage{lmodern}}{}")
open(os.path.join(LAT, "manuscrito.tex"), "w", encoding="utf-8").write(t)
for f in ("_tmp.md", "_encabezado.tex"):
    os.remove(os.path.join(LAT, f))
print("manuscrito.tex generado:", len(t.splitlines()), "líneas;", len(usadas), "figuras copiadas")
