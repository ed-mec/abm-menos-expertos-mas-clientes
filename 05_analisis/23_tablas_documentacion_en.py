# -*- coding: utf-8 -*-
"""
ENGLISH DOCUMENTATION TABLES
============================

Writes the English versions of the model documentation tables to 03_documentacion/en/:
roles, agents, parameter dictionary, role transitions, entry-rule components, sustainability criteria,
verification log, extreme conditions and qualitative patterns (Tables S1 to S9 of the supplementary material).
The observed values of the verification tables are taken from the latest run of 01_verificacion.py and translated.

Run from 05_analisis:  python 23_tablas_documentacion_en.py
"""
import os
import re

import pandas as pd

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DOC = os.path.join(RAIZ, "03_documentacion")
OUT = os.path.join(DOC, "en")
CRUD = os.path.join(RAIZ, "04_datos", "crudos")


def save(name, rows, cols):
    pd.DataFrame(rows, columns=cols).to_csv(os.path.join(OUT, name), index=False, encoding="utf-8")


ROLES = [
    ["Customer", "Person who has adopted the service, generates needs and buys; can evaluate, switch provider and churn.",
     "Organic or referral-based adoption (potential → customer); reactivation after inactivity.", "Churn due to dissatisfaction (→ inactive); becoming an apprentice.",
     "Need frequency, willingness to pay, waiting tolerance, satisfaction, current provider"],
    ["Referrer", "Satisfied customer who recommended the service to potential customers in the last 3 months; keeps consuming and is not automatically turned into a provider.",
     "Customer who makes a referral (probability increasing with satisfaction).", "Stops referring for 3 months (→ customer).", "Referral probability, month of last referral"],
    ["Apprentice", "Interested and accepted customer undergoing training and waiting for certification and admission; keeps consuming while in training.",
     "Application by an interested customer or referrer and acceptance according to the entry rule.", "Passes and becomes a provider; fails or waits too long (→ customer); churns (→ inactive).",
     "Initial competence, training length, certified competence, status (training / certified and waiting)"],
    ["Expert provider", "Agent with certified (or initial, for the core) competence and limited monthly capacity who delivers the service, accumulates experience and reputation and earns income; stops generating demand as a customer.",
     "Certification passed and admission according to the entry rule.", "Exit due to under-utilization, overload or other causes (→ inactive).",
     "Competence, experience, capacity, workload, utilization, effective quality, reputation, income, overload and under-utilization streaks"],
]
AGENTS = [
    ["Person (potential customer)", "Role, need frequency, willingness to pay, waiting tolerance (0–2 months), initial competence, interest in becoming a provider, potential capacity",
     "Chooses a provider by utility (reputation, availability, expected waiting, continuity); buys with a probability increasing with satisfaction; updates satisfaction; churns with a risk increasing with dissatisfaction; refers with a probability increasing with satisfaction; may apply to become a provider"],
    ["Expert provider", "Competence, experience, capacity, workload, utilization, effective quality, reputation, income, overload and under-utilization streaks, exit cause",
     "Serves up to capacity (oldest request first); quality = competence + standardization + learning − overload penalty; updates reputation; exits due to under-utilization, overload or other causes"],
    ["Apprentice", "Start month, training length, certified competence, status", "Completes training, is certified (competence + noise ≥ threshold) and waits for admission according to the entry rule"],
    ["Platform (organization)", "Fee revenue, training expenditure, referral expenditure, margin", "Applies the entry rule; does not change prices or assign customers"],
]
TRANSITIONS = [
    ["Potential → customer", "Organic adoption (monthly probability) or converted referral", "All", "organic adoption / referral"],
    ["Customer → referrer", "Makes a referral (probability increasing with satisfaction > 0.5)", "All", "recommends"],
    ["Referrer → customer", "3 months without referring", "All", "stops referring"],
    ["Customer/referrer → apprentice", "Interested, applies and is accepted according to the supply-control and selection components (Table S5)", "A, B, C (different rule)", "accepted into training"],
    ["Apprentice → expert provider", "Training completed and certification passed; admission according to the supply-control component", "A, B, C (different rule)", "meets admission conditions"],
    ["Apprentice → customer", "Fails certification, or waits more than 6 months without admission (does not apply again)", "A, B, C", "failed certification / excessive wait"],
    ["Expert provider → inactive", "Exit due to under-utilization, overload or other causes (probabilities depending on the income gap and streaks)", "A, B, C (same rule)", "under-utilization / overload / other"],
    ["Customer/referrer/apprentice → inactive", "Customer churn due to dissatisfaction or after an abandoned request", "All", "dissatisfaction / abandonment"],
    ["Inactive → potential", "Reactivation of inactive customers (former providers are not reactivated)", "All", "reactivation"],
]
COMPONENTS = [
    ["Supply control", "gate", "A: open (all candidates accepted and admitted); B: fixed core (places only below K0); C: demand-conditioned (use ≥ 0.80, unserved demand ≥ 0.05, margin ≥ 0, 3-month means; ≤ 3 places per month)", "A / B / C", "A, B, C"],
    ["Candidate selection", "seleccion", "orden: order of application; competencia: highest initial competence first (no effect under open supply control)", "orden / competencia / competencia", "orden, competencia"],
    ["Training length", "entren", "corto: 35% of the standard length; estandar: 3 months (simple) or 8 months (complex)", "corto / estandar / estandar", "corto, estandar"],
    ["Certification threshold", "umbral", "Minimum certified competence (plus U(−0.05, 0.05) noise)", "0.25 / 0.55 / 0.55", "0.25, 0.55"],
]
CRITERIA = [
    ["Customers", "C1 Demand served", "Unserved demand in the month ≤ 10%", "90% service level; above it, the network enters the overload zone of the provider-share experiment"],
    ["Customers", "C2 Satisfaction", "Mean satisfaction ≥ 0.65 (3.6 on the 1–5 scale)", "Above the level at which churn risk rises (0.55 = 3.2) and above initial satisfaction (0.60 = 3.4)"],
    ["Providers", "C3 Sufficient income", "≥ 50% of providers with mean monthly income ≥ 480 m.u. (6 services)", "1.5 times the income below which the exit probability rises (320 m.u.); required of the typical provider"],
    ["Providers", "C4 No chronic overload", "≤ 25% of provider-months with load > 1", "Occasional overload (1 month in 4) is tolerated, sustained overload is not"],
    ["Providers", "C5 No chronic lack of customers", "≤ 20% of provider-months with utilization < 0.35", "0.35 is the utilization below which the model accumulates exit pressure"],
    ["Organization", "C6 Positive margin", "Cumulative operating margin > 0", "The organization covers training and referral rewards"],
]

# parameter dictionary: Spanish source + English descriptions
PARAM_EN = {
    "N": ("Population of people (potential or active customers)", "people", "Project guide (recommended initial conditions)"),
    "T": ("Simulation horizon", "months", "Project guide (recommended horizon)"),
    "K0": ("Initial expert providers (and target size of the fixed core)", "providers", "Project guide (5–25 depending on scenario); 12 as reference value (2.4% of N); swept in the provider-share experiment"),
    "MAXINIT": ("Maximum number of initial providers supported", "providers", "Technical (30% of N)"),
    "frac_clientes_iniciales": ("Share of the population that starts as customers", "share", "Model assumption"),
    "nivel_demanda": ("Multiplier of need frequency", "ratio", "Model assumption; sensitivity"),
    "necesidad_media": ("Mean monthly probability of need per customer (bounded Beta, sd 0.19)", "prob./month", "Model assumption"),
    "necesidad_conc": ("Concentration of the need-frequency distribution (documentation only)", "—", "Model assumption"),
    "tasa_organica": ("Monthly organic adoption of potential customers", "prob./month", "Model assumption; sensitivity (customer growth)"),
    "cap_media": ("Mean monthly capacity per provider (uniform ± cap_rango)", "services/month", "Model assumption; sensitivity"),
    "cap_rango": ("Half-range of capacity", "services/month", "Model assumption"),
    "precio": ("Price per service", "monetary units", "Model assumption (scale)"),
    "tarifa": ("Share of the price kept by the platform", "share", "Model assumption"),
    "ingreso_min": ("Minimum monthly income expected by a provider", "m.u./month", "Model assumption"),
    "ingreso_sost": ("Monthly income regarded as sufficient", "m.u./month", "Model assumption"),
    "costo_entren_mes": ("Training cost per apprentice-month (paid by the platform)", "m.u.", "Model assumption"),
    "recompensa_ref": ("Reward per converted referral", "m.u.", "Model assumption"),
    "prob_ref": ("Monthly referral probability at maximum satisfaction", "prob./month", "Model assumption; sensitivity"),
    "conv_ref": ("Probability that a referred person adopts the service", "share", "Model assumption"),
    "sat_ref": ("Minimum satisfaction for referring", "0–1", "Model assumption"),
    "meses_sin_ref": ("Months without referring before ceasing to be a referrer", "months", "Model assumption"),
    "reactivacion": ("Monthly probability that an inactive customer becomes potential again (former providers excluded)", "prob./month", "Model assumption"),
    "interes": ("Share of people interested in becoming providers", "share", "Model assumption; additional sensitivity"),
    "tasa_postulacion": ("Monthly probability that an interested person applies", "prob./month", "Model assumption"),
    "alfa": ("Weight of reputation in choice utility", "—", "Model assumption"),
    "beta": ("Weight of availability in choice utility", "—", "Model assumption"),
    "gamma": ("Weight of expected waiting in choice utility", "—", "Model assumption"),
    "delta": ("Continuity bonus for the current provider", "—", "Model assumption (raised from 0.5 to 1.5 after verification test R2)"),
    "temp": ("Softmax choice temperature", "—", "Model assumption"),
    "olas": ("Allocation waves within the month", "waves", "Technical (avoids simultaneous piling)"),
    "w1": ("Weight of quality in satisfaction", "—", "Model assumption"),
    "w2": ("Weight of normalized waiting in satisfaction", "—", "Model assumption"),
    "w3": ("Weight of normalized price in satisfaction", "—", "Model assumption"),
    "eta": ("Speed of satisfaction updating", "—", "Model assumption"),
    "sat_inicial": ("Initial satisfaction", "0–1", "Model assumption"),
    "churn_base": ("Baseline monthly customer churn risk", "prob./month", "Model assumption"),
    "churn_sat": ("Maximum additional risk due to dissatisfaction", "prob./month", "Model assumption"),
    "churn_abandono": ("Additional risk after an abandoned request", "prob./month", "Model assumption"),
    "rho_rep": ("Speed of reputation updating", "—", "Model assumption"),
    "rep_nuevo": ("Initial reputation of new providers", "0–1", "Model assumption; additional sensitivity"),
    "efect_entren": ("Training effectiveness (share of the competence gap closed by complete training)", "0–1", "Model assumption; sensitivity"),
    "frac_entren_A": ("Share of standard training applied under short training (rule A)", "share", "Model assumption"),
    "umbral_comp_A": ("Certification threshold under rule A", "0–1", "Model assumption"),
    "umbral_comp": ("Certification threshold under rules B and C", "0–1", "Model assumption; sensitivity"),
    "ruido_cert": ("Amplitude of the certification noise", "—", "Model assumption"),
    "umbral_util_C": ("Minimum utilization (3-month mean) for opening positions under demand-conditioned entry", "share", "Model assumption"),
    "umbral_demanda_C": ("Minimum unserved demand (3-month mean) for opening positions under demand-conditioned entry", "share", "Model assumption; sensitivity"),
    "k_max_intake": ("Maximum new places per month under demand-conditioned entry", "places", "Model assumption"),
    "espera_max_cert": ("Maximum months a certified apprentice waits for admission", "months", "Model assumption"),
    "umbral_infrautil": ("Utilization below which a month counts as under-utilized", "share", "Model assumption"),
    "umbral_sobrecarga": ("Load ratio above which a month counts as overloaded (exit streak)", "ratio", "Model assumption"),
    "h_sub": ("Maximum monthly exit risk due to under-utilization", "prob./month", "Model assumption"),
    "h_sob": ("Maximum monthly exit risk due to overload", "prob./month", "Model assumption"),
    "h_base": ("Baseline monthly exit risk for other causes", "prob./month", "Model assumption"),
    "dur_ref": ("Streak months needed to reach the maximum risk", "months", "Model assumption"),
    "comp_prov_media": ("Mean competence of initial providers (bounded Beta)", "0–1", "Model assumption"),
    "comp_prov_sd": ("Standard deviation of initial provider competence", "—", "Model assumption"),
    "comp_pers_media": ("Mean initial competence of people (bounded Beta)", "0–1", "Model assumption"),
    "comp_pers_sd": ("Standard deviation of people's initial competence", "—", "Model assumption"),
    "exp_inicial_prov": ("Mean initial experience of initial providers (Poisson)", "services", "Model assumption"),
    "mult_lam": ("Multiplier of the learning effect", "ratio", "Model assumption; sensitivity"),
    "mult_kappa": ("Multiplier of the overload penalty", "ratio", "Model assumption; sensitivity"),
    "mult_h_salida": ("Multiplier of provider exit risks", "ratio", "Model assumption; verification"),
    "T_req": ("Months of standard training", "months", "Model assumption (complexity contrast)"),
    "s_std": ("Standardization (quality guaranteed by the protocol)", "0–1", "Model assumption (complexity contrast)"),
    "lam": ("Learning effect λ (on ln(1 + services))", "—", "Model assumption (complexity contrast)"),
    "kappa": ("Overload penalty κ", "—", "Model assumption (complexity contrast)"),
    "err": ("Cost of errors (weight of the quality shortfall in satisfaction)", "—", "Model assumption (complexity contrast)"),
    "q_req": ("Quality expected by customers", "0–1", "Model assumption (complexity contrast)"),
}

VERIF = {  # test: (name, expected, correction)
    "1": ("Role consistency", "A single valid primary role per person and month; transitions chained and only between allowed pairs; active provider ⇔ role 4", "Not applicable"),
    "2": ("Capacity conservation", "Monthly services ≤ provider capacity in every provider-month (no overtime)", "Not applicable"),
    "3": ("Demand conservation", "Cumulative services ≤ actual requests; requests = served + abandoned + cancelled + pending",
          "Redefined as services / (services + abandonments) and a cumulative conservation identity with a per-run assertion was added"),
    "4": ("Universal-entry logic", "Under A every eligible candidate is accepted (acceptance rate = 1) regardless of utilization or unmet demand; under C the acceptance rate with a saturated system is ≥ 10 times that with a slack system",
          "(i) The indicator was changed to the acceptance rate (accepted / eligible candidates), which isolates the entry rule from market feedback. (ii)–(iii) The contrast for C was stated according to the design rule: the acceptance rate with a saturated system must be at least 10 times that with a slack system"),
    "5": ("Fixed-core logic", "Active providers ≤ target (12) at all times and close to the target except for temporary replacements", "Not applicable"),
    "6": ("Conditioned-entry logic", "No entry under C without complete training, certification (competence) and demand/utilization/margin conditions", "Not applicable"),
    "7": ("Response to overload", "With fewer providers (fixed demand in the first 12 months) waiting and unmet demand rise and satisfaction falls; quality follows the formula with penalty κ·max(0, load − 1) exactly",
          "(i) Tolerance set to 0–2 months with oldest-request-first service; unserved demand in the month (queue + abandonment) defined. (ii) The test is evaluated in the first 12 months, before market feedback readjusts demand; the feedback effect is documented as a model result"),
    "8": ("Response to under-utilization", "More supply with fixed demand ⇒ lower mean utilization and lower median income", "Not applicable"),
    "9": ("Zero-demand condition", "With zero demand: no needs, sales, services or platform revenue", "Not applicable"),
    "10": ("Zero-referral condition", "With referral probability 0: no converted referrals and 0% of growth due to referrals; without organic adoption the base does not grow", "Not applicable"),
    "11": ("Probability bounds", "Every probability (purchase, referral, churn, exit) within [0, 1] under very heterogeneous parameters", "The assertion was split into two checks and kept active at every simulation step"),
    "12": ("Reproducibility", "Same seed and parameters ⇒ identical results (regardless of execution order); different seed ⇒ different results", "Each type of stochastic event now has its own random stream derived from the seed"),
    "R1": ("Repurchase-rate measurement", "Simulated repurchase rate equal to the implied purchase probability (0.25 + 0.75 × satisfaction), i.e. about 0.70–0.88, and below 0.99",
           "Experience before the month is recorded and the rate is defined as purchases by customers with previous experience / needs of those customers"),
    "R2": ("Plausibility of provider switching", "A satisfied customer mostly keeps the same provider: switching rate per request < 55%",
           "The continuity bonus was raised to δ = 1.5 (a choice-rule parameter, identical under all rules); all experiments were rerun with the corrected version"),
}
ERRORS = {
    "1": "None", "2": "None in the final version (the internal assertion is also executed at every step of the experimental runs)",
    "3": "During development the 'share served' was defined as services / new requests of the month and reached 1.02 (queues from previous months are served later)",
    "4": "(i) The original test compared the absolute number accepted at 12 months between capacities 4 and 30 and showed differences under A (2.3): the number of applicants depends on the customer base, which responds to capacity (legitimate feedback), so the entry rule could not be isolated. (ii) The contrast criterion for C (difference > 0.05) was arbitrary. (iii) After correcting customer continuity (R2), C admitted a few apprentices even with capacity 30, because exits left very few providers and utilization rose above the threshold again (legitimate adaptive behavior); the 'exactly zero' criterion was too strict",
    "5": "None", "6": "None",
    "7": "(i) With 1–3 months of waiting tolerance, unmet demand due to abandonment was 0 even with 27% of overloaded provider-months. (ii) The first version measured the last 12 months: under severe overload the customer base contracts and buys less, so final waiting and abandonment no longer reflected the crisis",
    "8": "None", "9": "None", "10": "None",
    "11": "The first version of the assertion compared vectors of different lengths (customers vs providers) and aborted the run (ValueError)",
    "12": "Organic adoption reused the same random matrix as certification (unwanted correlation between events)",
    "R1": "In the first experimental run the repurchase rate was about 0.999 under all rules: it was computed with experience already updated within the month and with requests as denominator (new buyers counted as repurchases)",
    "R2": "In the first experimental run the provider-switching rate was about 73% per request (continuity bonus δ = 0.5 too weak relative to the number of providers), implausible for a service with a customer–provider relationship",
}
GLOSS = [  # Spanish -> English for the observed-value strings of the verification output
    ("trayectorias revisadas", "trajectories checked"), ("roles inválidos", "invalid roles"), ("transiciones/cadenas inválidas", "invalid transitions/chains"),
    ("inconsistencias proveedor-rol", "provider–role inconsistencies"), ("registros proveedor-mes", "provider-month records"), ("violaciones de condiciones", "condition violations"),
    ("violaciones", "violations"), ("corridas", "runs"), ("servicios>solicitudes en", "services > requests in"), ("identidad de conservación rota en", "conservation identity broken in"),
    ("tasa de aceptación", "acceptance rate"), ("sistema saturado", "saturated system"), ("sistema holgado", "slack system"), ("utilización", "utilization"),
    ("máximo", "maximum"), ("mínimo", "minimum"), ("media de activos", "mean active"), ("% de meses con activos >= objetivo-3", "% of months with active ≥ target − 3"),
    ("ingresos revisados", "entries checked"), ("entrenamiento incompleto", "incomplete training"), ("meses", "months"), ("espera", "waiting"),
    ("no atendida", "unserved"), ("satisfacción", "satisfaction"), ("error máx. de recálculo de calidad", "maximum quality recomputation error"),
    ("proveedor-meses con carga>1", "provider-months with load > 1"), ("ingreso mediano", "median income"), ("salidas por subutilización", "exits due to under-utilization"),
    ("servicios totales", "total services"), ("compras", "purchases"), ("referencias convertidas", "converted referrals"),
    ("crecimiento de clientes sin referencias ni adopción orgánica (razón final/inicial)", "customer growth without referrals or organic adoption (final/initial ratio)"),
    ("con parámetros aleatorios amplios; aserciones de rango falladas", "with wide random parameters; failed range assertions"),
    ("misma semilla idéntica", "same seed identical"), ("semilla distinta produce resultados distintos", "different seed gives different results"),
    ("|recompra - esperada| media", "mean |repurchase − expected|"), ("rango de la tasa de recompra", "range of the repurchase rate"),
    ("tasa de cambio de proveedor por solicitud: media", "provider switching rate per request: mean"), ("máxima", "maximum"),
    ("True", "True"), ("servicios", "services"), ("insatisfecha máx", "maximum unmet"), ("utilización máx", "maximum utilization"),
    ("ingresos nuevos", "new entries"), ("referencia con efectividad 0.5 en tabla principal", "reference with effectiveness 0.5 in the main table"),
    ("ingresos A", "entries A"), ("infrautilización A", "under-utilization A"), ("clientes finales", "final customers"), ("salidas totales", "total exits"),
    ("estabilidad (CV)", "stability (CV)"), ("r intra-proveedor", "within-provider r"), ("proveedor-meses", "provider-months"), ("con sobrecarga", "with overload"),
    ("sin sobrecarga", "without overload"), ("clientes en el mes 24 con prob_ref", "customers in month 24 with prob_ref"),
    ("ingresos nuevos con demanda", "new entries with demand"), ("espera con K0=4", "waiting with K0 = 4"), ("utilización con K0=60", "utilization with K0 = 60"),
    ("proveedores", "providers"), ("Aprobada", "Passed"), ("Fallida", "Failed"),
]


def tr(s):
    s = str(s)
    for a, b in sorted(GLOSS, key=lambda x: -len(x[0])):
        s = s.replace(a, b)
    return s


EXTREMES = {
    "Demanda cero": ("Zero demand", "No services or sales; the model does not fail"),
    "Demanda muy alta (x3)": ("Very high demand (×3)", "B: utilization > 0.90 and unserved demand > 10%; conservation intact; C and A respond by increasing providers"),
    "Capacidad de proveedor extremadamente alta (1000)": ("Extremely high provider capacity (1000)", "Waiting and unmet demand zero; utilization < 5%"),
    "Entrenamiento ineficaz (efectividad 0)": ("Ineffective training (effectiveness 0)", "More failures under B/C; lower competence of new entrants"),
    "Umbral de competencia extremadamente estricto (0.99)": ("Extremely strict competence threshold (0.99)", "No entries under B or C; A unchanged"),
    "Entrada completamente abierta (interés 100%, postulación 100%)": ("Completely open entry (100% interest, 100% application)", "A: massive entry and extreme under-utilization without violating bounds"),
    "Sin referencias de clientes": ("No customer referrals", "Only organic growth; 0% due to referrals"),
    "Sensibilidad muy alta a la salida de proveedores (x8)": ("Very high sensitivity of provider exit (×8)", "More exits and lower provider stability"),
}
PATTERNS = {
    "Mejora de la calidad mediante la experiencia": ("Quality improves with experience", "Positive within-provider correlation between ln(1 + experience) and quality (months without overload)"),
    "Deterioro de la calidad bajo sobrecarga": ("Quality deteriorates under overload", "Mean quality in provider-months with overload > 30% below that without overload"),
    "Crecimiento mediante referencias de clientes satisfechos": ("Growth through referrals by satisfied customers", "Higher referral probability ⇒ more customers in month 24"),
    "Ingreso de proveedores con la presión de la demanda (arquitectura C)": ("Provider entry under demand pressure (rule C)", "More new entries when demand rises"),
    "Sobrecarga con oferta pequeña y subutilización con oferta excesiva": ("Overload with small supply and under-utilization with excessive supply", "See tests 7 and 8"),
    "Menor ingreso mediano cuando la demanda se fragmenta entre demasiados proveedores": ("Lower median income when demand is fragmented among too many providers", "Median income decreases with supply (K0 = 12 > 30 > 60)"),
}


def main():
    os.makedirs(OUT, exist_ok=True)
    save("roles.csv", ROLES, ["Role", "Operational definition", "Entry", "Exit", "Main variables"])
    save("agents.csv", AGENTS, ["Agent", "State variables", "Behavioral rules"])
    save("role_transitions.csv", TRANSITIONS, ["Transition", "Condition", "Rules", "Recorded cause"])
    save("entry_rule_components.csv", COMPONENTS, ["Component", "Model parameter", "Levels", "Value under A / B / C", "Levels in the factorial experiment"])
    save("sustainability_criteria.csv", CRITERIA, ["Dimension", "Criterion", "Rule (months 49–60)", "Rationale"])
    pdict = pd.read_csv(os.path.join(DOC, "diccionario_parametros.csv"), encoding="utf-8-sig")
    rows = []
    for _, r in pdict.iterrows():
        desc, unit, src = PARAM_EN[r["Parámetro"]]
        tested = str(r["Valores probados"]).replace("baja", "simple").replace("alta", "complex").replace("resto: potenciales", "rest: potential customers") \
            .replace("servicios", "services").replace("en condición extrema", "in an extreme condition").replace("de N", "of N")
        if r["Parámetro"] == "delta":
            tested = "1.5"
        rows.append([r["Parámetro"], desc, unit, tested, src, r["Valor base"]])
    save("parameter_dictionary.csv", rows, ["Parameter", "Description", "Unit", "Values tested", "Source and justification", "Reference value"])
    bit = pd.read_csv(os.path.join(DOC, "bitacora_verificacion.csv"), encoding="utf-8-sig")
    rows = []
    for _, r in bit.iterrows():
        k = str(r["prueba"])
        name, exp, corr = VERIF[k]
        rows.append([k, name, exp, tr(r["resultado_observado"]), ERRORS[k], corr, tr(r["estado_final"])])
    save("verification_log.csv", rows, ["Test", "Name", "Expected result", "Observed result", "Error identified during development", "Correction", "Final status"])
    ext = pd.read_csv(os.path.join(CRUD, "verificacion_extremos.csv"), encoding="utf-8-sig")
    save("extreme_conditions.csv", [[EXTREMES[r.condicion][0], EXTREMES[r.condicion][1], tr(r.observado), tr(r.estado)] for _, r in ext.iterrows()],
         ["Extreme condition", "Expected result", "Observed result", "Status"])
    pat = pd.read_csv(os.path.join(CRUD, "verificacion_patrones.csv"), encoding="utf-8-sig")
    save("qualitative_patterns.csv", [[PATTERNS[r.patron][0], PATTERNS[r.patron][1], tr(r.observado), tr(r.estado)] for _, r in pat.iterrows()],
         ["Qualitative pattern", "Expected result", "Observed result", "Status"])
    left = [s for f in ["verification_log.csv", "extreme_conditions.csv", "qualitative_patterns.csv"]
            for s in re.findall(r"[a-záéíóúñ]{5,}", open(os.path.join(OUT, f), encoding="utf-8").read()) if re.search(r"[áéíóúñ]", s)]
    print("English documentation tables written to", OUT, "| words with Spanish accents left:", sorted(set(left)))


if __name__ == "__main__":
    main()
