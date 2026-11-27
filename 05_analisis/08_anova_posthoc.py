# -*- coding: utf-8 -*-
"""ANOVA y pruebas post hoc.
 (a) Experimento principal: ANOVA de dos vías (arquitectura x complejidad), supuestos, ANOVA de Welch por complejidad y
     post hoc de Games-Howell (robusto a varianzas desiguales) y Tukey HSD sobre las seis celdas.
 (b) Proporción de proveedores: ANOVA de dos vías (arquitectura x proporción inicial) por complejidad y post hoc dentro de cada arquitectura.
 (c) Sensibilidad: ANOVA de una vía por parámetro y arquitectura (eta^2) y post hoc nivel bajo/alto frente a base.
Salidas en 07_tablas/ (CSV)."""
import os, itertools, warnings
import numpy as np
import pandas as pd
from scipy import stats
import statsmodels.formula.api as smf
from statsmodels.stats.anova import anova_lm
from statsmodels.stats.oneway import anova_oneway
from statsmodels.stats.multicomp import pairwise_tukeyhsd

warnings.filterwarnings("ignore")
RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
LIMP = os.path.join(RAIZ, "04_datos", "limpios"); TAB = os.path.join(RAIZ, "07_tablas")

METS = [("satisfaccion", "Satisfacción"), ("calidad_recibida", "Calidad recibida"), ("tasa_recompra", "Tasa de recompra"),
        ("clientes_activos", "Clientes activos (mes 60)"), ("demanda_no_atendida_mes", "Demanda no atendida"),
        ("utilizacion", "Utilización"), ("proveedores_activos", "Proveedores activos (mes 60)"), ("ingreso_mediano", "Ingreso mediano del proveedor"),
        ("prop_gana_sostenible", "Proveedores con ingreso sostenible"), ("gini_ingreso", "Gini del ingreso"),
        ("margen_operativo", "Margen operativo"), ("estabilidad_prov", "Inestabilidad de proveedores (CV)")]


def games_howell(grupos, nombres):
    """Games-Howell: comparaciones por pares con varianzas desiguales (Welch) y distribución del rango studentizado."""
    k = len(grupos); filas = []
    n = [len(g) for g in grupos]; m = [np.mean(g) for g in grupos]; v = [np.var(g, ddof=1) for g in grupos]
    for i, j in itertools.combinations(range(k), 2):
        se2 = v[i] / n[i] + v[j] / n[j]
        se = np.sqrt(se2)
        if se == 0:
            filas.append((nombres[i], nombres[j], m[i] - m[j], np.nan, np.nan, np.nan, np.nan)); continue
        df = se2 ** 2 / ((v[i] / n[i]) ** 2 / (n[i] - 1) + (v[j] / n[j]) ** 2 / (n[j] - 1))
        q = abs(m[i] - m[j]) / (se / np.sqrt(2))
        p = stats.studentized_range.sf(q, k, df)
        qc = stats.studentized_range.ppf(0.95, k, df)
        half = qc * se / np.sqrt(2)
        filas.append((nombres[i], nombres[j], m[i] - m[j], m[i] - m[j] - half, m[i] - m[j] + half, p, df))
    return pd.DataFrame(filas, columns=["grupo_1", "grupo_2", "dif_medias", "ic95_inf", "ic95_sup", "p_games_howell", "gl_welch"])


def anova2(df, y, f1, f2):
    d = df[[f1, f2, y]].dropna().rename(columns={y: "y"}).copy()
    d["y"] = d["y"].astype(float)
    mod = smf.ols(f"y ~ C({f1}) * C({f2})", d).fit()
    an = anova_lm(mod, typ=2)
    sst = an["sum_sq"].sum(); sse = an.loc["Residual", "sum_sq"]
    sw = stats.shapiro(mod.resid.sample(min(len(mod.resid), 5000), random_state=1) if len(mod.resid) > 5000 else mod.resid)
    cell = d.groupby([f1, f2]).y.apply(list).tolist()
    lev = stats.levene(*cell, center="median")
    filas = []
    for t in an.index:
        if t == "Residual":
            continue
        filas.append(dict(termino=t.replace(f"C({f1})", f1).replace(f"C({f2})", f2), gl=an.loc[t, "df"], suma_cuad=an.loc[t, "sum_sq"], F=an.loc[t, "F"], p=an.loc[t, "PR(>F)"],
                          eta2=an.loc[t, "sum_sq"] / sst, eta2_parcial=an.loc[t, "sum_sq"] / (an.loc[t, "sum_sq"] + sse)))
    filas.append(dict(termino="Residual", gl=an.loc["Residual", "df"], suma_cuad=sse, F=np.nan, p=np.nan, eta2=sse / sst, eta2_parcial=np.nan))
    out = pd.DataFrame(filas)
    out["shapiro_residuos_W"] = sw[0]; out["shapiro_residuos_p"] = sw[1]; out["levene_estadistico"] = lev[0]; out["levene_p"] = lev[1]
    return out


# ------------------------------------------------------------------ (a) principal
res = pd.read_csv(os.path.join(LIMP, "exp_principal_resumen_limpio.csv"))
res["celda"] = res.complejidad + "-" + res.arquitectura
filas = []; welch = []; gh_all = []; tk_all = []
for m, nombre in METS:
    a2 = anova2(res, m, "arquitectura", "complejidad"); a2.insert(0, "metrica", m); a2.insert(1, "etiqueta", nombre); filas.append(a2)
    for cx in ("alta", "baja"):
        d = res[res.complejidad == cx]
        g = [d[d.arquitectura == a][m].astype(float).to_numpy() for a in "ABC"]
        w = anova_oneway(g, use_var="unequal", welch_correction=True)
        ss_b = sum(len(x) * (x.mean() - np.concatenate(g).mean()) ** 2 for x in g); ss_t = ((np.concatenate(g) - np.concatenate(g).mean()) ** 2).sum()
        welch.append(dict(metrica=m, etiqueta=nombre, complejidad=cx, F_welch=w.statistic, gl1=w.df_num, gl2=w.df_denom, p=w.pvalue, eta2=ss_b / ss_t,
                          kruskal_p=stats.kruskal(*g)[1]))
    # post hoc sobre las seis celdas
    celdas = [f"{cx}-{a}" for cx in ("alta", "baja") for a in "ABC"]
    grp = [res[res.celda == c][m].astype(float).to_numpy() for c in celdas]
    gh = games_howell(grp, celdas); gh.insert(0, "metrica", m); gh_all.append(gh)
    tk = pairwise_tukeyhsd(res[m].astype(float), res.celda, alpha=0.05)
    t = pd.DataFrame(tk._results_table.data[1:], columns=tk._results_table.data[0]); t.insert(0, "metrica", m); tk_all.append(t)
pd.concat(filas).to_csv(os.path.join(TAB, "anova2_principal.csv"), index=False, encoding="utf-8-sig")
pd.DataFrame(welch).to_csv(os.path.join(TAB, "anova_welch_por_complejidad.csv"), index=False, encoding="utf-8-sig")
gh_all = pd.concat(gh_all); gh_all.to_csv(os.path.join(TAB, "posthoc_games_howell_6celdas.csv"), index=False, encoding="utf-8-sig")
pd.concat(tk_all).to_csv(os.path.join(TAB, "posthoc_tukey_6celdas.csv"), index=False, encoding="utf-8-sig")

# ------------------------------------------------------------------ (b) proporción
pr = pd.read_csv(os.path.join(LIMP, "exp_proporcion_resumen_limpio.csv"))
pr["prop"] = pr.prop_inicial.map(lambda x: f"{int(round(x*100)):02d}%")
filas = []; ghp = []
for cx in ("alta", "baja"):
    d0 = pr[pr.complejidad == cx]
    for m in ["satisfaccion", "ingreso_mediano", "demanda_no_atendida_mes", "utilizacion", "margen_operativo"]:
        a2 = anova2(d0, m, "arquitectura", "prop"); a2.insert(0, "complejidad", cx); a2.insert(1, "metrica", m); filas.append(a2)
        for a in "ABC":
            d = d0[d0.arquitectura == a]
            props = sorted(d.prop.unique())
            grp = [d[d.prop == p][m].astype(float).to_numpy() for p in props]
            gh = games_howell(grp, props); gh.insert(0, "arquitectura", a); gh.insert(0, "metrica", m); gh.insert(0, "complejidad", cx); ghp.append(gh)
pd.concat(filas).to_csv(os.path.join(TAB, "anova2_proporcion.csv"), index=False, encoding="utf-8-sig")
pd.concat(ghp).to_csv(os.path.join(TAB, "posthoc_games_howell_proporcion.csv"), index=False, encoding="utf-8-sig")

# ------------------------------------------------------------------ (c) sensibilidad
se = pd.read_csv(os.path.join(LIMP, "exp_sensibilidad_resumen_limpio.csv"))
filas = []; ghs = []
for par, d0 in se.groupby("parametro"):
    for a in "ABC":
        d = d0[d0.arquitectura == a]
        for m in ["satisfaccion", "ingreso_mediano", "demanda_no_atendida_mes"]:
            g = [d[d.nivel == n][m].astype(float).to_numpy() for n in ("bajo", "base", "alto")]
            allv = np.concatenate(g)
            ss_b = sum(len(x) * (x.mean() - allv.mean()) ** 2 for x in g); ss_t = ((allv - allv.mean()) ** 2).sum()
            F, p = stats.f_oneway(*g)
            filas.append(dict(parametro=par, nombre=d.nombre_parametro.iloc[0], arquitectura=a, metrica=m, F=F, p=p, eta2=ss_b / ss_t if ss_t > 0 else 0.0,
                              media_bajo=g[0].mean(), media_base=g[1].mean(), media_alto=g[2].mean()))
            gh = games_howell(g, ["bajo", "base", "alto"]); gh.insert(0, "metrica", m); gh.insert(0, "arquitectura", a); gh.insert(0, "parametro", par); ghs.append(gh)
pd.DataFrame(filas).to_csv(os.path.join(TAB, "anova_sensibilidad_eta2.csv"), index=False, encoding="utf-8-sig")
pd.concat(ghs).to_csv(os.path.join(TAB, "posthoc_games_howell_sensibilidad.csv"), index=False, encoding="utf-8-sig")
print("ANOVA y post hoc generados")
