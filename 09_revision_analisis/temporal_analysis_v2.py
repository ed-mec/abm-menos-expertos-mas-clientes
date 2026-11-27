"""Month-by-month analysis of the stored main-experiment series (no simulation is rerun).
Usage: python3 -I temporal_analysis_v2.py <package_root> <out_dir>

Monthly operating-zone rule = the thresholds of the annual zone rule applied to each single month, in the same order:
  overload           : capacity use > 0.90  OR  unserved demand > 0.10
  lack of customers  : (not overload) AND (capacity use < 0.50  OR  share of providers with use < 35% > 0.25)
  balance            : otherwise
Unserved demand (month) = (pending queue + abandonments) / requests in play.
Share of under-used providers (month) = providers with use < 35% / providers active during the month (before exits).
A spell is a maximal run of consecutive months in the same zone. 'Persistent' = spell of >= K months (K = 3 reference; 2 and 6 checks);
'chronic' = spell of >= 12 months.
"""
import os
import sys
import numpy as np
import pandas as pd

root, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 60); pd.set_option("display.max_rows", 400)

sm = pd.read_csv(os.path.join(root, "04_datos", "crudos", "exp_principal_sistema_mes.csv"))
sm = sm.sort_values(["arquitectura", "complejidad", "semilla", "mes"]).reset_index(drop=True)
assert len(sm) == 36000 and sm.groupby(["arquitectura", "complejidad", "semilla"]).size().eq(60).all()
sm["nd"] = (sm.cola_pendiente + sm.abandonos) / sm.solicitudes_en_juego.clip(lower=1)


def zones(df, denom):
    infra = df.prov_infrautilizados / df[denom].clip(lower=1)
    u = df.utilizacion.fillna(0.0)          # month without capacity -> use 0 (only relevant if nd is also > 0.10)
    over = (u > 0.90) | (df.nd > 0.10)
    lack = (~over) & ((u < 0.50) | (infra > 0.25))
    return np.where(over, "overload", np.where(lack, "lack", "balance")), infra


sm["zona"], sm["infra"] = zones(sm, "prov_pre_salida")
sm["zona_alt"], _ = zones(sm, "proveedores_activos")   # annual-summary denominator (end of month)
print("Monthly zone shares, all run-months:\n", sm.zona.value_counts(normalize=True).round(3).to_dict())
print("run-months whose zone differs when the under-use denominator is the end-of-month count:", int((sm.zona != sm.zona_alt).sum()), "of", len(sm))
print(pd.crosstab([sm.complejidad, sm.arquitectura], sm.zona != sm.zona_alt))

keys = ["arquitectura", "complejidad", "semilla"]


def spells(flag):
    """list of (start_index, length) of maximal True runs (0-based indices)"""
    f = np.asarray(flag, bool)
    if not f.any():
        return []
    d = np.diff(np.concatenate(([0], f.astype(int), [0])))
    st = np.flatnonzero(d == 1); en = np.flatnonzero(d == -1)
    return list(zip(st, en - st))


def first_spell_start(flag, k):
    for s, L in spells(flag):
        if L >= k:
            return s + 1            # 1-based month
    return np.nan


def longest(flag):
    sp = spells(flag)
    return max([L for _, L in sp], default=0)


rows = []
for (a, cx, s), d in sm.groupby(keys, sort=False):
    z = d.zona.values; mes = d.mes.values.astype(int)
    r = dict(arquitectura=a, complejidad=cx, semilla=s)
    for nm in ("overload", "lack", "balance"):
        f = z == nm
        for k in (2, 3, 6, 12):
            r[f"start_{nm}_k{k}"] = first_spell_start(f, k)
        r[f"longest_{nm}"] = longest(f)
        r[f"months_{nm}"] = int(f.sum())
        r[f"final_{nm}"] = bool(f[-1])
    # recovery: persistent overload (>=3) followed by >=3 consecutive balance months later
    sp_over = [(st, L) for st, L in spells(z == "overload") if L >= 3]
    rec = False
    for st, L in sp_over:
        after = z[st + L:]
        if after.size >= 3 and first_spell_start(after == "balance", 3) == first_spell_start(after == "balance", 3):
            rec = rec or (not np.isnan(first_spell_start(after == "balance", 3)))
    r["recovered_after_persistent_overload"] = rec if sp_over else np.nan
    ex = d.salidas_subutilizacion.values
    r["first_exit_lack"] = float(mes[np.flatnonzero(ex > 0)[0]]) if (ex > 0).any() else np.nan
    exo = d.salidas_sobrecarga.values
    r["first_exit_over"] = float(mes[np.flatnonzero(exo > 0)[0]]) if (exo > 0).any() else np.nan
    pa = d.proveedores_activos.values
    r["peak_providers"] = float(pa.max()); r["month_peak_providers"] = float(mes[int(np.argmax(pa))]); r["providers_m60"] = float(pa[-1])
    r["exits_lack_total"] = float(ex.sum()); r["exits_over_total"] = float(exo.sum())
    r["z_m60"] = z[-1]
    # share of months 49-60 in each zone (consistency with the annual rule)
    last = z[mes > 48]
    for nm in ("overload", "lack", "balance"):
        r[f"share49_60_{nm}"] = float((last == nm).mean())
    rows.append(r)
ev = pd.DataFrame(rows)
ev.to_csv(os.path.join(out, "temporal_events_per_run.csv"), index=False)

gk = ["complejidad", "arquitectura"]


def summ(col):
    g = ev.groupby(gk)[col]
    return pd.DataFrame({"n_runs_with_event": g.apply(lambda x: int(x.notna().sum())), "pct_runs": g.apply(lambda x: 100 * x.notna().mean()),
                         "median_month": g.median(), "q25": g.quantile(0.25), "q75": g.quantile(0.75)}).round(1)


res = {}
for col in ["start_overload_k2", "start_overload_k3", "start_overload_k6", "start_overload_k12",
            "start_lack_k2", "start_lack_k3", "start_lack_k6", "start_lack_k12",
            "start_balance_k3", "start_balance_k6", "first_exit_lack", "first_exit_over", "month_peak_providers"]:
    res[col] = summ(col)
    print("\n==", col); print(res[col].to_string())
pd.concat(res, names=["event"]).to_csv(os.path.join(out, "temporal_events_summary.csv"))

print("\n== longest spell (months), mean over runs, and share of runs ending in each zone at month 60")
print(ev.groupby(gk)[["longest_overload", "longest_lack", "longest_balance", "final_overload", "final_lack", "final_balance"]].mean().round(2).to_string())
print("\n== recovered after persistent (>=3 mo) overload (share among runs that had one)")
print(ev.groupby(gk).recovered_after_persistent_overload.apply(lambda x: (x.dropna().astype(float).mean() if x.notna().any() else np.nan, int(x.notna().sum()))).to_string())

# zone shares per month and per year
zs = sm.groupby(["complejidad", "arquitectura", "mes", "zona"]).size().unstack("zona", fill_value=0)
zs = (zs.div(zs.sum(axis=1), axis=0) * 100).round(2)
zs.to_csv(os.path.join(out, "temporal_zone_share_by_month.csv"))
sm["anio"] = ((sm.mes - 1) // 12 + 1).astype(int)
zy = sm.groupby(["complejidad", "arquitectura", "anio", "zona"]).size().unstack("zona", fill_value=0)
zy = (zy.div(zy.sum(axis=1), axis=0) * 100).round(1)
zy.to_csv(os.path.join(out, "temporal_zone_share_by_year.csv"))
print("\n== share of run-months by zone and year (%)")
print(zy.to_string())
print("\n== share of runs in each zone at selected months (%)")
print(zs.loc[(slice(None), slice(None), [3, 6, 9, 12, 18, 24, 36, 48, 60]), :].round(0).to_string())

# mean curves
mc = sm.groupby(["complejidad", "arquitectura", "mes"]).agg(uso=("utilizacion", "mean"), nd=("nd", "mean"), prov=("proveedores_activos", "mean"),
                                                            cli=("clientes", "mean"), ex_lack=("salidas_subutilizacion", "mean"),
                                                            ex_over=("salidas_sobrecarga", "mean")).reset_index()
mc["cum_ex_lack"] = mc.groupby(gk).ex_lack.cumsum(); mc["cum_ex_over"] = mc.groupby(gk).ex_over.cumsum()
mc.to_csv(os.path.join(out, "temporal_mean_curves.csv"), index=False)
print("\n== mean cumulative exits for lack of customers per run at months 12/24/36/60")
print(mc[mc.mes.isin([6, 12, 24, 36, 60])].pivot_table(index=gk, columns="mes", values="cum_ex_lack").round(1).to_string())
print("\n== mean cumulative exits for overload per run at months 12/24/36/60")
print(mc[mc.mes.isin([6, 12, 24, 36, 60])].pivot_table(index=gk, columns="mes", values="cum_ex_over").round(1).to_string())

# consistency with the annual classification of the stored run summaries (months 49-60 aggregates)
rm = pd.read_csv(os.path.join(root, "04_datos", "limpios", "exp_principal_resumen_limpio.csv"))
rm["zona_anual"] = np.where((rm.utilizacion > 0.90) | (rm.demanda_no_atendida_mes > 0.10), "overload",
                            np.where((rm.utilizacion < 0.50) | (rm.tasa_infrautilizacion > 0.25), "lack", "balance"))
rm.loc[rm.utilizacion.isna() & (rm.demanda_no_atendida_mes > 0.10), "zona_anual"] = "overload"
m = rm.merge(ev[keys + ["z_m60", "share49_60_overload", "share49_60_lack", "share49_60_balance"]], on=keys)
print("\n== annual zone of the run (rows) vs modal monthly zone in months 49-60 (cols)")
m["modal49_60"] = m[["share49_60_overload", "share49_60_lack", "share49_60_balance"]].idxmax(axis=1).str.replace("share49_60_", "")
print(pd.crosstab([m.complejidad, m.arquitectura, m.zona_anual], m.modal49_60))
print("\nAnnual-rule zones (main experiment):")
print(pd.crosstab([rm.complejidad, rm.arquitectura], rm.zona_anual))
