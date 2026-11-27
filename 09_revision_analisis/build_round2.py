# -*- coding: utf-8 -*-
"""Second-round robustness tables (no new simulations; stored data only).
S34 (extended): income risk of all participants vs final-window eligibility.
S35 (extended): distribution of paired CV differences + Figure S12.
S36: sustainable-run shares by initial provider share with Wilson 95% CIs.
S37: final active customers by referral probability (sensitivity experiment, paired by seed).
Usage: python3 -I build_round2.py <package_root> <supp_tables_dir> <fig_dir>"""
import os, sys
import numpy as np
import pandas as pd
from scipy import stats
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

root, out, figdir = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(out, exist_ok=True); os.makedirs(figdir, exist_ok=True)
CX = {'baja': 'simple', 'alta': 'complex'}
rng = np.random.default_rng(20261121)


def boot_ci(d, B=3000):
    d = np.asarray(d, float)
    idx = rng.integers(0, len(d), (B, len(d)))
    m = d[idx].mean(1)
    return np.percentile(m, [2.5, 97.5])


main = pd.read_csv(os.path.join(root, '04_datos', 'limpios', 'exp_principal_resumen_limpio.csv'))

# ---------------- S34 extended ----------------
pa = pd.read_csv(os.path.join(root, '04_datos_detallados', 'detallados', 'main_provider_month_all_runs.csv.gz'),
                 usecols=['arquitectura', 'complejidad', 'semilla', 'mes', 'id_agente', 'mes_ingreso', 'ingreso_mes'])
keys = ['complejidad', 'arquitectura', 'semilla']
g = pa.groupby(keys + ['id_agente'])
life = g.agg(m=('ingreso_mes', 'mean'), entry=('mes_ingreso', 'min')).reset_index()
win = pa[pa.mes >= 49].groupby(keys + ['id_agente']).size().rename('n_win').reset_index()
life = life.merge(win, on=keys + ['id_agente'], how='left').fillna({'n_win': 0})
life['eligible'] = life.n_win >= 3
life['lt320'] = life.m < 320
life['ge480'] = life.m >= 480
first_entry = life.groupby(keys).entry.transform('min')
life['initial'] = life.entry == first_entry
rows = []
for cx in ('baja', 'alta'):
    for a in 'ABC':
        d = life[(life.complejidad == cx) & (life.arquitectura == a)]
        per = d.groupby('semilla').agg(n=('id_agente', 'size'), elig=('eligible', 'mean'), plt=('lt320', 'mean'), pge=('ge480', 'mean'))
        later = d[~d.initial].groupby('semilla').agg(n=('id_agente', 'size'), pge=('ge480', 'mean'), plt=('lt320', 'mean'))
        rows.append({'Service': CX[cx], 'Rule': a,
                     'Providers who held the role (mean per run)': round(per.n.mean(), 1),
                     'Not eligible in months 49–60 (%)': round(100 * (1 - per.elig.mean()), 1),
                     'Mean monthly income < 320 m.u. (%)': round(100 * per.plt.mean(), 1),
                     'Mean monthly income ≥ 480 m.u. (%)': round(100 * per.pge.mean(), 1),
                     'Later entrants only: ≥ 480 m.u. (%)': round(100 * later.pge.mean(), 1) if len(later) else float('nan'),
                     'Final-window eligible: ≥ 480 m.u. (%) [Table 3]': round(100 * main[(main.complejidad == cx) & (main.arquitectura == a)].prop_gana_sostenible.mean()),
                     'Exits for lack of customers (mean per run)': round(main[(main.complejidad == cx) & (main.arquitectura == a)].salidas_subutilizacion.mean(), 1)})
s34 = pd.DataFrame(rows)
s34.to_csv(os.path.join(out, 'table_S34_income_risk_full_horizon.csv'), index=False)

# ---------------- S35 extended + Figure S12 ----------------
comp = pd.read_csv(os.path.join(root, '07_tablas', 'comparaciones_principal.csv'))
comp = comp[comp.metrica == 'estabilidad_prov']
rows = []
diffs = {}
for cx in ('baja', 'alta'):
    w = main[main.complejidad == cx].pivot(index='semilla', columns='arquitectura', values='estabilidad_prov')
    pv = {k: stats.wilcoxon(w[k[0]], w[k[1]]).pvalue for k in (('A', 'B'), ('A', 'C'), ('B', 'C'))}
    order = sorted(pv, key=lambda k: pv[k]); holm = {}; prev = 0
    for i, k in enumerate(order):
        val = min(1.0, max(prev, pv[k] * (len(order) - i))); holm[k] = val; prev = val
    for a, b in (('C', 'A'), ('C', 'B'), ('A', 'B')):
        key = (a, b) if (a, b) in pv else (b, a)
        d = w[a] - w[b]
        diffs[(cx, a, b)] = d.values
        c = comp[(comp.complejidad == cx) & (comp.comparacion == '%s - %s' % key)].iloc[0]
        sign = 1 if key == (a, b) else -1
        lo, hi = sorted([sign * c.ic95_inf, sign * c.ic95_sup])
        q = np.percentile(d, [5, 25, 50, 75, 95])
        rows.append({'Service': CX[cx], 'Contrast': '%s − %s' % (a, b),
                     'Mean CV first': round(w[a].mean(), 3), 'Mean CV second': round(w[b].mean(), 3),
                     'Mean paired difference [95% bootstrap CI]': '%+.3f [%+.3f, %+.3f]' % (d.mean(), lo, hi),
                     'Median': '%+.3f' % q[2],
                     'P5 / P25 / P75 / P95': '%+.3f / %+.3f / %+.3f / %+.3f' % (q[0], q[1], q[3], q[4]),
                     'Min / max': '%+.3f / %+.3f' % (d.min(), d.max()),
                     'Pairs with lower CV under first rule (%)': round(100 * (d < 0).mean()),
                     'Wilcoxon signed-rank p (Holm)': ('%.3f' % holm[key]) if holm[key] >= 0.001 else '<0.001'})
s35 = pd.DataFrame(rows)
s35.to_csv(os.path.join(out, 'table_S35_instability_contrasts.csv'), index=False)

plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 9})
fig, axes = plt.subplots(1, 2, figsize=(9.0, 3.4), sharey=True)
for ax, cx in zip(axes, ('baja', 'alta')):
    d = diffs[(cx, 'C', 'B')]
    bins = np.linspace(min(d.min(), -0.3), max(d.max(), 0.1), 31)
    ax.hist(d, bins=bins, color='#7a9cc6', edgecolor='white')
    ax.axvline(0, color='black', lw=0.8)
    ax.axvline(d.mean(), color='#c0392b', lw=1.4, ls='--', label='mean %+.3f' % d.mean())
    ax.axvline(np.median(d), color='#1f4e79', lw=1.4, ls=':', label='median %+.3f' % np.median(d))
    ax.set_title('%s service: C − B (100 paired runs)' % CX[cx].capitalize(), fontsize=9)
    ax.set_xlabel('Paired difference in CV of active providers, months 37–60')
    ax.legend(frameon=False, fontsize=8, loc='upper left')
    for s in ('top', 'right'):
        ax.spines[s].set_visible(False)
axes[0].set_ylabel('Runs')
fig.text(0.5, -0.04, 'Negative values: C less variable than B. Positive values: B less variable than C.', ha='center', fontsize=8)
fig.tight_layout()
fig.savefig(os.path.join(figdir, 'figure_S12_paired_cv_differences.png'), dpi=300, bbox_inches='tight')
fig.savefig(os.path.join(figdir, 'figure_S12_paired_cv_differences.svg'), bbox_inches='tight')

# ---------------- S36 ----------------
r = pd.read_csv(os.path.join(root, '04_datos', 'limpios', 'exp_proporcion_resumen_limpio.csv'))


def wilson(k, n, z=1.959964):
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0, c - h), min(1, c + h)


rows = []
for cx in ('baja', 'alta'):
    for a in 'ABC':
        row = {'Service': CX[cx], 'Rule': a}
        for sh in sorted(r.prop_inicial.unique()):
            d = r[(r.complejidad == cx) & (r.arquitectura == a) & (r.prop_inicial == sh)]
            k, n = int(d.sostenible_conjunto.sum()), len(d)
            lo, hi = wilson(k, n)
            row['%g%%' % (100 * sh)] = '%.1f [%.1f, %.1f]' % (100 * k / n, 100 * lo, 100 * hi)
        rows.append(row)
s36 = pd.DataFrame(rows)
s36.to_csv(os.path.join(out, 'table_S36_sustainable_share_by_initial_share.csv'), index=False)

# ---------------- S37 ----------------
s = pd.read_csv(os.path.join(root, '04_datos', 'limpios', 'exp_sensibilidad_resumen_limpio.csv'))
p = s[s.parametro == 'prob_ref']
rows = []
for a in 'ABC':
    w = p[p.arquitectura == a].pivot(index='semilla', columns='nivel', values='clientes_activos')
    wr = p[p.arquitectura == a].pivot(index='semilla', columns='nivel', values='prop_crec_por_referencias')
    row = {'Rule': a}
    for lv, val in (('bajo', 0.03), ('base', 0.10), ('alto', 0.25)):
        row['Final customers, p = %.2f' % val] = round(w[lv].mean(), 1)
    for lv, lab in (('bajo', '0.03 − 0.10'), ('alto', '0.25 − 0.10')):
        d = w[lv] - w['base']
        lo, hi = boot_ci(d)
        row['Paired difference %s [95%% CI]' % lab] = '%+.1f [%+.1f, %+.1f]' % (d.mean(), lo, hi)
    row['Share of growth from referrals, p = 0.03 / 0.10 / 0.25 (%)'] = ' / '.join('%.0f' % (100 * wr[lv].mean()) for lv in ('bajo', 'base', 'alto'))
    for var, lab in (('referencias_convertidas', 'Converted referrals'), ('serv_total', 'Completed services'), ('aband_total', 'Abandoned requests')):
        w2 = p[p.arquitectura == a].pivot(index='semilla', columns='nivel', values=var)
        d = w2['alto'] - w2['base']
        lo, hi = boot_ci(d)
        row['%s over 60 months, 0.25 \u2212 0.10 [95%% CI]' % lab] = '%+.1f [%+.1f, %+.1f]' % (d.mean(), lo, hi)
    rows.append(row)
s37 = pd.DataFrame(rows)
s37.to_csv(os.path.join(out, 'table_S37_referral_probability.csv'), index=False)

pd.set_option('display.width', 250); pd.set_option('display.max_columns', 40)
for t in (s34, s35, s36, s37):
    print(t.to_string()); print()
