# -*- coding: utf-8 -*-
"""Análisis estadístico de los experimentos. Produce tablas CSV en 04_datos/limpios y 07_tablas."""
import os, sys, json, itertools, warnings
import numpy as np
import pandas as pd
from scipy import stats
import statsmodels.api as sm
import statsmodels.formula.api as smf
from statsmodels.stats.anova import anova_lm

warnings.filterwarnings("ignore")
RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CRUD = os.path.join(RAIZ, "04_datos", "crudos"); LIMP = os.path.join(RAIZ, "04_datos", "limpios"); TAB = os.path.join(RAIZ, "07_tablas")
sys.path.insert(0, os.path.join(RAIZ, "02_modelo"))
from modelo_abm import BASE, COMPLEJIDAD
RNG = np.random.default_rng(20260929)
NOMBRE = {"A": "A. Entrada universal", "B": "B. Núcleo experto fijo", "C": "C. Condicionada por competencia"}

CLIENTES = ["clientes_activos", "prop_atendida", "demanda_insatisfecha", "demanda_no_atendida_mes", "espera_prom", "calidad_recibida",
            "satisfaccion", "tasa_recompra", "tasa_referencia", "tasa_churn_cliente", "tasa_cambio_prov"]
PROVEEDORES = ["proveedores_activos", "clientes_por_proveedor", "utilizacion", "tasa_sobrecarga", "tasa_infrautilizacion", "ingreso_medio",
               "ingreso_mediano", "prop_gana_sostenible", "salidas_subutilizacion", "salidas_sobrecarga", "salidas_otra", "antiguedad_prom",
               "tasa_acceso", "ingresos_proveedores_nuevos"]
ORG = ["servicios_totales", "ingresos_plataforma", "gasto_entrenamiento", "gasto_referencias", "margen_operativo", "crecimiento_clientes",
       "tasa_reemplazo", "estabilidad_prov", "prop_crec_por_referencias", "costo_por_referido"]
DIST = ["gini_ingreso", "top10_ingreso", "concentracion_clientes", "movilidad_ingreso", "corr_comp_ingreso", "corr_ingreso_mes_ing"]
TODAS = CLIENTES + PROVEEDORES + ORG + DIST


def sostenible(df):
    """Criterios operativos definidos a priori (documentados en 03_documentacion/criterios_sostenibilidad.md)."""
    c = pd.DataFrame(index=df.index)
    c["c1_demanda_atendida"] = df.demanda_no_atendida_mes <= 0.10
    c["c2_satisfaccion"] = df.satisfaccion >= 0.65
    c["c3_ingreso_sostenible"] = df.prop_gana_sostenible >= 0.50
    c["c4_sin_sobrecarga_cronica"] = df.tasa_sobrecarga <= 0.25
    c["c5_sin_infrautilizacion_cronica"] = df.tasa_infrautilizacion <= 0.20
    c["c6_margen_positivo"] = df.margen_operativo > 0
    c["sostenible_conjunto"] = c.all(axis=1)
    return c


def cargar(nombre):
    p = os.path.join(CRUD, nombre)
    return pd.read_csv(p) if os.path.exists(p) else None


def cliff(x, y):
    x = np.asarray(x); y = np.asarray(y)
    r = stats.rankdata(np.concatenate([x, y]))
    U = r[:x.size].sum() - x.size * (x.size + 1) / 2
    return 2 * U / (x.size * y.size) - 1


def boot_ci(f, n=1000, alpha=0.05, *arrs):
    idx = [RNG.integers(0, a.size, (n, a.size)) for a in arrs]
    v = np.array([f(*[a[i[k]] for a, i in zip(arrs, idx)]) for k in range(n)])
    return float(np.nanpercentile(v, 100 * alpha / 2)), float(np.nanpercentile(v, 100 * (1 - alpha / 2)))


def holm(p):
    p = np.asarray(p); o = np.argsort(p); m = len(p); adj = np.empty(m); run = 0
    for k, i in enumerate(o):
        run = max(run, (m - k) * p[i]); adj[i] = min(1, run)
    return adj


def descriptivos(df, grupos, mets):
    filas = []
    for g, d in df.groupby(grupos):
        g = g if isinstance(g, tuple) else (g,)
        for m in mets:
            x = d[m].dropna().astype(float)
            filas.append(dict(zip(grupos, g), metrica=m, n=x.size, media=x.mean(), mediana=x.median(), desv_est=x.std(ddof=1),
                              minimo=x.min(), maximo=x.max(), p5=x.quantile(.05), p95=x.quantile(.95)))
    return pd.DataFrame(filas)


def comparar(df, mets, por="complejidad"):
    filas = []
    for cx, d in df.groupby(por):
        piv = {m: {a: d[d.arquitectura == a].sort_values("semilla")[m].to_numpy() for a in "ABC"} for m in mets}
        for m in mets:
            g = [piv[m][a] for a in "ABC"]
            if any(np.all(np.isnan(x)) for x in g):
                continue
            g = [x[~np.isnan(x)] for x in g]
            H, pkw = stats.kruskal(*g); n = sum(x.size for x in g)
            eps = (H - 2) / (n - 3)
            F, pa = stats.f_oneway(*g)
            pares = [("A", "B"), ("A", "C"), ("B", "C")]
            pm = []; rows = []
            for a, b in pares:
                x, y = piv[m][a], piv[m][b]
                ok = ~(np.isnan(x) | np.isnan(y)); x, y = x[ok], y[ok]
                u, p = stats.mannwhitneyu(x, y, alternative="two-sided")
                dif = x - y                             # diferencia emparejada por semilla
                lo, hi = boot_ci(lambda z: z.mean(), 1000, 0.05, dif)
                dl = cliff(x, y); dlo, dhi = boot_ci(cliff, 400, 0.05, x, y)
                sp = np.sqrt((x.var(ddof=1) + y.var(ddof=1)) / 2)
                hedges = (x.mean() - y.mean()) / sp if sp > 0 else np.nan
                pm.append(p)
                rows.append(dict(complejidad=cx, metrica=m, comparacion=f"{a} - {b}", media_a=x.mean(), media_b=y.mean(), dif_media_emparejada=dif.mean(),
                                 ic95_inf=lo, ic95_sup=hi, cliff_delta=dl, delta_ic95_inf=dlo, delta_ic95_sup=dhi, hedges_g=hedges, p_mann_whitney=p,
                                 kw_H=H, kw_p=pkw, kw_epsilon2=eps, anova_F=F, anova_p=pa))
            adj = holm(pm)
            for r, pa_ in zip(rows, adj):
                r["p_holm"] = pa_; filas.append(r)
    return pd.DataFrame(filas)


def interaccion(df, mets):
    filas = []
    for m in mets:
        d = df[["arquitectura", "complejidad", m]].dropna().rename(columns={m: "y"})
        mod = smf.ols("y ~ C(arquitectura) * C(complejidad)", d).fit()
        an = anova_lm(mod, typ=2)
        sst = an["sum_sq"].sum()
        for term in ["C(arquitectura)", "C(complejidad)", "C(arquitectura):C(complejidad)"]:
            filas.append(dict(metrica=m, termino=term, F=an.loc[term, "F"], p=an.loc[term, "PR(>F)"], eta2_parcial=an.loc[term, "sum_sq"] / (an.loc[term, "sum_sq"] + an.loc["Residual", "sum_sq"])))
    return pd.DataFrame(filas)


def dif_de_difs(df, mets):
    """(X - Y en alta) - (X - Y en baja), emparejado por semilla, con IC bootstrap."""
    filas = []
    for m in mets:
        w = df.pivot_table(index="semilla", columns=["complejidad", "arquitectura"], values=m)
        for a, b in [("B", "A"), ("C", "A"), ("C", "B")]:
            d_alta = (w[("alta", a)] - w[("alta", b)]).to_numpy(); d_baja = (w[("baja", a)] - w[("baja", b)]).to_numpy()
            dd = d_alta - d_baja
            lo, hi = boot_ci(lambda z: z.mean(), 1000, 0.05, dd)
            filas.append(dict(metrica=m, comparacion=f"{a} - {b}", dif_alta=d_alta.mean(), dif_baja=d_baja.mean(), dif_de_difs=dd.mean(), ic95_inf=lo, ic95_sup=hi))
    return pd.DataFrame(filas)


def main():
    # ---------------- experimento principal ----------------
    res = cargar("exp_principal_resumen.csv")
    res["arquitectura_nombre"] = res.arquitectura.map(NOMBRE)
    res = pd.concat([res, sostenible(res)], axis=1)
    res.to_csv(os.path.join(LIMP, "exp_principal_resumen_limpio.csv"), index=False)
    desc = descriptivos(res, ["complejidad", "arquitectura"], TODAS + ["sostenible_conjunto"])
    desc.to_csv(os.path.join(TAB, "descriptivos_principal_completo.csv"), index=False)
    comp = comparar(res, TODAS)
    comp.to_csv(os.path.join(TAB, "comparaciones_principal.csv"), index=False)
    inter = interaccion(res, TODAS); inter.to_csv(os.path.join(TAB, "interaccion_arquitectura_complejidad.csv"), index=False)
    dd = dif_de_difs(res, ["satisfaccion", "calidad_recibida", "utilizacion", "ingreso_mediano", "espera_prom", "demanda_no_atendida_mes",
                           "clientes_activos", "margen_operativo", "estabilidad_prov", "recompra" if False else "tasa_recompra", "prop_gana_sostenible"])
    dd.to_csv(os.path.join(TAB, "diferencia_de_diferencias_complejidad.csv"), index=False)
    panel = res.groupby(["complejidad", "arquitectura"])[["c1_demanda_atendida", "c2_satisfaccion", "c3_ingreso_sostenible", "c4_sin_sobrecarga_cronica",
                                                          "c5_sin_infrautilizacion_cronica", "c6_margen_positivo", "sostenible_conjunto"]].mean().reset_index()
    panel.to_csv(os.path.join(TAB, "panel_sostenibilidad_principal.csv"), index=False)
    # test de normalidad (justifica el uso de Kruskal-Wallis)
    nor = []
    for (cx, a), d in res.groupby(["complejidad", "arquitectura"]):
        for m in ["satisfaccion", "ingreso_mediano", "utilizacion", "clientes_activos"]:
            w = stats.shapiro(d[m].dropna())
            nor.append(dict(complejidad=cx, arquitectura=a, metrica=m, shapiro_W=w[0], p=w[1]))
    pd.DataFrame(nor).to_csv(os.path.join(TAB, "normalidad_shapiro.csv"), index=False)

    # ---------------- proporción de proveedores ----------------
    pr = cargar("exp_proporcion_resumen.csv")
    if pr is not None:
        pr["semilla"] = pr.semilla
        pr = pd.concat([pr, sostenible(pr)], axis=1)
        pr["zona"] = np.where((pr.utilizacion > 0.90) | (pr.demanda_no_atendida_mes > 0.10), "Sobrecarga",
                              np.where((pr.utilizacion < 0.50) | (pr.tasa_infrautilizacion > 0.25), "Subutilización", "Equilibrio"))
        pr.to_csv(os.path.join(LIMP, "exp_proporcion_resumen_limpio.csv"), index=False)
        mets = ["satisfaccion", "calidad_recibida", "utilizacion", "demanda_no_atendida_mes", "espera_prom", "tasa_sobrecarga", "tasa_infrautilizacion",
                "ingreso_mediano", "prop_gana_sostenible", "margen_operativo", "clientes_activos", "estabilidad_prov", "gini_ingreso"]
        tab = descriptivos(pr, ["complejidad", "arquitectura", "prop_inicial"], mets + ["sostenible_conjunto"])
        tab.to_csv(os.path.join(TAB, "proporcion_descriptivos.csv"), index=False)
        zonas = pr.groupby(["complejidad", "arquitectura", "prop_inicial"]).zona.value_counts(normalize=True).unstack(fill_value=0).reset_index()
        zonas.to_csv(os.path.join(TAB, "proporcion_zonas.csv"), index=False)
        # ajuste cuadrático Y = b0 + b1 R + b2 R^2  (R en puntos porcentuales/10 para escalar)
        filas = []
        for (cx, a), d in pr.groupby(["complejidad", "arquitectura"]):
            for m in mets + ["sostenible_conjunto"]:
                dd_ = d[["prop_inicial", m]].dropna().copy(); dd_["R"] = dd_.prop_inicial * 100 / 10.0; dd_["y"] = dd_[m].astype(float)
                if dd_.y.std() == 0:
                    continue
                mod = smf.ols("y ~ R + I(R**2)", dd_).fit(cov_type="HC3")
                b0, b1, b2 = mod.params["Intercept"], mod.params["R"], mod.params["I(R ** 2)"]
                vertice = -b1 / (2 * b2) * 10 if b2 != 0 else np.nan     # en puntos porcentuales
                # meseta: rango de R cuyo promedio está a <=5% del máximo del promedio observado
                mm = dd_.groupby("prop_inicial").y.mean()
                filas.append(dict(complejidad=cx, arquitectura=a, metrica=m, b0=b0, b1=b1, b2=b2, p_b2=mod.pvalues["I(R ** 2)"],
                                  r2=mod.rsquared, vertice_pp=vertice, prop_mejor_observada=mm.idxmax(), prop_peor_observada=mm.idxmin(),
                                  media_mejor=mm.max(), media_peor=mm.min()))
        pd.DataFrame(filas).to_csv(os.path.join(TAB, "proporcion_ajuste_cuadratico.csv"), index=False)

    # ---------------- sensibilidad ----------------
    se = cargar("exp_sensibilidad_resumen.csv")
    if se is not None:
        se = pd.concat([se, sostenible(se)], axis=1)
        se["salidas_total"] = se.salidas_subutilizacion + se.salidas_sobrecarga + se.salidas_otra
        se.to_csv(os.path.join(LIMP, "exp_sensibilidad_resumen_limpio.csv"), index=False)
        mets = ["satisfaccion", "calidad_recibida", "ingreso_mediano", "utilizacion", "demanda_no_atendida_mes", "margen_operativo", "clientes_activos",
                "proveedores_activos", "salidas_total", "estabilidad_prov", "sostenible_conjunto"]
        g = se.groupby(["parametro", "nombre_parametro", "nivel", "valor", "arquitectura"])[mets].mean().reset_index()
        g.to_csv(os.path.join(TAB, "sensibilidad_medias.csv"), index=False)
        # diferencias emparejadas entre arquitecturas por nivel (misma semilla)
        filas = []
        for (par, niv, val), d in se.groupby(["parametro", "nivel", "valor"]):
            w = {m: d.pivot_table(index="semilla", columns="arquitectura", values=m) for m in ["satisfaccion", "ingreso_mediano", "sostenible_conjunto", "estabilidad_prov", "demanda_no_atendida_mes", "utilizacion"]}
            for m, ww in w.items():
                for a, b in [("B", "A"), ("C", "A"), ("C", "B")]:
                    dif = (ww[a] - ww[b]).dropna().to_numpy().astype(float)
                    lo, hi = boot_ci(lambda z: z.mean(), 400, 0.05, dif)
                    filas.append(dict(parametro=par, nivel=niv, valor=val, metrica=m, comparacion=f"{a} - {b}", dif_media=dif.mean(), ic95_inf=lo, ic95_sup=hi))
        pd.DataFrame(filas).to_csv(os.path.join(TAB, "sensibilidad_diferencias.csv"), index=False)
        # rango de respuesta (max - min de la media entre niveles) por parámetro y arquitectura
        r = g.pivot_table(index=["parametro", "nombre_parametro", "arquitectura"], columns="nivel", values=["satisfaccion", "ingreso_mediano", "sostenible_conjunto"]).reset_index()
        r.columns = ["_".join([c for c in col if c]) for col in r.columns.values]
        r.to_csv(os.path.join(TAB, "sensibilidad_rango_respuesta.csv"), index=False)

    # ---------------- mecanismos (proveedor-mes y eventos de cliente) ----------------
    pm_path = os.path.join(CRUD, "exp_principal_proveedor_mes.csv.gz")
    if os.path.exists(pm_path):
        pm = pd.read_csv(pm_path)
        pm = pm[pm.demanda_asignada > 0].copy()
        pm["carga"] = pm.demanda_asignada / pm.capacidad
        pm["ln_exp_previa"] = np.log1p(pm.experiencia_acum - pm.servicios)
        filas = []
        for cx, d in pm.groupby("complejidad"):
            mod = smf.ols("calidad ~ competencia_base + ln_exp_previa + sobrecarga_exceso", d).fit(cov_type="cluster", cov_kwds={"groups": d.semilla.astype(str) + "_" + d.id_agente.astype(str)})
            for t in ["competencia_base", "ln_exp_previa", "sobrecarga_exceso"]:
                ci = mod.conf_int().loc[t]
                filas.append(dict(relacion={"competencia_base": "Competencia → calidad", "ln_exp_previa": "Experiencia (ln) → calidad", "sobrecarga_exceso": "Razón de carga en exceso → calidad"}[t],
                                  complejidad=cx, coef=mod.params[t], ic95_inf=ci[0], ic95_sup=ci[1], n=int(mod.nobs), r2=mod.rsquared))
            m2 = smf.ols("ingreso_mes ~ utilizacion", d).fit(cov_type="HC3")
            ci = m2.conf_int().loc["utilizacion"]
            filas.append(dict(relacion="Utilización → ingreso mensual del proveedor", complejidad=cx, coef=m2.params["utilizacion"], ic95_inf=ci[0], ic95_sup=ci[1], n=int(m2.nobs), r2=m2.rsquared))
        # salida del proveedor: regresión logística con brecha de ingresos y carga
        pm = pm.sort_values(["arquitectura", "complejidad", "semilla", "id_agente", "mes"])
        pm["ing3"] = pm.groupby(["arquitectura", "complejidad", "semilla", "id_agente"]).ingreso_mes.transform(lambda s: s.rolling(3, min_periods=1).mean())
        pm["brecha_ingreso"] = np.maximum(0, (BASE["ingreso_min"] - pm.ing3) / BASE["ingreso_min"])
        pm["salida"] = pm.sale_este_mes.astype(int)
        try:
            lg = smf.logit("salida ~ brecha_ingreso + sobrecarga_exceso", pm).fit(disp=0)
            for t, nm in [("brecha_ingreso", "Brecha de ingresos → salida del proveedor (logit)"), ("sobrecarga_exceso", "Sobrecarga → salida del proveedor (logit)")]:
                ci = lg.conf_int().loc[t]
                filas.append(dict(relacion=nm, complejidad="ambas", coef=lg.params[t], ic95_inf=ci[0], ic95_sup=ci[1], n=int(lg.nobs), r2=lg.prsquared))
        except Exception as e:
            print("logit salida falló:", e)
        ce_path = os.path.join(CRUD, "exp_principal_cliente_eventos.csv.gz")
        if os.path.exists(ce_path):
            ce = pd.read_csv(ce_path)
            ce = ce[ce.experiencias > 0]
            try:
                lg2 = smf.logit("compra ~ satisfaccion", ce).fit(disp=0)
                ci = lg2.conf_int().loc["satisfaccion"]
                filas.append(dict(relacion="Satisfacción → recompra (logit)", complejidad="ambas", coef=lg2.params["satisfaccion"], ic95_inf=ci[0], ic95_sup=ci[1], n=int(lg2.nobs), r2=lg2.prsquared))
            except Exception as e:
                print("logit compra falló:", e)
        sm_ = cargar("exp_principal_sistema_mes.csv")
        sm_["tasa_ref_mes"] = sm_.referencias / sm_.clientes.clip(lower=1)
        d = sm_.dropna(subset=["satisfaccion_prom"])
        m3 = smf.ols("tasa_ref_mes ~ satisfaccion_prom", d).fit(cov_type="HC3")
        ci = m3.conf_int().loc["satisfaccion_prom"]
        filas.append(dict(relacion="Satisfacción media → tasa mensual de referencia (sistema-mes)", complejidad="ambas", coef=m3.params["satisfaccion_prom"], ic95_inf=ci[0], ic95_sup=ci[1], n=int(m3.nobs), r2=m3.rsquared))
        pd.DataFrame(filas).to_csv(os.path.join(TAB, "mecanismos.csv"), index=False)
    print("análisis completo")


if __name__ == "__main__":
    main()
