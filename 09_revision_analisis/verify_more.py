"""More verification: provider-level risk indicators, tenure of exited providers, sensitivity to demand level, Figure 5 filter.
Usage: python3 -I verify_more.py <package_root> <out_dir>"""
import os, sys
import numpy as np
import pandas as pd

root, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 60); pd.set_option("display.max_rows", 300)
pa = pd.read_csv(os.path.join(root, "04_datos_detallados", "detallados", "main_provider_month_all_runs.csv.gz"))
print(pa.shape, pa.arquitectura.unique(), pa.mes.min(), pa.mes.max())
print(pa.causa_salida.value_counts(dropna=False))
keys = ["complejidad", "arquitectura", "semilla"]

# ---- (1) Figure 5 / Table 3 eligibility filter check: >=3 active months in 49-60 -> recompute per-run median of provider mean income and compare with stored ingreso_mediano
res = pd.read_csv(os.path.join(root, "04_datos", "limpios", "exp_principal_resumen_limpio.csv"))
w = pa[pa.mes > 48]
g = w.groupby(keys + ["id_agente"]).ingreso_mes.agg(["mean", "count"]).reset_index()
el = g[g["count"] >= 3]
med = el.groupby(keys)["mean"].median().rename("med_recomp").reset_index()
sh = el.assign(ge480=el["mean"] >= 480).groupby(keys).ge480.mean().rename("ge480_recomp").reset_index()
cmp_ = res.merge(med, on=keys).merge(sh, on=keys)
print("\nmax |median recomputed - stored| :", (cmp_.med_recomp - cmp_.ingreso_mediano).abs().max())
print("max |share>=480 recomputed - stored| :", (cmp_.ge480_recomp - cmp_.prop_gana_sostenible).abs().max())
# eligibility counts under alternative thresholds (>=1, >=3, >=6 months)
for k in (1, 3, 6, 12):
    n = g[g["count"] >= k].groupby(keys).size().mean()
    print(f"mean providers per run with >= {k} active months in 49-60: {n:.2f}")

# ---- (2) provider-level risk indicators over the whole run (lifetime), all 100 runs per cell
life = pa.groupby(keys + ["id_agente"]).agg(m_inc=("ingreso_mes", "mean"), n_m=("mes", "count"), first=("mes", "min"), last=("mes", "max"),
                                           causa=("causa_salida", lambda s: s.dropna().iloc[-1] if s.notna().any() and (s.fillna("") != "").any() else "")).reset_index()
life["lt320"] = life.m_inc < 320
life["ge480"] = life.m_inc >= 480
risk = life.groupby(keys).agg(participants=("id_agente", "size"), pct_lt320=("lt320", "mean"), pct_ge480=("ge480", "mean")).reset_index()
rk = risk.groupby(["complejidad", "arquitectura"]).agg(participants=("participants", "mean"), pct_lt320=("pct_lt320", "mean"), pct_ge480=("pct_ge480", "mean"))
rk["pct_lt320"] *= 100; rk["pct_ge480"] *= 100
print("\nLifetime risk indicators (mean over 100 runs; all providers who held the role at least one month)")
print(rk.round(1).to_string())
# the same but restricting to providers with >=6 active months (to avoid counting very short spells)
life6 = life[life.n_m >= 6]
rk6 = life6.groupby(keys).agg(n=("id_agente", "size"), lt=("lt320", "mean"), ge=("ge480", "mean")).reset_index().groupby(["complejidad", "arquitectura"]).mean(numeric_only=True)
rk6["lt"] *= 100; rk6["ge"] *= 100
print("\nSame, only providers with >=6 active months")
print(rk6.round(1).to_string())
rk.to_csv(os.path.join(out, "risk_lifetime_indicators.csv"))

# ---- (3) tenure of providers who exit for lack of customers
ex = pa[(pa.sale_este_mes == 1)]
ex = ex.assign(tenure=ex.mes - ex.mes_ingreso + 1)
print("\nExit causes:", ex.causa_salida.value_counts().to_dict())
t = ex[ex.causa_salida == "subutilizacion"].groupby(["complejidad", "arquitectura"]).tenure.agg(["count", "median", "mean", lambda x: x.quantile(0.25), lambda x: x.quantile(0.75)])
t.columns = ["n_exits", "median", "mean", "q25", "q75"]
print("\nTenure (months, inclusive) of providers exiting for lack of customers (pooled over 100 runs)")
print(t.round(1).to_string())
# alternative: tenure = number of active months recorded
life_ex = life[life.causa == "subutilizacion"].groupby(["complejidad", "arquitectura"]).n_m.agg(["count", "median", "mean"])
print("\nActive months recorded for those providers:")
print(life_ex.round(1).to_string())
# per-run median then averaged across runs
pr = ex[ex.causa_salida == "subutilizacion"].groupby(keys).tenure.median().groupby(["complejidad", "arquitectura"]).mean()
print("\nMean over runs of per-run median tenure:\n", pr.round(1).to_string())

# ---- (4) sensitivity: demand level
sd = pd.read_csv(os.path.join(root, "07_tablas", "sensibilidad_medias.csv"))
print("\nsensibilidad_medias columns:", list(sd.columns)[:30])
dem = sd[sd.iloc[:, 0].astype(str).str.contains("nivel_demanda")] if sd.columns[0] not in ("arquitectura",) else sd
print(dem.head(20).to_string())
