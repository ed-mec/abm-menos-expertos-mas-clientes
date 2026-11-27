# -*- coding: utf-8 -*-
"""
ANALYSIS OF THE FACTORIAL EXPERIMENT ON ENTRY-RULE COMPONENTS (added in the revision)
=====================================================================================

Within the model, each component of the entry rule is a controlled intervention and all configurations share the
same seeds, so the average causal effect (ACE) of a component is the mean paired difference between its levels,
averaged over the levels of the other components. This script estimates:

  1. cell means of the 24 configurations (factorial_cell_means.csv);
  2. ACEs with 95% bootstrap CIs resampling seeds (factorial_ace.csv):
       supply control  B vs A, C vs A, C vs B
       selection       competence vs order of application (all gates, and gates B and C only)
       training        standard vs short
       threshold       0.55 vs 0.25
  3. share of variation (eta²) of each component, of all interactions and of the seed block (factorial_eta2.csv);
  4. a mechanism check: how much of the variation of median income is accounted for by capacity use alone, and how
     much the supply-control component adds once capacity use is known (factorial_mechanism.csv).

Run from 05_analisis after 18_experimento_factorial.py:   python 20_analisis_factorial.py
"""
import os

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from statsmodels.stats.anova import anova_lm

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CRUD = os.path.join(RAIZ, "04_datos", "crudos")
TAB = os.path.join(RAIZ, "07_tablas")
B = 3000
RNG = np.random.default_rng(7)

OUT = [("utilizacion", "Capacity use (%)", 100), ("ingreso_mediano", "Median provider income (m.u.)", 1),
       ("salidas_subutilizacion", "Exits for lack of customers", 1), ("gini_ingreso", "Income Gini", 1),
       ("prop_gana_sostenible", "Providers with sufficient income (%)", 100), ("calidad_recibida", "Quality received (0-1)", 1),
       ("satisfaccion", "Satisfaction (1-5 scale)", 4), ("clientes_activos", "Active customers (month 60)", 1),
       ("margen_operativo", "Operating margin (m.u.)", 1), ("sostenible", "Sustainable runs (%)", 100)]
FACT = ["gate", "seleccion", "entren", "umbral"]


def sostenible(df):
    return ((df.demanda_no_atendida_mes <= 0.10) & (df.satisfaccion >= 0.65) & (df.prop_gana_sostenible >= 0.50)
            & (df.tasa_sobrecarga <= 0.25) & (df.tasa_infrautilizacion <= 0.20) & (df.margen_operativo > 0)).astype(float)


def ace(d, factor, alto, bajo, m, esc, filtro=None):
    """Mean over seeds of [mean over the other components of Y(alto) - Y(bajo)], with a seed-bootstrap CI."""
    if filtro is not None:
        d = d[filtro(d)]
    otros = [f for f in FACT if f != factor]
    w = d.pivot_table(index=["semilla"] + otros, columns=factor, values=m)
    dif = ((w[alto] - w[bajo]) * esc).groupby("semilla").mean().values
    idx = RNG.integers(0, len(dif), size=(B, len(dif)))
    lo, hi = np.percentile(dif[idx].mean(axis=1), [2.5, 97.5])
    return dif.mean(), lo, hi


def main():
    f = pd.read_csv(os.path.join(CRUD, "exp_factorial_resumen.csv"))
    f["sostenible"] = sostenible(f)
    f["umbral"] = f["umbral"].round(2).astype(str)
    serv = {"baja": "simple", "alta": "complex"}

    # 1. cell means
    cm = f.groupby(["complejidad"] + FACT)[[m for m, _, _ in OUT] + ["proveedores_activos", "tasa_acceso"]].mean().reset_index()
    cm["complejidad"] = cm["complejidad"].map(serv)
    cm.to_csv(os.path.join(TAB, "factorial_cell_means.csv"), index=False)

    # 2. average causal effects
    contr = [("Supply control: fixed core (B) vs open (A)", "gate", "B", "A", None),
             ("Supply control: demand-conditioned (C) vs open (A)", "gate", "C", "A", None),
             ("Supply control: demand-conditioned (C) vs fixed core (B)", "gate", "C", "B", None),
             ("Selection: competence vs order of application (gates B and C)", "seleccion", "competencia", "orden", lambda d: d.gate != "A"),
             ("Training: standard vs short", "entren", "estandar", "corto", None),
             ("Certification threshold: 0.55 vs 0.25", "umbral", "0.55", "0.25", None)]
    filas = []
    for cx in ["baja", "alta"]:
        d = f[f.complejidad == cx]
        for nom, fac, alto, bajo, filtro in contr:
            for m, lab, esc in OUT:
                v, lo, hi = ace(d, fac, alto, bajo, m, esc, filtro)
                filas.append(dict(complexity=serv[cx], contrast=nom, metric=m, label=lab, ace=v, ci95_low=lo, ci95_high=hi))
    acet = pd.DataFrame(filas)
    acet.to_csv(os.path.join(TAB, "factorial_ace.csv"), index=False)

    # 3. eta² by component (seed as block)
    filas = []
    for cx in ["baja", "alta"]:
        d = f[f.complejidad == cx]
        for m, lab, _ in OUT:
            dd = d[FACT + ["semilla", m]].rename(columns={m: "y"})
            fit = smf.ols("y ~ C(gate) * C(seleccion) * C(entren) * C(umbral) + C(semilla)", dd).fit()
            a = anova_lm(fit, typ=2)
            tot = a.sum_sq.sum()
            e = (a.sum_sq / tot)
            main = {t: e.get(f"C({t})", 0.0) for t in FACT}
            inter = sum(v for k, v in e.items() if ":" in k)
            filas.append(dict(complexity=serv[cx], metric=m, label=lab, eta2_supply_control=main["gate"], eta2_selection=main["seleccion"],
                              eta2_training=main["entren"], eta2_threshold=main["umbral"], eta2_interactions=inter,
                              eta2_seed=e.get("C(semilla)", 0.0), eta2_residual=e.get("Residual", 0.0)))
    pd.DataFrame(filas).to_csv(os.path.join(TAB, "factorial_eta2.csv"), index=False)

    # 4. mechanism check: income explained by capacity use, and what supply control adds
    filas = []
    for cx in ["baja", "alta"]:
        d = f[f.complejidad == cx]
        r_u = smf.ols("ingreso_mediano ~ utilizacion + I(utilizacion**2)", d).fit().rsquared
        r_g = smf.ols("ingreso_mediano ~ C(gate)", d).fit().rsquared
        r_ug = smf.ols("ingreso_mediano ~ utilizacion + I(utilizacion**2) + C(gate) * C(seleccion) * C(entren) * C(umbral)", d).fit().rsquared
        filas.append(dict(complexity=serv[cx], r2_capacity_use_only=r_u, r2_supply_control_only=r_g, r2_use_plus_all_components=r_ug,
                          added_by_components_given_use=r_ug - r_u))
    pd.DataFrame(filas).to_csv(os.path.join(TAB, "factorial_mechanism.csv"), index=False)

    pd.set_option("display.width", 250)
    for m in ["ingreso_mediano", "salidas_subutilizacion", "satisfaccion", "sostenible", "margen_operativo"]:
        print(acet[acet.metric == m].round(3).to_string(index=False))
    print(pd.read_csv(os.path.join(TAB, "factorial_eta2.csv")).round(3).to_string(index=False))
    print(pd.read_csv(os.path.join(TAB, "factorial_mechanism.csv")).round(3).to_string(index=False))


if __name__ == "__main__":
    main()
