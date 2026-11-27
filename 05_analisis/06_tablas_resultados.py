# -*- coding: utf-8 -*-
"""Tablas 7-12 (CSV + Markdown)."""
import os
import numpy as np
import pandas as pd

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
LIMP = os.path.join(RAIZ, "04_datos", "limpios"); TAB = os.path.join(RAIZ, "07_tablas")
res = pd.read_csv(os.path.join(LIMP, "exp_principal_resumen_limpio.csv"))
comp = pd.read_csv(os.path.join(TAB, "comparaciones_principal.csv"))
pr = pd.read_csv(os.path.join(LIMP, "exp_proporcion_resumen_limpio.csv"))
dd = pd.read_csv(os.path.join(TAB, "diferencia_de_diferencias_complejidad.csv"))
sd = pd.read_csv(os.path.join(TAB, "sensibilidad_diferencias.csv"))

ETQ = {
    "clientes_activos": ("Clientes activos (mes 60)", 0), "prop_atendida": ("Proporción atendida", 3), "demanda_no_atendida_mes": ("Demanda no atendida en el mes", 3),
    "demanda_insatisfecha": ("Demanda abandonada (proporción)", 3), "espera_prom": ("Espera promedio (meses)", 3), "calidad_recibida": ("Calidad recibida", 3),
    "satisfaccion": ("Satisfacción", 3), "tasa_recompra": ("Tasa de recompra", 3), "tasa_referencia": ("Referencias por cliente-mes", 3),
    "tasa_churn_cliente": ("Abandono de clientes por mes", 3), "tasa_cambio_prov": ("Cambio de proveedor por solicitud", 3),
    "proveedores_activos": ("Proveedores activos (mes 60)", 1), "clientes_por_proveedor": ("Clientes por proveedor", 1), "utilizacion": ("Utilización", 3),
    "tasa_sobrecarga": ("Proveedor-meses sobrecargados", 3), "tasa_infrautilizacion": ("Proveedor-meses infrautilizados", 3),
    "ingreso_mediano": ("Ingreso mediano del proveedor (u.m./mes)", 0), "prop_gana_sostenible": ("Proveedores con ingreso sostenible", 3),
    "salidas_subutilizacion": ("Salidas por subutilización", 1), "salidas_sobrecarga": ("Salidas por sobrecarga", 1), "salidas_otra": ("Salidas por otras causas", 1),
    "ingresos_proveedores_nuevos": ("Ingresos de proveedores nuevos", 1), "tasa_acceso": ("Tasa de acceso (ingresos/postulantes)", 3),
    "antiguedad_prom": ("Antigüedad media (meses)", 1),
    "margen_operativo": ("Margen operativo acumulado (u.m.)", 0), "ingresos_plataforma": ("Ingresos de la plataforma (u.m.)", 0), "gasto_entrenamiento": ("Gasto en entrenamiento (u.m.)", 0),
    "gasto_referencias": ("Gasto en referencias (u.m.)", 0), "crecimiento_clientes": ("Crecimiento de clientes (final/inicial)", 2), "estabilidad_prov": ("Inestabilidad de proveedores (CV, meses 37-60)", 3),
    "tasa_reemplazo": ("Tasa de reemplazo (ingresos/K0)", 2), "prop_crec_por_referencias": ("Crecimiento atribuible a referencias", 3),
    "gini_ingreso": ("Gini del ingreso", 3), "top10_ingreso": ("Participación del 10% superior", 3), "concentracion_clientes": ("Concentración de servicios (10% superior)", 3),
    "sostenible_conjunto": ("Simulaciones sostenibles (criterios conjuntos)", 3),
}


def fmt(x, dec):
    return f"{x:.{dec}f}" if dec > 0 else f"{x:,.0f}"


def tabla(mets, nombre):
    filas = []
    for m in mets:
        et, dec = ETQ[m]
        for cx in ["alta", "baja"]:
            d = res[res.complejidad == cx]
            fila = {"Métrica": et, "Complejidad": cx}
            for a in "ABC":
                x = d[d.arquitectura == a][m].astype(float)
                fila[a] = f"{fmt(x.mean(), dec)} ({fmt(x.quantile(.05), dec)}–{fmt(x.quantile(.95), dec)})"
            c = comp[(comp.complejidad == cx) & (comp.metrica == m)]
            if len(c):
                fila["ε² (KW)"] = f"{c.kw_epsilon2.iloc[0]:.2f}"
            else:
                fila["ε² (KW)"] = "—"
            filas.append(fila)
    df = pd.DataFrame(filas)
    df.to_csv(os.path.join(TAB, nombre + ".csv"), index=False, encoding="utf-8-sig")
    return df


t7 = tabla(["clientes_activos", "prop_atendida", "demanda_no_atendida_mes", "espera_prom", "calidad_recibida", "satisfaccion", "tasa_recompra", "tasa_referencia",
            "tasa_churn_cliente", "tasa_cambio_prov"], "tabla_07")
t8 = tabla(["proveedores_activos", "clientes_por_proveedor", "utilizacion", "tasa_sobrecarga", "tasa_infrautilizacion", "ingreso_mediano", "prop_gana_sostenible",
            "salidas_subutilizacion", "salidas_sobrecarga", "salidas_otra", "ingresos_proveedores_nuevos", "tasa_acceso", "gini_ingreso", "top10_ingreso"], "tabla_08")
t9 = tabla(["ingresos_plataforma", "gasto_entrenamiento", "gasto_referencias", "margen_operativo", "crecimiento_clientes", "estabilidad_prov", "prop_crec_por_referencias",
            "sostenible_conjunto"], "tabla_09")

# ---------------- Tabla 10: proporción (complejidad alta y baja; formato largo) ----------------
filas = []
for cx in ["alta", "baja"]:
    for a in "ABC":
        for p_ in sorted(pr.prop_inicial.unique()):
            d = pr[(pr.complejidad == cx) & (pr.arquitectura == a) & (pr.prop_inicial == p_)]
            z = d.zona.value_counts(normalize=True)
            zd = z.idxmax()
            filas.append({"Complejidad": cx, "Arquitectura": a, "Proporción inicial": f"{int(round(p_*100))}% (K0={int(d.K0.iloc[0])})",
                          "Zona dominante (% sim.)": f"{zd} ({100*z.max():.0f}%)",
                          "Satisfacción": f"{d.satisfaccion.mean():.3f}", "Ingreso mediano": f"{d.ingreso_mediano.mean():.0f}",
                          "Utilización": f"{d.utilizacion.mean():.2f}", "No atendida": f"{d.demanda_no_atendida_mes.mean():.3f}",
                          "Infrautilización": f"{d.tasa_infrautilizacion.mean():.2f}", "Margen (miles)": f"{d.margen_operativo.mean()/1000:.1f}",
                          "Sostenibles": f"{d.sostenible_conjunto.astype(float).mean():.2f}"})
t10 = pd.DataFrame(filas); t10.to_csv(os.path.join(TAB, "tabla_10.csv"), index=False, encoding="utf-8-sig")

# ---------------- Tabla 11: complejidad ----------------
mets = ["satisfaccion", "calidad_recibida", "utilizacion", "ingreso_mediano", "demanda_no_atendida_mes", "clientes_activos", "margen_operativo", "tasa_recompra", "prop_gana_sostenible"]
filas = []
for m in mets:
    et, dec = ETQ[m]
    for cmp_ in ["B - A", "C - A", "C - B"]:
        r = dd[(dd.metrica == m) & (dd.comparacion == cmp_)].iloc[0]
        dec2 = max(dec, 2) if dec < 3 else dec
        star = "*" if (r.ic95_inf > 0 or r.ic95_sup < 0) else ""
        filas.append({"Métrica": et, "Comparación": cmp_, "Diferencia (alta)": f"{r.dif_alta:+,.{dec2 if dec else 0}f}", "Diferencia (baja)": f"{r.dif_baja:+,.{dec2 if dec else 0}f}",
                      "Diferencia de diferencias (alta − baja)": f"{r.dif_de_difs:+,.{dec2 if dec else 0}f}{star}", "IC 95%": f"[{r.ic95_inf:+,.{dec2 if dec else 0}f}; {r.ic95_sup:+,.{dec2 if dec else 0}f}]"})
t11 = pd.DataFrame(filas); t11.to_csv(os.path.join(TAB, "tabla_11.csv"), index=False, encoding="utf-8-sig")

# ---------------- Tabla 12: sensibilidad ----------------
NOMBRES = {"nivel_demanda": "Nivel de demanda", "tasa_organica": "Crecimiento orgánico de clientes", "cap_media": "Capacidad del proveedor", "mult_lam": "Efecto de aprendizaje",
           "mult_kappa": "Penalización por sobrecarga", "efect_entren": "Efectividad del entrenamiento", "umbral_comp": "Umbral de competencia", "umbral_demanda_C": "Umbral de demanda (C)",
           "prob_ref": "Probabilidad de referencia", "interes": "Interés en ser proveedor*", "rep_nuevo": "Reputación inicial de nuevos*"}
VAL = {}
filas = []
def celda(par, metrica, comp_, dec):
    out = []
    for niv in ["bajo", "base", "alto"]:
        r = sd[(sd.parametro == par) & (sd.nivel == niv) & (sd.metrica == metrica) & (sd.comparacion == comp_)]
        if r.empty: out.append("—"); continue
        r = r.iloc[0]
        s = f"{r.dif_media:+.{dec}f}" if dec else f"{r.dif_media:+,.0f}"
        if r.ic95_inf > 0 or r.ic95_sup < 0: s += "†"
        out.append(s)
    return " / ".join(out)
for par in NOMBRES:
    vals = sd[(sd.parametro == par)].drop_duplicates("nivel").set_index("nivel").valor
    filas.append({"Parámetro": NOMBRES[par], "Valores (bajo/base/alto)": " / ".join(str(vals[n]) for n in ["bajo", "base", "alto"]),
                  "Satisfacción C−A": celda(par, "satisfaccion", "C - A", 3), "Satisfacción C−B": celda(par, "satisfaccion", "C - B", 3),
                  "Satisfacción B−A": celda(par, "satisfaccion", "B - A", 3),
                  "Ingreso mediano C−B": celda(par, "ingreso_mediano", "C - B", 0), "Sostenibles C−A": celda(par, "sostenible_conjunto", "C - A", 2)})
t12 = pd.DataFrame(filas); t12.to_csv(os.path.join(TAB, "tabla_12.csv"), index=False, encoding="utf-8-sig")

for n, t in [(7, t7), (8, t8), (9, t9), (10, t10), (11, t11), (12, t12)]:
    with open(os.path.join(TAB, f"tabla_{n:02d}.md"), "w", encoding="utf-8") as f:
        f.write(t.to_markdown(index=False))
print("tablas 7-12 listas")
# ---------------- Versiones reducidas para el cuerpo del artículo ----------------
tabla(["clientes_activos", "demanda_no_atendida_mes", "espera_prom", "calidad_recibida", "satisfaccion", "tasa_recompra", "tasa_referencia", "tasa_churn_cliente"], "tabla_07_reducida")
tabla(["ingresos_plataforma", "gasto_entrenamiento", "margen_operativo", "crecimiento_clientes", "sostenible_conjunto"], "tabla_09_reducida")
_keep = [ETQ[m][0] for m in ["satisfaccion", "calidad_recibida", "ingreso_mediano", "clientes_activos", "margen_operativo"]]
t11.loc[t11["Métrica"].isin(_keep)].to_csv(os.path.join(TAB, "tabla_11_reducida.csv"), index=False, encoding="utf-8-sig")
print("tablas reducidas listas")

