# -*- coding: utf-8 -*-
"""
ENGLISH SUPPLEMENTARY MATERIAL
==============================

Builds 08_suplementario/supplementary_material.docx (and .md) in English:

  Part A  Model description: ODD protocol and Tables S1-S6
  Part B  Verification and reproducibility: Tables S7-S10
  Part C  Full results: Tables S11-S16
  Part D  Paired inference and variance decomposition: Tables S17-S23
  Part E  Factorial experiment on rule components: Tables S24-S26
  Part F  Robustness of the sustainability thresholds: Tables S27-S28
  Part G  Individual runs and scale equivalence: Tables S29-S32
  Part H  Supplementary figures S1-S11 (English labels, 06_figuras/en)

Satisfaction is always shown on the 1-5 scale used in the article (1 + 4 x model satisfaction).
Requires: 23_tablas_documentacion_en.py, 19_inferencia_emparejada.py, 20_analisis_factorial.py, 14_analisis_revision.py,
21_run_test_suite.py and 16_figuras_ingles.py.    Run from 05_analisis:  python 17_construir_suplemento_ingles.py
"""
import os
import re
import subprocess

import pandas as pd
from util_docx import formatear

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TAB = os.path.join(RAIZ, "07_tablas")
DOCEN = os.path.join(RAIZ, "03_documentacion", "en")
SUP = os.path.join(RAIZ, "08_suplementario")
FIGEN = os.path.join(RAIZ, "06_figuras", "en")
SERV = {"baja": "simple", "alta": "complex", "simple": "simple", "complex": "complex"}

# metric key -> (English label, group, kind)   kind: lik = 1-5 scale, pct = x100, int, d1, d2, d3, k = thousands
MET = {
    "clientes_activos": ("Active customers (month 60)", "C", "int"), "prop_atendida": ("Share of requests served (%)", "C", "pct"),
    "demanda_no_atendida_mes": ("Unserved demand in the month (%)", "C", "pct"), "espera_prom": ("Mean waiting (months)", "C", "d3"),
    "calidad_recibida": ("Quality received (0-1)", "C", "d3"), "satisfaccion": ("Satisfaction (1-5 scale)", "C", "lik"),
    "tasa_recompra": ("Repurchase rate (%)", "C", "pct"), "tasa_referencia": ("Customers referring per month (%)", "C", "pct"),
    "tasa_churn_cliente": ("Customer churn per month (%)", "C", "pct"), "tasa_cambio_prov": ("Provider switching per request (%)", "C", "pct"),
    "proveedores_activos": ("Active providers (month 60)", "P", "d1"), "clientes_por_proveedor": ("Customers per provider", "P", "d1"),
    "utilizacion": ("Capacity use (%)", "P", "pct"), "tasa_sobrecarga": ("Overloaded provider-months (%)", "P", "pct"),
    "tasa_infrautilizacion": ("Under-utilized provider-months (%)", "P", "pct"), "ingreso_medio": ("Mean provider income (m.u./month)", "P", "int"),
    "ingreso_mediano": ("Median provider income (m.u./month)", "P", "int"), "prop_gana_sostenible": ("Providers with sufficient income (%)", "P", "pct"),
    "salidas_subutilizacion": ("Exits for lack of customers", "P", "d1"), "salidas_sobrecarga": ("Exits due to overload", "P", "d1"),
    "salidas_otra": ("Exits for other causes", "P", "d1"), "antiguedad_prom": ("Mean provider tenure (months)", "P", "d1"),
    "tasa_acceso": ("Applicants who become providers (%)", "P", "pct"), "ingresos_proveedores_nuevos": ("New providers entering", "P", "d1"),
    "gini_ingreso": ("Income Gini", "P", "d3"), "top10_ingreso": ("Income share of the top 10% of providers (%)", "P", "pct"),
    "concentracion_clientes": ("Share of services delivered by the top 10% of providers (%)", "P", "pct"), "movilidad_ingreso": ("Income mobility (rank correlation)", "P", "d2"),
    "corr_comp_ingreso": ("Correlation competence–income", "P", "d2"), "corr_ingreso_mes_ing": ("Correlation month of entry–income", "P", "d2"),
    "servicios_totales": ("Total services", "O", "int"), "ingresos_plataforma": ("Platform revenue (m.u.)", "O", "int"),
    "gasto_entrenamiento": ("Training expenditure (m.u.)", "O", "int"), "gasto_referencias": ("Referral expenditure (m.u.)", "O", "int"),
    "margen_operativo": ("Cumulative operating margin (m.u.)", "O", "int"), "crecimiento_clientes": ("Customer growth (final/initial)", "O", "d2"),
    "tasa_reemplazo": ("Provider replacement rate", "O", "d2"), "estabilidad_prov": ("Instability of provider numbers (CV)", "O", "d2"),
    "prop_crec_por_referencias": ("Growth due to referrals (%)", "O", "pct"), "costo_por_referido": ("Cost per referred customer (m.u.)", "O", "d1"),
    "demanda_insatisfecha": ("Unmet demand over the run (%)", "O", "pct"), "sostenible_conjunto": ("Runs meeting the six criteria (%)", "O", "pct"),
    "estabilidad": ("Instability of provider numbers (CV)", "O", "d2"),
}
PARAMS = {"nivel_demanda": "Demand level", "tasa_organica": "Organic customer growth rate", "cap_media": "Mean provider capacity",
          "mult_lam": "Learning effect (multiplier)", "mult_kappa": "Overload penalty (multiplier)", "efect_entren": "Training effectiveness",
          "umbral_comp": "Competence threshold (B and C)", "umbral_demanda_C": "Unserved-demand threshold for opening positions (C)",
          "prob_ref": "Referral probability", "interes": "Interest in becoming a provider (additional)", "rep_nuevo": "Initial reputation of new providers (additional)"}
LEVEL = {"bajo": "low", "base": "base", "alto": "high"}


def val(v, kind, diff=False):
    if pd.isna(v):
        return ""
    if kind == "lik":
        v = 4 * v if diff else 1 + 4 * v
        return f"{v:+.2f}" if diff else f"{v:.2f}"
    if kind == "pct":
        return f"{100 * v:+.1f}" if diff else f"{100 * v:.1f}"
    dec = {"int": 0, "d1": 1, "d2": 2, "d3": 3, "k": 1}[kind]
    return f"{v:+,.{dec}f}" if diff else f"{v:,.{dec}f}"


def md(df):
    return df.fillna("").astype(str).to_markdown(index=False, disable_numparse=True)


def table(n, caption, df):
    return f"**Table S{n}.** {caption}\n\n{md(df)}\n\n"


def csv(path):
    return pd.read_csv(path, encoding="utf-8-sig")


def full_results(group):
    d = csv(os.path.join(TAB, "descriptivos_principal_completo.csv"))
    rows = []
    for k, (lab, g, kind) in MET.items():
        if g != group or k not in set(d.metrica):
            continue
        for cx in ["baja", "alta"]:
            row = [lab, SERV[cx]]
            for a in "ABC":
                r = d[(d.metrica == k) & (d.complejidad == cx) & (d.arquitectura == a)].iloc[0]
                row.append(f"{val(r.media, kind)} ({val(r.p5, kind)}–{val(r.p95, kind)})")
            rows.append(row)
    return pd.DataFrame(rows, columns=["Indicator", "Service", "A. Universal", "B. Fixed core", "C. Conditioned"])


def main():
    parts = ['---\ntitle: "Supplementary material"\nsubtitle: "Fewer experts, more customers: an agent-based model of sustainable network organizations"\nlang: en-US\n---\n']
    parts.append("""This file contains the details that do not fit in the article: the full model description (ODD protocol and dictionaries), verification and reproducibility checks, full results, paired inference, the factorial experiment on rule components, robustness analyses, individual runs and supplementary figures. All results come from the Python implementation (`02_modelo/modelo_abm.py`) with the seeds stated in the article (1000–1099 for the main and factorial experiments, 2000–2039 for the provider-share experiment and 3000–3019 for the sensitivity analysis). Parameters are model assumptions, not values calibrated with empirical data. Satisfaction is shown on the 1–5 scale used in the article (1 + 4 × model satisfaction); differences in satisfaction are therefore four times the differences on the model's 0–1 scale. Monetary amounts are in model monetary units (m.u.).

| Part | Content |
|:--|:--|
| A | Model description: ODD protocol and Tables S1–S6 |
| B | Verification and reproducibility: Tables S7–S10 |
| C | Full results of the main, provider-share and sensitivity experiments: Tables S11–S16 |
| D | Paired inference and variance decomposition: Tables S17–S23 |
| E | Factorial experiment on the components of the entry rule: Tables S24–S26 |
| F | Robustness of the sustainability thresholds: Tables S27–S28 |
| G | Individual runs and scale equivalence: Tables S29–S32 |
| H | Supplementary figures S1–S11 |

""")
    # ---------------- Part A
    odd = open(os.path.join(DOCEN, "ODD_protocol.md"), encoding="utf-8").read()
    odd = re.sub(r"^# .*\n", "", odd, count=1)
    odd = re.sub(r"^(#+) ", lambda m: "#" + m.group(1) + " ", odd, flags=re.M)
    parts.append("# Part A. Model description\n\n## A.1 ODD protocol\n\n" + odd + "\n\n## A.2 Descriptive tables\n\n")
    parts.append(table(1, "Roles in the model: operational definition, entry, exit and main variables.", csv(os.path.join(DOCEN, "roles.csv"))))
    parts.append(table(2, "Agents, state variables and behavioral rules.", csv(os.path.join(DOCEN, "agents.csv"))))
    parts.append(table(3, "Parameter dictionary. All parameters are model assumptions; \"values tested\" lists the levels used in the sensitivity analysis or the experiments.", csv(os.path.join(DOCEN, "parameter_dictionary.csv"))))
    parts.append(table(4, "Role transition rules.", csv(os.path.join(DOCEN, "role_transitions.csv"))))
    parts.append(table(5, "Components of the entry rule, their model parameters and their levels in the factorial experiment.", csv(os.path.join(DOCEN, "entry_rule_components.csv"))))
    parts.append(table(6, "Operational and economic sustainability criteria, fixed in advance and evaluated over months 49–60. Because C3 requires a utilization of at least about 75% and C4 limits overload, the joint criterion can only be met within a narrow utilization band.", csv(os.path.join(DOCEN, "sustainability_criteria.csv"))))

    # ---------------- Part B
    parts.append("# Part B. Verification and reproducibility\n\nVerification checks that the code implements what is described; it does not validate the model against empirical data. Tests 1–12 were planned in advance; R1 and R2 were added after reviewing the first experimental results and led to corrections, after which every experiment was rerun. The complete battery and the reproduction checks are executed with a single command (`python 21_run_test_suite.py`), which writes `03_documentacion/en/TEST_REPORT.md`.\n\n")
    parts.append(table(7, "Verification log (12 planned tests and 2 added tests).", csv(os.path.join(DOCEN, "verification_log.csv"))))
    parts.append(table(8, "Extreme-condition tests.", csv(os.path.join(DOCEN, "extreme_conditions.csv"))))
    parts.append(table(9, "Qualitative pattern checks.", csv(os.path.join(DOCEN, "qualitative_patterns.csv"))))
    tr = csv(os.path.join(DOCEN, "test_results.csv"))
    tr["passed"] = tr["passed"].map({True: "Pass", False: "Fail"})
    tr.columns = ["Block", "Check", "Result", "Detail"]
    parts.append(table(10, "Results of the full test suite (latest execution; date, platform and package versions in TEST_REPORT.md).", tr))

    # ---------------- Part C
    parts.append("# Part C. Full results\n\nMain experiment: mean (5th–95th percentile) over 100 runs per cell.\n\n")
    parts.append(table(11, "Customer indicators, main experiment.", full_results("C")))
    parts.append(table(12, "Provider indicators, main experiment.", full_results("P")))
    parts.append(table(13, "Organization indicators, main experiment.", full_results("O")))
    dd = csv(os.path.join(TAB, "diferencia_de_diferencias_complejidad.csv"))
    rows = []
    for _, r in dd.iterrows():
        lab, _, kind = MET[r.metrica]
        rows.append([lab, r.comparacion.replace(" - ", " − "), val(r.dif_alta, kind, True), val(r.dif_baja, kind, True), val(r.dif_de_difs, kind, True),
                     f"{val(r.ic95_inf, kind, True)} to {val(r.ic95_sup, kind, True)}"])
    parts.append(table(14, "Effect of complexity: differences between rules at each complexity level and difference in differences (complex − simple), with 95% bootstrap CI over paired seeds.",
                       pd.DataFrame(rows, columns=["Indicator", "Comparison", "Complex", "Simple", "Difference in differences", "95% CI"])))
    pdx = csv(os.path.join(TAB, "proporcion_descriptivos.csv"))
    zon = csv(os.path.join(TAB, "proporcion_zonas.csv"))
    keys = ["satisfaccion", "demanda_no_atendida_mes", "utilizacion", "ingreso_mediano", "gini_ingreso", "sostenible_conjunto"]
    rows = []
    for cx in ["baja", "alta"]:
        for a in "ABC":
            for pr in sorted(pdx.prop_inicial.unique()):
                s = pdx[(pdx.complejidad == cx) & (pdx.arquitectura == a) & (pdx.prop_inicial == pr)].set_index("metrica")["media"]
                z = zon[(zon.complejidad == cx) & (zon.arquitectura == a) & (zon.prop_inicial == pr)].iloc[0]
                rows.append([SERV[cx], a, f"{100 * pr:.0f}%"] + [val(s[k], MET[k][2]) for k in keys] +
                            [f"{100 * z['Subutilización']:.0f} / {100 * z['Equilibrio']:.0f} / {100 * z['Sobrecarga']:.0f}"])
    parts.append(table(15, "Provider-share experiment: mean of 40 runs per cell and share of runs by operating zone (lack of customers / balance / overload, %).",
                       pd.DataFrame(rows, columns=["Service", "Rule", "Initial share", "Satisfaction (1-5)", "Unserved demand (%)", "Capacity use (%)",
                                                   "Median income", "Income Gini", "Sustainable runs (%)", "Zones (%)"])))
    sd = csv(os.path.join(TAB, "sensibilidad_diferencias.csv"))
    sd = sd[sd.metrica.isin(["satisfaccion", "ingreso_mediano", "sostenible_conjunto"])]
    rows = []
    for _, r in sd.sort_values(["parametro", "metrica", "comparacion", "valor"]).iterrows():
        kind = MET[r.metrica][2]
        rows.append([PARAMS[r.parametro], LEVEL[r.nivel], f"{r.valor:g}", MET[r.metrica][0], r.comparacion.replace(" - ", " − "),
                     f"{val(r.dif_media, kind, True)} [{val(r.ic95_inf, kind, True)}, {val(r.ic95_sup, kind, True)}]"])
    parts.append(table(16, "Sensitivity analysis (complex service; 20 runs per level): mean paired differences between rules with 95% bootstrap CI.",
                       pd.DataFrame(rows, columns=["Parameter", "Level", "Value", "Indicator", "Comparison", "Difference [95% CI]"])))

    # ---------------- Part D
    parts.append("# Part D. Paired inference and variance decomposition\n\nAll configurations share seeds (common random numbers), so comparisons use paired differences by seed. η² is the share of total variation attributable to a factor in the designed experiment; it depends on the ranges and levels chosen and is not a population quantity.\n\n")
    pc = csv(os.path.join(TAB, "inference_paired_comparisons.csv"))
    rows = []
    for _, r in pc.iterrows():
        k = r.metric
        dec = 2 if k == "satisfaccion" else (3 if k in ("calidad_recibida", "gini_ingreso") else 1)
        f = lambda v: f"{v:+,.{dec}f}"
        rows.append([r.complexity, r.label, r.comparison.replace(" - ", " − "), f(r.mean_diff), f"{f(r.ci95_low)} to {f(r.ci95_high)}",
                     f"{r.wilcoxon_p:.3g}", f"{r.holm_p:.3g}"])
    parts.append(table(17, "Paired comparisons between rules, main experiment (100 pairs per comparison): mean paired difference, 95% bootstrap CI (5,000 resamples of seeds), Wilcoxon signed-rank p-value and Holm-adjusted p-value within each complexity level.",
                       pd.DataFrame(rows, columns=["Service", "Indicator", "Comparison", "Mean difference", "95% CI", "Wilcoxon p", "Holm p"])))
    mc = csv(os.path.join(TAB, "inference_sustainability_mcnemar.csv"))
    rows = [[r.complexity, r.comparison.replace(" - ", " − "), f"{100 * r.share_first:.0f}", f"{100 * r.share_second:.0f}", f"{100 * r['diff']:+.0f}",
             f"{100 * r.ci95_low:+.0f} to {100 * r.ci95_high:+.0f}", f"{r.discordant_first_only} / {r.discordant_second_only}", f"{r.mcnemar_exact_p:.3g}"] for _, r in mc.iterrows()]
    parts.append(table(18, "Joint sustainability (runs meeting the six criteria): paired comparison with the exact McNemar test and a bootstrap CI of the difference in percentage points.",
                       pd.DataFrame(rows, columns=["Service", "Comparison", "First rule (%)", "Second rule (%)", "Difference (points)", "95% CI", "Discordant pairs (first only / second only)", "McNemar exact p"])))
    ab = csv(os.path.join(TAB, "revision_anova_bloques.csv"))
    rows = [[MET[r.metrica][0], *(f"{100 * r[c]:.1f}" for c in ["eta2_regla_sin_bloque", "eta2_complejidad_sin_bloque", "eta2_interaccion_sin_bloque",
                                                                 "eta2_semilla", "eta2_residuo_sin_bloque", "eta2_residuo_con_bloque", "eta2parcial_regla_con_bloque"]),
             f"{r.corr_AB_alta:.2f} / {r.corr_AC_alta:.2f} / {r.corr_BC_alta:.2f}"] for _, r in ab.iterrows()]
    parts.append(table(19, "Two-way ANOVA (rule × complexity, 600 runs) without and with the seed as a block (%). In a balanced design the η² of the factors do not change; the block absorbs part of the residual. The last column gives the correlation between rules within the same seed (complex service).",
                       pd.DataFrame(rows, columns=["Indicator", "η² rule", "η² complexity", "η² interaction", "η² seed (block)", "Residual without block", "Residual with block",
                                                   "Partial η² rule (with block)", "r(A,B) / r(A,C) / r(B,C)"])))
    bo = csv(os.path.join(TAB, "revision_bootstrap_eta2.csv"))
    rows = [[MET[r.metrica][0], f"{100 * r.eta2_regla_IC95_inf:.1f} to {100 * r.eta2_regla_IC95_sup:.1f}"] for _, r in bo.iterrows()]
    parts.append(table(20, "95% bootstrap interval of the η² of the rule (%), resampling whole seeds (1,000 resamples).", pd.DataFrame(rows, columns=["Indicator", "95% interval of η² (rule)"])))
    st = csv(os.path.join(TAB, "revision_estabilidad_eta2.csv"))
    rows = [[{"sensibilidad": "Sensitivity", "proporcion": "Provider share"}[r.experimento], MET[r.metrica][0], int(r["count"]),
             *(f"{100 * r[c]:.0f}" for c in ["min", "10%", "50%", "90%", "max"])] for _, r in st.iterrows()]
    parts.append(table(21, "Stability of the η² of the rule (%) across configurations: 33 of the sensitivity experiment (parameter × level) and 12 of the provider-share experiment (complexity × share).",
                       pd.DataFrame(rows, columns=["Experiment", "Indicator", "Configurations", "Minimum", "P10", "Median", "P90", "Maximum"])))
    ap = csv(os.path.join(TAB, "anova2_proporcion.csv"))
    rows = []
    for (cx, m), g in ap.groupby(["complejidad", "metrica"]):
        e = g.set_index("termino")["eta2"]
        rows.append([SERV[cx], MET[m][0], f"{100 * e['arquitectura']:.1f}", f"{100 * e['prop']:.1f}", f"{100 * e['arquitectura:prop']:.1f}", f"{100 * e['Residual']:.1f}"])
    parts.append(table(22, "Two-way ANOVA (rule × initial provider share) in the provider-share experiment: η² (%).",
                       pd.DataFrame(rows, columns=["Service", "Indicator", "Rule", "Initial share", "Interaction", "Residual"])))
    se = csv(os.path.join(TAB, "anova_sensibilidad_eta2.csv"))
    rows = []
    for par, g in se.groupby("parametro", sort=False):
        row = [PARAMS[par]]
        for m in ["satisfaccion", "ingreso_mediano"]:
            for a in "ABC":
                x = g[(g.metrica == m) & (g.arquitectura == a)]
                row.append(f"{100 * x.eta2.iloc[0]:.0f}" if len(x) else "")
        rows.append(row)
    parts.append(table(23, "Sensitivity analysis: share of variation (η², %) explained by each parameter across its three levels (one-way ANOVA), by rule.",
                       pd.DataFrame(rows, columns=["Parameter", "Satisfaction A", "Satisfaction B", "Satisfaction C", "Median income A", "Median income B", "Median income C"])))

    # ---------------- Part E
    parts.append("# Part E. Factorial experiment on the components of the entry rule\n\nSupply control (A open, B fixed core, C demand-conditioned) × selection (order of application, competence) × training (short, standard) × certification threshold (0.25, 0.55) × two complexity levels × 100 runs (seeds 1000–1099): 4,800 runs (`18_experimento_factorial.py`, `20_analisis_factorial.py`). Under open supply control every candidate is admitted, so selection has no effect there by design.\n\n")
    cm = csv(os.path.join(TAB, "factorial_cell_means.csv"))
    rows = [[r.complejidad, r.gate, {"orden": "order", "competencia": "competence"}[r.seleccion], {"corto": "short", "estandar": "standard"}[r.entren], f"{r.umbral:.2f}",
             f"{r.proveedores_activos:.1f}", f"{100 * r.utilizacion:.0f}", f"{r.ingreso_mediano:.0f}", f"{r.salidas_subutilizacion:.1f}", f"{r.gini_ingreso:.2f}",
             f"{1 + 4 * r.satisfaccion:.2f}", f"{r.clientes_activos:.0f}", f"{r.margen_operativo / 1000:.1f}", f"{100 * r.sostenible:.0f}", f"{100 * r.tasa_acceso:.0f}"]
            for _, r in cm.iterrows()]
    parts.append(table(24, "Mean outcomes of the 24 configurations at each complexity level (100 runs each). Configurations (A, order, short, 0.25), (B, competence, standard, 0.55) and (C, competence, standard, 0.55) are rules A, B and C.",
                       pd.DataFrame(rows, columns=["Service", "Supply control", "Selection", "Training", "Threshold", "Providers", "Capacity use (%)", "Median income",
                                                   "Exits (lack of customers)", "Gini", "Satisfaction (1-5)", "Customers", "Margin (thousand m.u.)", "Sustainable (%)", "Applicants admitted (%)"])))
    fe = csv(os.path.join(TAB, "factorial_eta2.csv"))
    rows = [[r.complexity, r.label, *(f"{100 * r[c]:.1f}" for c in ["eta2_supply_control", "eta2_selection", "eta2_training", "eta2_threshold", "eta2_interactions", "eta2_seed", "eta2_residual"])]
            for _, r in fe.iterrows()]
    parts.append(table(25, "Share of variation (η², %) of each component, of all their interactions and of the seed block (ANOVA with the seed as a block, 2,400 runs per complexity level).",
                       pd.DataFrame(rows, columns=["Service", "Indicator", "Supply control", "Selection", "Training", "Threshold", "Interactions", "Seed", "Residual"])))
    ac = csv(os.path.join(TAB, "factorial_ace.csv"))
    rows = []
    for _, r in ac.iterrows():
        dec = 2 if r.metric in ("satisfaccion", "calidad_recibida") else (3 if r.metric == "gini_ingreso" else (0 if r.metric in ("ingreso_mediano", "margen_operativo", "clientes_activos") else 1))
        f = lambda v: f"{v:+,.{dec}f}"
        rows.append([r.complexity, r.contrast, r.label, f(r.ace), f"{f(r.ci95_low)} to {f(r.ci95_high)}"])
    mech = csv(os.path.join(TAB, "factorial_mechanism.csv"))
    note = " ".join(f"{r.complexity.capitalize()} service: capacity use alone accounts for {100 * r.r2_capacity_use_only:.1f}% of the variation in median income; supply control alone for {100 * r.r2_supply_control_only:.1f}%; all components add {100 * r.added_by_components_given_use:.1f} points once capacity use is known."
                    for _, r in mech.iterrows())
    parts.append(table(26, "Average causal effect of each component within the model: mean paired difference over seeds and over the levels of the other components, with 95% bootstrap CI (3,000 resamples of seeds). Satisfaction differences on the 1–5 scale; sustainable runs in percentage points. Mechanism check: " + note,
                       pd.DataFrame(rows, columns=["Service", "Contrast", "Indicator", "Average causal effect", "95% CI"])))

    # ---------------- Part F
    parts.append("# Part F. Robustness of the sustainability thresholds\n\nThe five adjustable thresholds (C1 to C5) were set to a looser value, the reference value and a stricter value: C1 unserved demand ≤ 5, 10 or 15%; C2 satisfaction ≥ 3.4, 3.6 or 3.8 on the 1–5 scale (0.60, 0.65, 0.70); C3 at least 40, 50 or 60% of providers with sufficient income; C4 at most 15, 25 or 35% of overloaded provider-months; C5 at most 10, 20 or 30% of under-utilized provider-months; 3⁵ = 243 combinations, main experiment.\n\n")
    ru = csv(os.path.join(TAB, "revision_robustez_umbrales_resumen.csv"))
    rows = [[SERV[r.complejidad], int(r.combinaciones), f"{100 * r.C_mayor_o_igual_que_A:.0f}", f"{100 * r.C_mayor_o_igual_que_B:.0f}", f"{100 * r.C_estrictamente_mayor_que_B:.0f}",
             f"{100 * r.A_min:.0f}–{100 * r.A_max:.0f}", f"{100 * r.B_min:.0f}–{100 * r.B_max:.0f}", f"{100 * r.C_min:.0f}–{100 * r.C_max:.0f}"] for _, r in ru.iterrows()]
    parts.append(table(27, "Share of the 243 threshold combinations in which C has at least as many (or more) sustainable runs than A and B, and range of the share of sustainable runs (%) by rule.",
                       pd.DataFrame(rows, columns=["Service", "Combinations", "C ≥ A (%)", "C ≥ B (%)", "C > B (%)", "A range (%)", "B range (%)", "C range (%)"])))
    uno = csv(os.path.join(TAB, "revision_umbrales_uno_a_uno.csv"))
    names = {"c1": "C1 unserved demand ≤", "c2": "C2 satisfaction (model scale) ≥", "c3": "C3 providers with sufficient income ≥", "c4": "C4 overloaded provider-months ≤", "c5": "C5 under-utilized provider-months ≤"}
    rows = [[names[r.umbral], f"{r.valor:.2f}", *(f"{100 * r[f'{a}_{cx}']:.0f}" for cx in ["baja", "alta"] for a in "ABC")] for _, r in uno.iterrows()]
    parts.append(table(28, "Share of sustainable runs (%) when a single threshold is moved and the others keep their reference value.",
                       pd.DataFrame(rows, columns=["Threshold", "Value", "A simple", "B simple", "C simple", "A complex", "B complex", "C complex"])))

    # ---------------- Part G
    parts.append("# Part G. Individual runs and scale equivalence\n\nThe first run of each experiment is compared with the mean of all runs of the same scenario (`12_demo_simulacion.py`). \"Run\" is the value of that simulation and \"mean\" the average of the scenario.\n\n")
    ind = {"Clientes activos (mes 60)": "Active customers (month 60)", "Proveedores activos (mes 60)": "Active providers (month 60)",
           "Uso de la capacidad de los proveedores (%)": "Capacity use (%)", "Demanda no atendida (%)": "Unserved demand (%)",
           "Satisfacción del cliente (escala 1 a 5)": "Satisfaction (1–5 scale)", "Ingreso mediano del proveedor (u.m. por mes)": "Median provider income (m.u./month)",
           "Proveedores que salen por falta de clientes (en 60 meses)": "Exits for lack of customers (60 months)", "Margen operativo acumulado (u.m.)": "Cumulative operating margin (m.u.)"}
    low = {k.split(" (")[0].lower(): v.split(" (")[0].lower() for k, v in ind.items()}

    def nota(txt):
        m = re.match(r"En (\d+) de (\d+) comparaciones .*? de las (\d+) simulaciones del mismo escenario\)\.(?: Quedan fuera: (.*)\.)?", txt.strip())
        s = f"In {m.group(1)} of {m.group(2)} comparisons the run lies within the usual range (5th to 95th percentile of the {m.group(3)} runs of the same scenario)."
        if m.group(4):
            items = []
            for it in m.group(4).split("; "):
                a, rest = it.split(": ", 1)
                nm, d = re.match(r"(.*) \((por debajo|por encima)\)", rest).groups()
                items.append(f"{a}: {low.get(nm, nm)} ({'below' if d == 'por debajo' else 'above'})")
            s += " Outside the range: " + "; ".join(items) + "."
        return s

    for n, (name, cap) in zip((29, 30, 31), [("principal", "Main experiment, seed 1000, complex service, versus the mean of 100 runs."),
                                             ("proporcion", "Provider-share experiment, seed 2000, 5% initial providers, complex service, versus the mean of 40 runs."),
                                             ("sensibilidad", "Sensitivity experiment, seed 3000, capacity of 12 services per month, complex service, versus the mean of 20 runs.")]):
        c = pd.read_csv(os.path.join(TAB, f"caso_{name}.csv"), encoding="utf-8-sig", dtype=str)
        c["Indicador"] = c["Indicador"].map(ind)
        for col in c.columns[1:]:
            c[col] = c[col].map(lambda v: re.sub(r"(\d) (\d{3})", r"\1,\2", v.replace(",", ".")))
        c.columns = ["Indicator"] + [x.replace("caso", "run").replace("prom.", "mean") for x in c.columns[1:]]
        parts.append(table(n, cap + " " + nota(open(os.path.join(TAB, f"caso_{name}_nota.txt"), encoding="utf-8").read()), c))
    lik = pd.DataFrame([["0.00", "1.0", "Not satisfied at all"], ["0.30", "2.2", "Example"], ["0.50", "3.0", "Minimum satisfaction for referring"],
                        ["0.55", "3.2", "Below this value the churn risk rises"], ["0.60", "3.4", "Initial satisfaction of every customer"],
                        ["0.65", "3.6", "Minimum of criterion C2"], ["1.00", "5.0", "Fully satisfied"]],
                       columns=["Model satisfaction (0–1)", "1–5 scale (1 + 4 × S)", "Meaning in the model"])
    parts.append(table(32, "Equivalence between model satisfaction and the 1–5 scale.", lik))

    # ---------------- Part H
    parts.append("# Part H. Supplementary figures\n\n")
    figs = [("figura_S1_series_adicionales", "Figure S1. Additional monthly series: overloaded providers, mean waiting and operating margin."),
            ("figura_S2_ingresos_y_salidas_por_mes", "Figure S2. Provider entries and exits per month."),
            ("figura_S3_sensibilidad_rango", "Figure S3. Range of response in the sensitivity analysis (satisfaction and share of sustainable runs)."),
            ("figura_S4_proporcion_y_sostenibilidad_complejidad_baja", "Figure S4. Indicators versus the initial share of providers, simple service."),
            ("figura_S5_eta2_sensibilidad", "Figure S5. Share of variation (η²) explained by each parameter in the sensitivity analysis."),
            ("figura_02_comparacion_arquitecturas", "Figure S6. Comparison of the three entry rules."),
            ("figura_03_flujo_mensual", "Figure S7. Order of events in each month (identical under all rules)."),
            ("figura_06_espera_y_demanda_no_atendida", "Figure S8. Mean waiting and unserved demand in the month (months 49 to 60)."),
            ("figura_07_calidad_y_satisfaccion", "Figure S9. Quality received and customer satisfaction per month (1–5 scale)."),
            ("figura_10_proporcion_y_sostenibilidad", "Figure S10. Indicators versus the initial share of providers, complex service (mean ± 95% CI)."),
            ("figura_12_desempeno_por_complejidad", "Figure S11. Performance by rule and complexity level (mean and 95% CI).")]
    for f, c in figs:
        parts.append(f"![{c}](../06_figuras/en/{f}.png){{width=100%}}\n\n")

    txt = "\n".join(parts)
    open(os.path.join(SUP, "supplementary_material.md"), "w", encoding="utf-8").write(txt)
    subprocess.run(["pandoc", "supplementary_material.md", "-o", "supplementary_material.docx", "--from", "markdown+pipe_tables+yaml_metadata_block",
                    "--resource-path", SUP], cwd=SUP, check=True)
    formatear(os.path.join(SUP, "supplementary_material.docx"), horizontal=True)
    print("supplementary_material.docx written")


if __name__ == "__main__":
    main()
