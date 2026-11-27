# -*- coding: utf-8 -*-
"""
DEMOSTRACIÓN DE UNA SIMULACIÓN FRENTE AL RESULTADO GENERAL DE SU EXPERIMENTO
=============================================================================

Qué hace
--------
Ejecuta UNA simulación (con una semilla concreta) para cada arquitectura (A, B y C) y la compara con el
resultado general del experimento al que pertenece, es decir, con el promedio de todas las simulaciones
guardadas del MISMO escenario (misma arquitectura, misma complejidad y, según el experimento, la misma
proporción de proveedores o el mismo valor del parámetro).

También comprueba que la simulación reproducida coincide, número por número, con la fila guardada en
04_datos/crudos/ (así se demuestra que el modelo es reproducible con la misma semilla).

Cómo se usa (desde la carpeta 05_analisis)
------------------------------------------
    python 12_demo_simulacion.py principal    --semilla 1000 --complejidad alta
    python 12_demo_simulacion.py proporcion   --semilla 2000 --complejidad alta --prop 0.05
    python 12_demo_simulacion.py sensibilidad --semilla 3000 --param cap_media=12
    python 12_demo_simulacion.py todos        # los tres casos del artículo; guarda las tablas en 07_tablas/

Opciones útiles
    --figura     guarda un PNG con las series mensuales del caso (clientes, proveedores y uso de la capacidad)
    --guardar    guarda la tabla del caso en 07_tablas/caso_<experimento>.csv (el comando «todos» siempre guarda)

Las semillas disponibles son las de cada experimento: principal 1000-1099, proporción 2000-2039 y
sensibilidad 3000-3019. Con otra semilla la simulación se ejecuta igual, pero no habrá fila guardada
con la que comprobar la coincidencia.
"""
import argparse
import os
import sys

import numpy as np
import pandas as pd

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(RAIZ, "02_modelo"))
from modelo_abm import simular, a_likert, BASE   # noqa: E402

CRUD = os.path.join(RAIZ, "04_datos", "crudos")
TAB = os.path.join(RAIZ, "07_tablas")
ARQS = ["A", "B", "C"]

# (columna del resumen, nombre para el lector, tipo de formato)
INDICADORES = [
    ("clientes_activos", "Clientes activos (mes 60)", "entero"),
    ("proveedores_activos", "Proveedores activos (mes 60)", "dec1"),
    ("utilizacion", "Uso de la capacidad de los proveedores (%)", "pct"),
    ("demanda_no_atendida_mes", "Demanda no atendida (%)", "pct"),
    ("satisfaccion", "Satisfacción del cliente (escala 1 a 5)", "likert"),
    ("ingreso_mediano", "Ingreso mediano del proveedor (u.m. por mes)", "entero"),
    ("salidas_subutilizacion", "Proveedores que salen por falta de clientes (en 60 meses)", "dec1"),
    ("margen_operativo", "Margen operativo acumulado (u.m.)", "entero"),
]

# valores por defecto de cada caso del artículo
CASOS = {
    "principal": dict(semilla=1000, complejidad="alta"),
    "proporcion": dict(semilla=2000, complejidad="alta", prop=0.05),
    "sensibilidad": dict(semilla=3000, complejidad="alta", param="cap_media=12"),
}


# ----------------------------------------------------------------------------- formato
def miles(x, dec=0):
    """Número con coma decimal y espacio como separador de miles (formato del artículo)."""
    s = f"{x:,.{dec}f}".replace(",", " ").replace(".", ",")
    return s


def transformar(valor, tipo):
    if tipo == "pct":
        return valor * 100.0
    if tipo == "likert":
        return a_likert(valor)
    return valor


def formatear(valor, tipo, es_promedio):
    v = transformar(valor, tipo)
    if tipo == "entero":
        return miles(v, 0)
    if tipo == "pct":
        return miles(v, 1)
    if tipo == "likert":
        return miles(v, 2)
    return miles(v, 1) if es_promedio else (miles(v, 0) if abs(v - round(v)) < 1e-9 else miles(v, 1))


# ----------------------------------------------------------------------------- datos guardados
def cargar(experimento):
    archivo = {"principal": "exp_principal_resumen.csv", "proporcion": "exp_proporcion_resumen.csv",
               "sensibilidad": "exp_sensibilidad_resumen.csv"}[experimento]
    return pd.read_csv(os.path.join(CRUD, archivo))


def celda(df, experimento, arq, cx, prop=None, param=None, valor=None):
    """Filas guardadas del mismo escenario (todas las réplicas)."""
    m = (df.arquitectura == arq) & (df.complejidad == cx)
    if experimento == "proporcion":
        m &= np.isclose(df.prop_inicial, prop)
    if experimento == "sensibilidad":
        m &= (df.parametro == param) & np.isclose(df.valor, valor)
    return df[m]


def ejecutar_caso(experimento, semilla, complejidad, prop=None, param=None, valor=None):
    """Corre A, B y C con la misma semilla y devuelve (tabla, notas, simulaciones)."""
    guardado = cargar(experimento)
    P = {}
    if experimento == "proporcion":
        P = dict(K0=int(round(prop * BASE["N"])))
    if experimento == "sensibilidad":
        P = {param: valor}
    resumenes, sims = {}, {}
    for a in ARQS:
        o = simular(a, complejidad, semilla, P=P)
        resumenes[a] = o["resumen"]; sims[a] = o

    filas, fuera, coincide = [], [], []
    for col, nombre, tipo in INDICADORES:
        fila = {"Indicador": nombre}
        for a in ARQS:
            cel = celda(guardado, experimento, a, complejidad, prop, param, valor)
            caso = resumenes[a][col]
            prom = cel[col].mean()
            p5, p95 = np.percentile(cel[col], [5, 95])
            fila[f"{a} caso"] = formatear(caso, tipo, False)
            fila[f"{a} prom."] = formatear(prom, tipo, True)
            if caso < p5 - 1e-12 or caso > p95 + 1e-12:
                fuera.append((a, nombre, "por encima" if caso > p95 else "por debajo"))
        filas.append(fila)

    # comprobación de reproducibilidad frente al archivo guardado
    for a in ARQS:
        cel = celda(guardado, experimento, a, complejidad, prop, param, valor)
        fila_g = cel[cel.semilla == semilla]
        if fila_g.empty:
            coincide.append((a, None)); continue
        fila_g = fila_g.iloc[0]
        ok = all(np.isclose(float(fila_g[c]), float(resumenes[a][c]), rtol=1e-9, atol=1e-9, equal_nan=True)
                 for c, _, _ in INDICADORES)
        coincide.append((a, ok))
    n_rep = len(celda(guardado, experimento, "A", complejidad, prop, param, valor))
    return pd.DataFrame(filas), dict(fuera=fuera, coincide=coincide, n_rep=n_rep, n_comp=len(INDICADORES) * 3), sims


def redactar_nota(notas):
    """Frase para el pie de la tabla del artículo: cuántas comparaciones caen en el rango habitual."""
    dentro = notas["n_comp"] - len(notas["fuera"])
    t = (f"En {dentro} de {notas['n_comp']} comparaciones el caso queda dentro del rango habitual "
         f"(entre el percentil 5 y el 95 de las {notas['n_rep']} simulaciones del mismo escenario).")
    if notas["fuera"]:
        det = "; ".join(f"{a}: {n.split(' (')[0].lower()} ({d})" for a, n, d in notas["fuera"])
        t += " Quedan fuera: " + det + "."
    return t


# ----------------------------------------------------------------------------- figura
def figura(experimento, sims, titulo, ruta):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    series = [("clientes", "Clientes activos"), ("proveedores_activos", "Proveedores activos"), ("utilizacion", "Uso de la capacidad")]
    fig, ejes = plt.subplots(1, 3, figsize=(13, 3.6))
    colores = {"A": "#c0504d", "B": "#4f81bd", "C": "#2e8b57"}
    for ax, (col, nom) in zip(ejes, series):
        for a in ARQS:
            ax.plot(sims[a]["serie"]["mes"], sims[a]["serie"][col], label=f"{a}", color=colores[a], lw=1.8)
        ax.set_title(nom, fontsize=10); ax.set_xlabel("Mes"); ax.grid(alpha=.3)
    ejes[0].legend(title="Arquitectura", fontsize=8)
    fig.suptitle(titulo, fontsize=11); fig.tight_layout()
    fig.savefig(ruta, dpi=200); plt.close(fig)


# ----------------------------------------------------------------------------- programa
def correr(experimento, semilla, complejidad, prop=None, param_txt=None, hacer_figura=False, guardar=False):
    param = valor = None
    if experimento == "sensibilidad":
        param, v = param_txt.split("="); valor = float(v)
        if float(valor).is_integer():
            valor = int(valor)
    tabla, notas, sims = ejecutar_caso(experimento, semilla, complejidad, prop, param, valor)
    if experimento == "principal":
        desc = f"experimento principal (600 simulaciones), complejidad {complejidad}"
    elif experimento == "proporcion":
        desc = f"proporción de proveedores (1 440 simulaciones), complejidad {complejidad}, {prop:.0%} de proveedores iniciales"
    else:
        desc = f"sensibilidad (1 980 simulaciones), complejidad {complejidad}, {param} = {valor}"
    print(f"\nCASO: {desc}; semilla {semilla}")
    print("«caso» = esta simulación;  «prom.» = promedio de las %d simulaciones guardadas del mismo escenario\n" % notas["n_rep"])
    print(tabla.to_string(index=False))
    print("\n" + redactar_nota(notas))
    for a, ok in notas["coincide"]:
        estado = "no hay fila guardada con esta semilla" if ok is None else ("COINCIDE con los datos guardados" if ok else "NO coincide con los datos guardados")
        print(f"  Arquitectura {a}: {estado}")
    if hacer_figura:
        ruta = os.path.join(RAIZ, "06_figuras", f"demo_{experimento}_semilla{semilla}.png")
        figura(experimento, sims, f"Una simulación ({desc}; semilla {semilla})", ruta)
        print("Figura guardada en", ruta)
    if guardar:
        os.makedirs(TAB, exist_ok=True)
        tabla.to_csv(os.path.join(TAB, f"caso_{experimento}.csv"), index=False, encoding="utf-8-sig")
        with open(os.path.join(TAB, f"caso_{experimento}_nota.txt"), "w", encoding="utf-8") as f:
            f.write(redactar_nota(notas) + "\n")
        print("Tabla guardada en", os.path.join(TAB, f"caso_{experimento}.csv"))
    return tabla, notas


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Una simulación por arquitectura frente al promedio de su experimento.")
    ap.add_argument("experimento", choices=["principal", "proporcion", "sensibilidad", "todos"])
    ap.add_argument("--semilla", type=int)
    ap.add_argument("--complejidad", choices=["baja", "alta"])
    ap.add_argument("--prop", type=float, help="proporción inicial de proveedores (solo «proporcion»): 0.01, 0.02, 0.05, 0.10, 0.20 o 0.30")
    ap.add_argument("--param", help="parámetro=valor (solo «sensibilidad»), por ejemplo cap_media=12")
    ap.add_argument("--figura", action="store_true")
    ap.add_argument("--guardar", action="store_true")
    a = ap.parse_args()
    if a.experimento == "todos":
        for exp, cfg in CASOS.items():
            correr(exp, cfg["semilla"], cfg["complejidad"], cfg.get("prop"), cfg.get("param"), a.figura, guardar=True)
    else:
        cfg = CASOS[a.experimento]
        correr(a.experimento, a.semilla if a.semilla is not None else cfg["semilla"],
               a.complejidad or cfg["complejidad"], a.prop if a.prop is not None else cfg.get("prop"),
               a.param or cfg.get("param"), a.figura, a.guardar)
