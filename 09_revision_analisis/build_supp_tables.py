# -*- coding: utf-8 -*-
"""Compute new supplementary tables S33 (monthly-zone milestones), S34 (income risk over the full horizon)
and S35 (paired contrasts of provider-number instability) from stored package data.
Usage: python3 -I build_supp_tables.py <package_root> <temporal_dir> <out_dir>"""
import os, sys
import numpy as np
import pandas as pd
from scipy import stats

root, tdir, out = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(out, exist_ok=True)
CX = {'baja': 'simple', 'alta': 'complex'}

# ---------------- S33 ----------------
ev = pd.read_csv(os.path.join(tdir, 'temporal_events_per_run.csv'))


def onset(d, col):
    x = d[col].dropna()
    if len(x) == 0:
        return '—'
    return '%d [%d–%d]' % (round(x.median()), round(x.quantile(.25)), round(x.quantile(.75)))


def pct(d, col):
    return 100.0 * d[col].notna().mean()


rows = []
for cx in ('baja', 'alta'):
    for a in 'ABC':
        d = ev[(ev.complejidad == cx) & (ev.arquitectura == a)]
        fe_o = d.first_exit_over.dropna(); fe_l = d.first_exit_lack.dropna()
        rows.append({
            'Service': CX[cx], 'Rule': a,
            'Overload ≥3 m: runs (%)': round(pct(d, 'start_overload_k3')),
            'Overload onset, median month [IQR]': onset(d, 'start_overload_k3'),
            'Overload ≥12 m: runs (%)': round(pct(d, 'start_overload_k12')),
            'Lack ≥3 m: runs (%)': round(pct(d, 'start_lack_k3')),
            'Lack onset, median month [IQR]': onset(d, 'start_lack_k3'),
            'Lack ≥12 m: runs (%)': round(pct(d, 'start_lack_k12')),
            'First overload exit: median month (runs %)': ('%d (%d)' % (round(fe_o.median()), round(100 * len(fe_o) / len(d)))) if len(fe_o) else '—',
            'First lack exit: median month (runs %)': ('%d (%d)' % (round(fe_l.median()), round(100 * len(fe_l) / len(d)))) if len(fe_l) else '—',
            'Month 60: overload / balance / lack (%)': '%d / %d / %d' % tuple(round(100 * (d.z_m60 == z).mean()) for z in ('overload', 'balance', 'lack')),
            'Onset with 2- / 6-month windows (adverse zone)': (
                '%s / %s' % tuple(('%g' % d[c].dropna().median()) if d[c].notna().any() else '—'
                                  for c in (('start_lack_k2', 'start_lack_k6') if a == 'A' else ('start_overload_k2', 'start_overload_k6'))))
        })
s33 = pd.DataFrame(rows)
s33.to_csv(os.path.join(out, 'table_S33_monthly_zone_milestones.csv'), index=False)

# ---------------- S34 ----------------
pa = pd.read_csv(os.path.join(root, '04_datos_detallados', 'detallados', 'main_provider_month_all_runs.csv.gz'),
                 usecols=['arquitectura', 'complejidad', 'semilla', 'mes', 'id_agente', 'ingreso_mes'])
keys = ['complejidad', 'arquitectura', 'semilla']
life = pa.groupby(keys + ['id_agente']).ingreso_mes.mean().rename('m').reset_index()
life['lt320'] = life.m < 320
life['ge480'] = life.m >= 480
per = life.groupby(keys).agg(n=('id_agente', 'size'), plt=('lt320', 'mean'), pge=('ge480', 'mean')).reset_index()
main = pd.read_csv(os.path.join(root, '04_datos', 'limpios', 'exp_principal_resumen_limpio.csv'))
ex = main.groupby(['complejidad', 'arquitectura']).salidas_subutilizacion.mean()
rows = []
for cx in ('baja', 'alta'):
    for a in 'ABC':
        d = per[(per.complejidad == cx) & (per.arquitectura == a)]
        rows.append({'Service': CX[cx], 'Rule': a,
                     'Providers who held the role (mean per run)': round(d.n.mean(), 1),
                     'Mean monthly income < 320 m.u. (%)': round(100 * d.plt.mean(), 1),
                     'Mean monthly income ≥ 480 m.u. (%)': round(100 * d.pge.mean(), 1),
                     'Exits for lack of customers (mean per run)': round(ex.loc[(cx, a)], 1)})
s34 = pd.DataFrame(rows)
s34.to_csv(os.path.join(out, 'table_S34_income_risk_full_horizon.csv'), index=False)

# ---------------- S35 ----------------
comp = pd.read_csv(os.path.join(root, '07_tablas', 'comparaciones_principal.csv'))
comp = comp[comp.metrica == 'estabilidad_prov']
rows = []
for cx in ('baja', 'alta'):
    w = main[main.complejidad == cx].pivot(index='semilla', columns='arquitectura', values='estabilidad_prov')
    pv = {}
    for a, b in (('A', 'B'), ('A', 'C'), ('B', 'C')):
        pv[(a, b)] = stats.wilcoxon(w[a], w[b]).pvalue
    # Holm within complexity level (three contrasts)
    order = sorted(pv, key=lambda k: pv[k]); holm = {}; prev = 0
    for i, k in enumerate(order):
        val = min(1.0, max(prev, pv[k] * (len(order) - i))); holm[k] = val; prev = val
    for a, b in (('C', 'A'), ('C', 'B'), ('A', 'B')):
        key = (a, b) if (a, b) in pv else (b, a)
        d = w[a] - w[b]
        c = comp[(comp.complejidad == cx) & (comp.comparacion == '%s - %s' % key)].iloc[0]
        sign = 1 if key == (a, b) else -1
        lo, hi = sorted([sign * c.ic95_inf, sign * c.ic95_sup])
        rows.append({'Service': CX[cx], 'Contrast': '%s − %s' % (a, b),
                     'Mean CV first': round(w[a].mean(), 3), 'Mean CV second': round(w[b].mean(), 3),
                     'Mean paired difference [95% bootstrap CI]': '%+.3f [%+.3f, %+.3f]' % (d.mean(), lo, hi),
                     'Median paired difference': '%+.3f' % d.median(),
                     'Pairs with lower CV under first rule (%)': round(100 * (d < 0).mean()),
                     'Wilcoxon signed-rank p (Holm)': ('%.3f' % holm[key]) if holm[key] >= 0.001 else '<0.001'})
s35 = pd.DataFrame(rows)
s35.to_csv(os.path.join(out, 'table_S35_instability_contrasts.csv'), index=False)

pd.set_option('display.width', 250); pd.set_option('display.max_columns', 30)
print(s33.to_string()); print(s34.to_string()); print(s35.to_string())
