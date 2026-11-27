# -*- coding: utf-8 -*-
"""
ANÁLISIS ADICIONALES PARA RESPONDER A LA REVISIÓN DEL MANUSCRITO
================================================================

Tres análisis, cada uno responde a una observación del concepto académico:

1. DESCOMPOSICIÓN DE LA REGLA A (observación 4: «A también tiene formación y certificación menos exigentes»).
   Se repite el experimento principal SOLO para A (mismas semillas 1000-1099, ambas complejidades) en tres variantes:
       A_formacion     : entrenamiento estándar (frac_entren_A = 1) y umbral bajo (0,25)
       A_certificacion : entrenamiento mínimo (35 %) y umbral exigente (umbral_comp_A = 0,55)
       A_igualada      : entrenamiento estándar y umbral exigente -> A difiere de B y C SOLO en la regla de apertura
   Total: 3 variantes x 2 complejidades x 100 réplicas = 600 simulaciones nuevas
   (salida: 04_datos/crudos/exp_revision_A_resumen.csv).

2. ANOVA CON EMPAREJAMIENTO POR SEMILLA (observación 6).
   A, B y C comparten semilla (misma población y demanda): las observaciones no son independientes.
   Se estima un ANOVA de bloques (semilla como bloque), se compara con el ANOVA sin bloque, se calcula un
   intervalo bootstrap del eta² remuestreando semillas, y se mide cuánto cambia el eta² de la regla entre las
   33 configuraciones del experimento de sensibilidad y las 12 del de proporción.

3. ROBUSTEZ DE LOS UMBRALES DE SOSTENIBILIDAD (observación sobre indicadores).
   Cada uno de los cinco umbrales graduables se fija en un valor más laxo, el de referencia o uno más exigente
   (3^5 = 243 combinaciones) y se recalcula la proporción de simulaciones que cumplen los seis criterios.

Uso (desde 05_analisis):
    python 14_analisis_revision.py            # corre todo (las simulaciones de A tardan unos 3 minutos)
    python 14_analisis_revision.py --sin-simular   # reutiliza exp_revision_A_resumen.csv si ya existe
Salidas: 07_tablas/revision_*.csv
"""
import argparse
import itertools
import os
import sys
import time

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from statsmodels.stats.anova import anova_lm

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(RAIZ, "02_modelo"))
from modelo_abm import simular   # noqa: E402

CRUD = os.path.join(RAIZ, "04_datos", "crudos")
TAB = os.path.join(RAIZ, "07_tablas")
ARQS, CXS = ["A", "B", "C"], ["baja", "alta"]

VARIANTES_A = {
    "A_formacion": dict(frac_entren_A=1.0),
    "A_certificacion": dict(umbral_comp_A=0.55),
    "A_igualada": dict(frac_entren_A=1.0, umbral_comp_A=0.55),
}
METRICAS = ["proveedores_activos", "utilizacion", "ingreso_mediano", "salidas_subutilizacion", "gini_ingreso",
            "calidad_recibida", "satisfaccion", "clientes_activos", "demanda_no_atendida_mes", "margen_operativo"]


def sostenible(df, c1=0.10, c2=0.65, c3=0.50, c4=0.25, c5=0.20):
    """Los seis criterios (ver 03_documentacion/criterios_sostenibilidad.md); los cinco primeros son graduables."""
    return ((df.demanda_no_atendida_mes <= c1) & (df.satisfaccion >= c2) & (df.prop_gana_sostenible >= c3)
            & (df.tasa_sobrecarga <= c4) & (df.tasa_infrautilizacion <= c5) & (df.margen_operativo > 0))


# ----------------------------------------------------------------------------- 1. descomposición de A
def simular_variantes(n_rep=100, semilla0=1000):
    filas, t0 = [], time.time()
    for nombre, P in VARIANTES_A.items():
        for cx in CXS:
            for k in range(n_rep):
                r = simular("A", cx, semilla0 + k, P=P)["resumen"]
                r["variante"] = nombre; r["replica"] = k
                filas.append(r)
            print(nombre, cx, "ok", round(time.time() - t0, 1), "s", flush=True)
    df = pd.DataFrame(filas)
    df.to_csv(os.path.join(CRUD, "exp_revision_A_resumen.csv"), index=False)
    return df


def descomposicion(var, base):
    base = base.copy()
    base["variante"] = base.arquitectura.map({"A": "A_original", "B": "B", "C": "C"})
    todo = pd.concat([base, var], ignore_index=True)
    todo["sostenible_conjunto"] = sostenible(todo)
    orden = ["A_original", "A_formacion", "A_certificacion", "A_igualada", "B", "C"]
    tab = todo.groupby(["complejidad", "variante"])[METRICAS + ["sostenible_conjunto"]].mean()
    tab = tab.reindex(pd.MultiIndex.from_product([["alta", "baja"], orden], names=["complejidad", "variante"])).reset_index()
    tab.to_csv(os.path.join(TAB, "revision_descomposicion_A.csv"), index=False)
    # parte de la brecha A_original - C que desaparece al igualar formación y certificación
    filas = []
    for cx in CXS:
        t = tab[tab.complejidad == cx].set_index("variante")
        for m in METRICAS + ["sostenible_conjunto"]:
            brecha = t.loc["A_original", m] - t.loc["C", m]
            resto = t.loc["A_igualada", m] - t.loc["C", m]
            filas.append(dict(complejidad=cx, metrica=m, A_original=t.loc["A_original", m], A_igualada=t.loc["A_igualada", m],
                              C=t.loc["C", m], brecha_A_C=brecha, brecha_restante=resto,
                              pct_brecha_por_formacion_certificacion=(1 - resto / brecha) * 100 if abs(brecha) > 1e-12 else np.nan))
    d = pd.DataFrame(filas)
    d.to_csv(os.path.join(TAB, "revision_descomposicion_A_brecha.csv"), index=False)
    return tab, d


# ----------------------------------------------------------------------------- 2. ANOVA emparejado
def eta2(tabla):
    tot = tabla.sum_sq.sum()
    return (tabla.sum_sq / tot).to_dict()


def anova_bloques(df, metricas):
    filas = []
    for m in metricas:
        d = df[["arquitectura", "complejidad", "semilla", m]].dropna().rename(columns={m: "y"})
        sin = anova_lm(smf.ols("y ~ C(arquitectura) * C(complejidad)", d).fit(), typ=2)
        con = anova_lm(smf.ols("y ~ C(arquitectura) * C(complejidad) + C(semilla)", d).fit(), typ=2)
        e_sin, e_con = eta2(sin), eta2(con)
        ss_res_con = con.loc["Residual", "sum_sq"]
        fila = dict(metrica=m)
        for term, nom in [("C(arquitectura)", "regla"), ("C(complejidad)", "complejidad"), ("C(arquitectura):C(complejidad)", "interaccion")]:
            fila[f"eta2_{nom}_sin_bloque"] = e_sin[term]
            fila[f"eta2_{nom}_con_bloque"] = e_con[term]
            fila[f"eta2parcial_{nom}_con_bloque"] = con.loc[term, "sum_sq"] / (con.loc[term, "sum_sq"] + ss_res_con)
            fila[f"F_{nom}_con_bloque"] = con.loc[term, "F"]
        fila["eta2_semilla"] = e_con["C(semilla)"]
        fila["eta2_residuo_sin_bloque"] = e_sin["Residual"]
        fila["eta2_residuo_con_bloque"] = e_con["Residual"]
        # correlación entre arquitecturas de la misma semilla (prueba de que el diseño está emparejado)
        w = d[d.complejidad == "alta"].pivot_table(index="semilla", columns="arquitectura", values="y")
        fila["corr_AB_alta"] = w["A"].corr(w["B"]); fila["corr_AC_alta"] = w["A"].corr(w["C"]); fila["corr_BC_alta"] = w["B"].corr(w["C"])
        filas.append(fila)
    out = pd.DataFrame(filas)
    out.to_csv(os.path.join(TAB, "revision_anova_bloques.csv"), index=False)
    return out


def bootstrap_eta2(df, metricas, B=1000, semilla=7):
    rng = np.random.default_rng(semilla)
    semillas = np.sort(df.semilla.unique())
    grupos = {s: g for s, g in df.groupby("semilla")}
    filas = []
    for m in metricas:
        vals = []
        for b in range(B):
            muestra = rng.choice(semillas, size=len(semillas), replace=True)
            d = pd.concat([grupos[s].assign(bloque=i) for i, s in enumerate(muestra)])[["arquitectura", "complejidad", m]].rename(columns={m: "y"})
            # eta² por sumas de cuadrados (diseño balanceado: equivale al ANOVA de tipo II)
            gm = d.y.mean(); sst = ((d.y - gm) ** 2).sum()
            ma = d.groupby("arquitectura").y.transform("mean")
            vals.append(((ma - gm) ** 2).sum() / sst)
        lo, hi = np.percentile(vals, [2.5, 97.5])
        filas.append(dict(metrica=m, eta2_regla_IC95_inf=lo, eta2_regla_IC95_sup=hi, B=B))
    out = pd.DataFrame(filas)
    out.to_csv(os.path.join(TAB, "revision_bootstrap_eta2.csv"), index=False)
    return out


def estabilidad_eta2(metricas):
    """eta² de la regla en cada configuración de los experimentos de sensibilidad (33) y proporción (12)."""
    filas = []
    se = pd.read_csv(os.path.join(CRUD, "exp_sensibilidad_resumen.csv"))
    pr = pd.read_csv(os.path.join(CRUD, "exp_proporcion_resumen.csv"))
    for origen, df, claves in [("sensibilidad", se, ["parametro", "nivel"]), ("proporcion", pr, ["complejidad", "prop_inicial"])]:
        for k, g in df.groupby(claves):
            for m in metricas:
                y = g[m]; gm = y.mean(); sst = ((y - gm) ** 2).sum()
                ssa = ((g.groupby("arquitectura")[m].transform("mean") - gm) ** 2).sum()
                filas.append(dict(experimento=origen, configuracion=str(k), metrica=m, eta2_regla=ssa / sst if sst > 0 else np.nan))
    d = pd.DataFrame(filas)
    res = d.groupby(["experimento", "metrica"]).eta2_regla.describe(percentiles=[.1, .5, .9])[["count", "min", "10%", "50%", "90%", "max"]].reset_index()
    d.to_csv(os.path.join(TAB, "revision_eta2_por_configuracion.csv"), index=False)
    res.to_csv(os.path.join(TAB, "revision_estabilidad_eta2.csv"), index=False)
    return res


# ----------------------------------------------------------------------------- 3. robustez de umbrales
NIVELES = dict(c1=[0.05, 0.10, 0.15], c2=[0.60, 0.65, 0.70], c3=[0.40, 0.50, 0.60], c4=[0.15, 0.25, 0.35], c5=[0.10, 0.20, 0.30])


def robustez_umbrales(df):
    filas = []
    for combo in itertools.product(*NIVELES.values()):
        kw = dict(zip(NIVELES, combo))
        s = sostenible(df, **kw)
        p = df.assign(s=s).groupby(["complejidad", "arquitectura"]).s.mean()
        fila = dict(kw)
        for (cx, a), v in p.items():
            fila[f"{a}_{cx}"] = v
        filas.append(fila)
    d = pd.DataFrame(filas)
    d.to_csv(os.path.join(TAB, "revision_robustez_umbrales.csv"), index=False)
    res = []
    for cx in CXS:
        res.append(dict(complejidad=cx,
                        combinaciones=len(d),
                        C_mayor_o_igual_que_A=(d[f"C_{cx}"] >= d[f"A_{cx}"]).mean(),
                        C_mayor_o_igual_que_B=(d[f"C_{cx}"] >= d[f"B_{cx}"]).mean(),
                        C_estrictamente_mayor_que_B=(d[f"C_{cx}"] > d[f"B_{cx}"]).mean(),
                        A_min=d[f"A_{cx}"].min(), A_max=d[f"A_{cx}"].max(),
                        B_min=d[f"B_{cx}"].min(), B_max=d[f"B_{cx}"].max(),
                        C_min=d[f"C_{cx}"].min(), C_max=d[f"C_{cx}"].max()))
    r = pd.DataFrame(res)
    r.to_csv(os.path.join(TAB, "revision_robustez_umbrales_resumen.csv"), index=False)
    # efecto de mover un solo umbral (los demás en referencia)
    uno = []
    ref = dict(c1=0.10, c2=0.65, c3=0.50, c4=0.25, c5=0.20)
    for k, niveles in NIVELES.items():
        for v in niveles:
            kw = dict(ref); kw[k] = v
            p = df.assign(s=sostenible(df, **kw)).groupby(["complejidad", "arquitectura"]).s.mean()
            fila = dict(umbral=k, valor=v)
            fila.update({f"{a}_{cx}": p[(cx, a)] for cx in CXS for a in ARQS})
            uno.append(fila)
    pd.DataFrame(uno).to_csv(os.path.join(TAB, "revision_umbrales_uno_a_uno.csv"), index=False)
    return r


# ----------------------------------------------------------------------------- programa
if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--sin-simular", action="store_true")
    a = ap.parse_args()
    base = pd.read_csv(os.path.join(CRUD, "exp_principal_resumen.csv"))
    ruta_var = os.path.join(CRUD, "exp_revision_A_resumen.csv")
    var = pd.read_csv(ruta_var) if (a.sin_simular and os.path.exists(ruta_var)) else simular_variantes()
    tab, brecha = descomposicion(var, base)
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
    print(tab.round(3).to_string(index=False))
    print(brecha[["complejidad", "metrica", "brecha_A_C", "brecha_restante", "pct_brecha_por_formacion_certificacion"]].round(3).to_string(index=False))
    claves = ["utilizacion", "ingreso_mediano", "gini_ingreso", "proveedores_activos", "satisfaccion", "estabilidad_prov", "margen_operativo"]
    print(anova_bloques(base, claves).round(3).T.to_string())
    print(bootstrap_eta2(base, claves).round(3).to_string(index=False))
    print(estabilidad_eta2(["utilizacion", "ingreso_mediano", "gini_ingreso", "satisfaccion", "proveedores_activos"]).round(3).to_string(index=False))
    print(robustez_umbrales(base).round(3).to_string(index=False))
