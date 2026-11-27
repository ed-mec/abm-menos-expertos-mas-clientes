"""Verification of manuscript numbers against stored data (read-only). Usage: python3 -I verify_numbers.py <package_root>"""
import sys, os
import numpy as np
import pandas as pd

root = sys.argv[1]
D = lambda *p: os.path.join(root, *p)
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 60); pd.set_option("display.max_rows", 400)

main = pd.read_csv(D("04_datos", "limpios", "exp_principal_resumen_limpio.csv"))
prop = pd.read_csv(D("04_datos", "limpios", "exp_proporcion_resumen_limpio.csv"))
print("main", main.shape, "prop", prop.shape)
print([c for c in main.columns if c.startswith("c") and c[1].isdigit()] + ["sostenible_conjunto"])

# ---------------- Table 3 ----------------
main["sat15"] = 1 + 4 * main.satisfaccion
g = main.groupby(["complejidad", "arquitectura"])
t3 = g.agg(clientes=("clientes_activos", "mean"), unserved=("demanda_no_atendida_mes", "mean"), quality=("calidad_recibida", "mean"),
           sat=("sat15", "mean"), prov=("proveedores_activos", "mean"), util=("utilizacion", "mean"), inc_med=("ingreso_mediano", "mean"),
           pct480=("prop_gana_sostenible", "mean"), overl=("tasa_sobrecarga", "mean"), exits_sub=("salidas_subutilizacion", "mean"),
           gini=("gini_ingreso", "mean"), margin=("margen_operativo", "mean"), sust=("sostenible_conjunto", "mean"),
           cv=("estabilidad_prov", "mean"), cv_sd=("estabilidad_prov", "std"), recompra=("tasa_recompra", "mean"))
t3["unserved"] *= 100; t3["util"] *= 100; t3["pct480"] *= 100; t3["overl"] *= 100; t3["sust"] *= 100; t3["margin"] /= 1000
print(t3.round(3).to_string())

# ---------------- H6: CV of provider number (months 37-60) ----------------
from scipy import stats
rng = np.random.default_rng(12345)

def boot_ci(x, n=5000):
    x = np.asarray(x, float); idx = rng.integers(0, x.size, (n, x.size)); m = x[idx].mean(axis=1)
    return np.percentile(m, [2.5, 97.5])

def holm(p):
    p = np.asarray(p); o = np.argsort(p); m = len(p); adj = np.empty(m); run = 0
    for k, i in enumerate(o):
        run = max(run, (m - k) * p[i]); adj[i] = min(1, run)
    return adj

print("\nH6 paired CV contrasts (months 37-60), main experiment")
rows = []
for cx in ["baja", "alta"]:
    w = main[main.complejidad == cx].pivot_table(index="semilla", columns="arquitectura", values="estabilidad_prov")
    ps, rs = [], []
    for a, b in [("A", "B"), ("A", "C"), ("B", "C")]:
        d = (w[a] - w[b]).dropna().to_numpy()
        lo, hi = boot_ci(d)
        try:
            p = stats.wilcoxon(d).pvalue
        except ValueError:
            p = np.nan
        rs.append(dict(cx=cx, comp=f"{a}-{b}", n=d.size, mean_diff=d.mean(), lo=lo, hi=hi, wilcoxon_p=p, mean_a=w[a].mean(), mean_b=w[b].mean(),
                       median_a=w[a].median(), median_b=w[b].median(), sd_a=w[a].std(), sd_b=w[b].std()))
        ps.append(p)
    adj = holm(ps)
    for r, ad in zip(rs, adj):
        r["holm_p"] = ad; rows.append(r)
print(pd.DataFrame(rows).round(4).to_string())

# ---------------- zones x sustainability, provider-share experiment ----------------
print("\nZones in provider-share experiment")
print(prop.zona.value_counts())
print(pd.crosstab(prop.zona, prop.sostenible_conjunto))
print("sustainable total", int(prop.sostenible_conjunto.sum()))
nn = prop[prop.proveedores_activos.fillna(0) == 0]
print("runs with 0 active providers at month 60:", len(nn)); print(nn[["arquitectura", "complejidad", "prop_inicial", "semilla", "utilizacion", "demanda_no_atendida_mes", "zona"]])
na = prop[prop.utilizacion.isna()]
print("utilization NaN:", len(na)); print(na[["arquitectura", "complejidad", "prop_inicial", "semilla", "utilizacion", "demanda_no_atendida_mes", "zona"]])
print("zone counts by rule/complexity (balance only):")
print(prop[prop.zona == "Equilibrio"].groupby(["complejidad", "arquitectura"]).size())
print("balanced-and-sustainable by rule/complexity:")
print(prop[(prop.zona == "Equilibrio") & (prop.sostenible_conjunto)].groupby(["complejidad", "arquitectura"]).size())

# ---------------- H5: sustainable share by initial share ----------------
print("\nH5: sustainable runs (%) by initial share")
h5 = prop.groupby(["complejidad", "arquitectura", "prop_inicial"]).sostenible_conjunto.mean().unstack("prop_inicial") * 100
print(h5.round(1).to_string())

# ---------------- H3 at 25 providers (5%) ----------------
print("\nH3 at 5% initial share (K0=25)")
p5 = prop[prop.prop_inicial == 0.05].copy(); p5["sat15"] = 1 + 4 * p5.satisfaccion
print(p5.groupby(["complejidad", "arquitectura"])[["sat15", "calidad_recibida", "tasa_recompra", "tasa_churn_cliente", "tasa_referencia", "clientes_activos",
                                                  "demanda_no_atendida_mes", "ingreso_mediano", "utilizacion"]].mean().round(4).to_string())
rows = []
for cx in ["baja", "alta"]:
    d5 = p5[p5.complejidad == cx]
    for m in ["sat15", "calidad_recibida", "tasa_recompra"]:
        w = d5.pivot_table(index="semilla", columns="arquitectura", values=m)
        ps, rs = [], []
        for a, b in [("B", "A"), ("B", "C"), ("C", "A")]:
            dd = (w[a] - w[b]).dropna().to_numpy(); lo, hi = boot_ci(dd)
            p = stats.wilcoxon(dd).pvalue
            rs.append(dict(cx=cx, metric=m, comp=f"{a}-{b}", n=dd.size, mean_diff=dd.mean(), lo=lo, hi=hi, p=p)); ps.append(p)
        for r, ad in zip(rs, holm(ps)):
            r["holm_p"] = ad; rows.append(r)
print(pd.DataFrame(rows).round(4).to_string())

# ---------------- single-threshold check (C4 15%) ----------------
print("\nC4 threshold check (main experiment), complex & simple")
for thr in [0.15, 0.25, 0.35]:
    ok = (main.demanda_no_atendida_mes <= 0.10) & (main.satisfaccion >= 0.65) & (main.prop_gana_sostenible >= 0.50) & (main.tasa_sobrecarga <= thr) & \
         (main.tasa_infrautilizacion <= 0.20) & (main.margen_operativo > 0)
    print(thr, (ok.groupby([main.complejidad, main.arquitectura]).mean() * 100).round(1).to_dict())
