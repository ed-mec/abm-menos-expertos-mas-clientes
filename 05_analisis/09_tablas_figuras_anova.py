# -*- coding: utf-8 -*-
"""Tablas 13-16 y Figuras 13 y S5 (ANOVA y post hoc). Requiere haber ejecutado 08_anova_posthoc.py."""
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TAB = os.path.join(RAIZ, "07_tablas"); FIG = os.path.join(RAIZ, "06_figuras"); SUP = os.path.join(RAIZ, "08_suplementario")
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "svg.fonttype": "none"})

a2 = pd.read_csv(os.path.join(TAB, "anova2_principal.csv"))
gh = pd.read_csv(os.path.join(TAB, "posthoc_games_howell_6celdas.csv"))


def es_num(x, dec=0, signo=False):
    t = f"{x:{'+' if signo else ''},.{dec}f}"
    return t.replace(",", "\u00a0").replace(".", ",")


def pf(p):
    return "<0,001" if p < 0.001 else f"{p:.3f}".replace(".", ",")


def estrellas(p):
    return "***" if p < 0.001 else "**" if p < 0.01 else "*" if p < 0.05 else "ns"


# ---------------- Tabla 13 ----------------
orden = list(dict.fromkeys(a2.etiqueta))
filas = []
for et in orden:
    d = a2[a2.etiqueta == et].set_index("termino")
    def cel(t):
        r = d.loc[t]
        return f"{es_num(r.F, 1)} (η² = {100*r.eta2:.1f} %)".replace(".", ",")
    filas.append({"Métrica": et, "Arquitectura": cel("arquitectura"), "Complejidad": cel("complejidad"), "Interacción": cel("arquitectura:complejidad"),
                  "Residual (% de la varianza)": f"{100*d.loc['Residual','eta2']:.1f} %".replace(".", ","),
                  "Shapiro (residuos) p": pf(d.loc['Residual', 'shapiro_residuos_p']), "Levene p": pf(d.loc['Residual', 'levene_p'])})
t13 = pd.DataFrame(filas)
t13.to_csv(os.path.join(TAB, "tabla_13.csv"), index=False, encoding="utf-8-sig")

# ---------------- Tabla 14 ----------------
plan = [("alta-A", "alta-B", "A − B (alta)"), ("alta-A", "alta-C", "A − C (alta)"), ("alta-B", "alta-C", "B − C (alta)"),
        ("baja-A", "baja-B", "A − B (baja)"), ("baja-A", "baja-C", "A − C (baja)"), ("baja-B", "baja-C", "B − C (baja)"),
        ("alta-A", "baja-A", "A: alta − baja"), ("alta-B", "baja-B", "B: alta − baja"), ("alta-C", "baja-C", "C: alta − baja")]
mets = [("satisfaccion", "Satisfacción", 3), ("calidad_recibida", "Calidad", 3), ("clientes_activos", "Clientes", 0), ("ingreso_mediano", "Ingreso mediano", 0),
        ("gini_ingreso", "Gini", 3), ("margen_operativo", "Margen (u.m.)", 0)]
filas = []
for g1, g2, lab in plan:
    fila = {"Comparación (diferencia de medias)": lab}
    for m, et, dec in mets:
        r = gh[(gh.metrica == m) & (gh.grupo_1 == g1) & (gh.grupo_2 == g2)].iloc[0]
        v = es_num(r.dif_medias, dec, True)
        fila[et] = f"{v} {estrellas(r.p_games_howell)}"
    filas.append(fila)
t14 = pd.DataFrame(filas)
t14.to_csv(os.path.join(TAB, "tabla_14.csv"), index=False, encoding="utf-8-sig")

# ---------------- Tabla 15: ANOVA arquitectura x proporción ----------------
ap = pd.read_csv(os.path.join(TAB, "anova2_proporcion.csv"))
et = {"satisfaccion": "Satisfacción", "ingreso_mediano": "Ingreso mediano", "demanda_no_atendida_mes": "Demanda no atendida", "utilizacion": "Utilización", "margen_operativo": "Margen operativo"}
filas = []
for cx in ("alta", "baja"):
    for m in et:
        d = ap[(ap.complejidad == cx) & (ap.metrica == m)].set_index("termino")
        filas.append({"Complejidad": cx, "Métrica": et[m],
                      "Arquitectura (% var.)": f"{100*d.loc['arquitectura','eta2']:.1f}", "Proporción inicial (% var.)": f"{100*d.loc['prop','eta2']:.1f}",
                      "Interacción (% var.)": f"{100*d.loc['arquitectura:prop','eta2']:.1f}", "Residual (% var.)": f"{100*d.loc['Residual','eta2']:.1f}",
                      "F de la interacción": f"{d.loc['arquitectura:prop','F']:.1f}"})
t15 = pd.DataFrame(filas); t15.to_csv(os.path.join(TAB, "tabla_15.csv"), index=False, encoding="utf-8-sig")

# ---------------- Tabla 16: eta² de sensibilidad ----------------
es = pd.read_csv(os.path.join(TAB, "anova_sensibilidad_eta2.csv"))
nom = es.drop_duplicates("parametro").set_index("parametro").nombre
filas = []
for par in nom.index:
    fila = {"Parámetro": nom[par]}
    for m, lab in (("satisfaccion", "Satisfacción"), ("ingreso_mediano", "Ingreso mediano")):
        for a in "ABC":
            r = es[(es.parametro == par) & (es.metrica == m) & (es.arquitectura == a)].iloc[0]
            fila[f"{lab} {a}"] = f"{100*r.eta2:.0f}"
    filas.append(fila)
t16 = pd.DataFrame(filas)
t16["_o"] = t16[["Satisfacción A", "Satisfacción B", "Satisfacción C"]].astype(float).max(axis=1)
t16 = t16.sort_values("_o", ascending=False).drop(columns="_o")
t16.to_csv(os.path.join(TAB, "tabla_16.csv"), index=False, encoding="utf-8-sig")
for n, t in [(13, t13), (14, t14), (15, t15), (16, t16)]:
    open(os.path.join(TAB, f"tabla_{n}.md"), "w", encoding="utf-8").write(t.to_markdown(index=False))

# ---------------- Figura 13 ----------------
fig, ax = plt.subplots(figsize=(8.5, 5.2))
terms = [("arquitectura", "Regla de entrada", "#0072B2"), ("complejidad", "Complejidad", "#E69F00"), ("arquitectura:complejidad", "Combinación de ambas", "#CC79A7"), ("Residual", "Azar entre repeticiones", "#BBBBBB")]
y = np.arange(len(orden))[::-1]
left = np.zeros(len(orden))
for t, lab, col in terms:
    v = np.array([100 * a2[(a2.etiqueta == e) & (a2.termino == t)].eta2.iloc[0] for e in orden])
    ax.barh(y, v, left=left, color=col, label=lab, height=0.7)
    for yi, vi, li in zip(y, v, left):
        if vi >= 6:
            ax.text(li + vi / 2, yi, f"{vi:.0f}", ha="center", va="center", fontsize=7.5, color="white" if col != "#BBBBBB" else "black")
    left += v
ETIQ = {"Utilización": "Uso de la capacidad", "Tasa de recompra": "Recompra", "Inestabilidad de proveedores (CV)": "Inestabilidad del n.º de proveedores"}
ax.set_yticks(y); ax.set_yticklabels([ETIQ.get(o, o) for o in orden]); ax.set_xlim(0, 100); ax.set_xlabel("Porcentaje de la variación total explicado (ANOVA de dos vías, 600 simulaciones)")
ax.legend(frameon=False, ncol=2, loc="upper center", bbox_to_anchor=(0.45, -0.12))
fig.tight_layout(); fig.savefig(os.path.join(FIG, "figura_13_descomposicion_de_varianza.png"), dpi=300, bbox_inches="tight", facecolor="white")
fig.savefig(os.path.join(FIG, "figura_13_descomposicion_de_varianza.svg"), bbox_inches="tight", facecolor="white"); plt.close(fig)

# ---------------- Figura S5: mapa de calor de eta² en sensibilidad ----------------
fig, axs = plt.subplots(1, 2, figsize=(11, 5.2), sharey=True)
orden_p = t16["Parámetro"].tolist()
for ax, (m, tit) in zip(axs, [("satisfaccion", "Satisfacción"), ("ingreso_mediano", "Ingreso mediano del proveedor")]):
    M = np.array([[100 * es[(es.nombre == p) & (es.metrica == m) & (es.arquitectura == a)].eta2.iloc[0] for a in "ABC"] for p in orden_p])
    im = ax.imshow(M, cmap="Blues", vmin=0, vmax=100, aspect="auto")
    ax.set_xticks(range(3)); ax.set_xticklabels(["A", "B", "C"]); ax.set_title(tit)
    for i in range(M.shape[0]):
        for j in range(3):
            ax.text(j, i, f"{M[i, j]:.0f}", ha="center", va="center", fontsize=8, color="white" if M[i, j] > 55 else "black")
axs[0].set_yticks(range(len(orden_p))); axs[0].set_yticklabels(orden_p, fontsize=8)
fig.colorbar(im, ax=axs, shrink=0.8, label="η² (% de la varianza entre niveles del parámetro)")
fig.savefig(os.path.join(SUP, "figura_S5_eta2_sensibilidad.png"), dpi=300, bbox_inches="tight", facecolor="white")
fig.savefig(os.path.join(SUP, "figura_S5_eta2_sensibilidad.svg"), bbox_inches="tight", facecolor="white"); plt.close(fig)
print("tablas 13-16 y figuras 13/S5 listas")
