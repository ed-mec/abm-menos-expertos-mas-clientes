# -*- coding: utf-8 -*-
"""
PAIRED INFERENCE (added in the revision)
========================================

The three rules are simulated with common random numbers: run k of A, B and C uses the same seed, hence the same
population and the same demand draws. Observations are therefore PAIRED by seed, and independent-sample procedures
(Games-Howell, Tukey, Mann-Whitney) are not the appropriate reference. This script recomputes every pairwise
comparison of the main experiment on the paired differences:

  * mean paired difference with a 95% percentile bootstrap CI (5,000 resamples of seeds);
  * Wilcoxon signed-rank test, Holm-adjusted within each complexity level;
  * for the binary joint-sustainability indicator, the exact McNemar test and a bootstrap CI of the difference in proportions;
  * bootstrap CIs (resampling seeds) for the decomposition shares reported in the article.

Outputs: 07_tablas/inference_paired_comparisons.csv, inference_sustainability_mcnemar.csv, inference_decomposition_shares.csv
Run from 05_analisis:  python 19_inferencia_emparejada.py
"""
import os

import numpy as np
import pandas as pd
from scipy.stats import wilcoxon
from statsmodels.stats.contingency_tables import mcnemar
from statsmodels.stats.multitest import multipletests

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CRUD = os.path.join(RAIZ, "04_datos", "crudos")
TAB = os.path.join(RAIZ, "07_tablas")
B = 5000
RNG = np.random.default_rng(20261013)

METRICS = [("clientes_activos", "Active customers (month 60)", 1),
           ("demanda_no_atendida_mes", "Unserved demand (%)", 100),
           ("calidad_recibida", "Quality received (0-1)", 1),
           ("satisfaccion", "Satisfaction (1-5 scale)", 4),          # differences on the 1-5 scale = 4 x model differences
           ("proveedores_activos", "Active providers", 1),
           ("utilizacion", "Capacity use (%)", 100),
           ("ingreso_mediano", "Median provider income (m.u.)", 1),
           ("prop_gana_sostenible", "Providers with sufficient income (%)", 100),
           ("tasa_sobrecarga", "Overloaded provider-months (%)", 100),
           ("salidas_subutilizacion", "Exits for lack of customers", 1),
           ("gini_ingreso", "Income Gini", 1),
           ("margen_operativo", "Operating margin (m.u.)", 1)]
PAIRS = [("A", "B"), ("A", "C"), ("B", "C")]


def sostenible(df):
    return ((df.demanda_no_atendida_mes <= 0.10) & (df.satisfaccion >= 0.65) & (df.prop_gana_sostenible >= 0.50)
            & (df.tasa_sobrecarga <= 0.25) & (df.tasa_infrautilizacion <= 0.20) & (df.margen_operativo > 0)).astype(int)


def boot_ci(d):
    idx = RNG.integers(0, len(d), size=(B, len(d)))
    m = d[idx].mean(axis=1)
    return np.percentile(m, [2.5, 97.5])


def main():
    res = pd.read_csv(os.path.join(CRUD, "exp_principal_resumen.csv"))
    res["sost"] = sostenible(res)
    filas = []
    for cx in ["baja", "alta"]:
        w = {m: res[res.complejidad == cx].pivot_table(index="semilla", columns="arquitectura", values=m) for m, _, _ in METRICS}
        for m, nombre, esc in METRICS:
            for a, b in PAIRS:
                d = (w[m][a] - w[m][b]).dropna().values * esc
                lo, hi = boot_ci(d)
                p = wilcoxon(d, zero_method="zsplit").pvalue if np.any(d != 0) else 1.0
                filas.append(dict(complexity="simple" if cx == "baja" else "complex", metric=m, label=nombre, comparison=f"{a} - {b}",
                                  n_pairs=len(d), mean_diff=d.mean(), ci95_low=lo, ci95_high=hi, wilcoxon_p=p))
    out = pd.DataFrame(filas)
    out["holm_p"] = np.nan
    for cx in out.complexity.unique():
        k = out.complexity == cx
        out.loc[k, "holm_p"] = multipletests(out.loc[k, "wilcoxon_p"], method="holm")[1]
    out["ci_excludes_zero"] = (out.ci95_low > 0) | (out.ci95_high < 0)
    out.to_csv(os.path.join(TAB, "inference_paired_comparisons.csv"), index=False)

    # joint sustainability (binary): exact McNemar and bootstrap CI of the difference in proportions
    filas = []
    for cx in ["baja", "alta"]:
        w = res[res.complejidad == cx].pivot_table(index="semilla", columns="arquitectura", values="sost")
        for a, b in PAIRS:
            x, y = w[a].values, w[b].values
            tabla = [[int(((x == 1) & (y == 1)).sum()), int(((x == 1) & (y == 0)).sum())],
                     [int(((x == 0) & (y == 1)).sum()), int(((x == 0) & (y == 0)).sum())]]
            p = mcnemar(tabla, exact=True).pvalue
            lo, hi = boot_ci((x - y).astype(float))
            filas.append(dict(complexity="simple" if cx == "baja" else "complex", comparison=f"{a} - {b}", share_first=x.mean(),
                              share_second=y.mean(), diff=x.mean() - y.mean(), ci95_low=lo, ci95_high=hi,
                              discordant_first_only=tabla[0][1], discordant_second_only=tabla[1][0], mcnemar_exact_p=p))
    pd.DataFrame(filas).to_csv(os.path.join(TAB, "inference_sustainability_mcnemar.csv"), index=False)

    # decomposition shares (equalized A vs original A vs C), complex and simple service
    fac = pd.read_csv(os.path.join(CRUD, "exp_factorial_resumen.csv"))
    cell = lambda g, s, e, u: fac[(fac.gate == g) & (fac.seleccion == s) & (fac.entren == e) & (np.isclose(fac.umbral, u))]
    filas = []
    for cx in ["baja", "alta"]:
        a0 = cell("A", "orden", "corto", 0.25); aq = cell("A", "orden", "estandar", 0.55); c = cell("C", "competencia", "estandar", 0.55)
        a0, aq, c = [x[x.complejidad == cx].set_index("semilla").sort_index() for x in (a0, aq, c)]
        for m in ["ingreso_mediano", "salidas_subutilizacion", "utilizacion", "gini_ingreso", "satisfaccion", "calidad_recibida"]:
            g0, gq = (a0[m] - c[m]).values, (aq[m] - c[m]).values
            share = gq.mean() / g0.mean()
            idx = RNG.integers(0, len(g0), size=(B, len(g0)))
            bs = gq[idx].mean(axis=1) / g0[idx].mean(axis=1)
            lo, hi = np.percentile(bs, [2.5, 97.5])
            filas.append(dict(complexity="simple" if cx == "baja" else "complex", metric=m, gap_original_A_minus_C=g0.mean(),
                              gap_equalized_A_minus_C=gq.mean(), share_remaining=share, ci95_low=lo, ci95_high=hi))
    pd.DataFrame(filas).to_csv(os.path.join(TAB, "inference_decomposition_shares.csv"), index=False)
    pd.set_option("display.width", 250)
    print(out[out.metric.isin(["satisfaccion", "ingreso_mediano", "clientes_activos", "margen_operativo", "utilizacion"])].round(3).to_string(index=False))
    print(pd.read_csv(os.path.join(TAB, "inference_sustainability_mcnemar.csv")).round(3).to_string(index=False))
    print(pd.read_csv(os.path.join(TAB, "inference_decomposition_shares.csv")).round(3).to_string(index=False))


if __name__ == "__main__":
    main()
