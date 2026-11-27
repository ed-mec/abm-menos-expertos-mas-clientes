# -*- coding: utf-8 -*-
"""
DETAILED PROVIDER-MONTH PANEL FOR ALL 600 RUNS OF THE MAIN EXPERIMENT (added in the revision)
============================================================================================

The main experiment stores provider-month records only for the first 10 replications of each scenario (to keep the
package small). This script regenerates the complete panel for all 100 replications (3 rules x 2 complexity levels x
seeds 1000-1099) with exactly the same model and seeds; the first 10 replications coincide with the stored ones.

Output: 04_datos/detallados/main_provider_month_all_runs.csv.gz   (one row per provider and month)
Columns are documented in 03_documentacion/en/DATA_DICTIONARY.md.
Run from 05_analisis:  python 22_datos_detallados.py
"""
import os
import sys
from multiprocessing import Pool

import pandas as pd

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(RAIZ, "02_modelo"))
from modelo_abm import simular   # noqa: E402

COLS = ["arquitectura", "complejidad", "semilla", "mes", "id_agente", "mes_ingreso", "competencia_base", "experiencia_acum",
        "capacidad", "demanda_asignada", "servicios", "utilizacion", "sobrecarga_exceso", "calidad", "reputacion", "ingreso_mes",
        "ingreso_acum", "sale_este_mes", "causa_salida"]


def una(args):
    a, cx, sd = args
    o = simular(a, cx, sd, registrar=True)
    return [(a, cx, sd) + tuple(row) for row in o["prov_mes"]]


if __name__ == "__main__":
    tareas = [(a, cx, 1000 + k) for cx in ("baja", "alta") for a in "ABC" for k in range(100)]
    with Pool(os.cpu_count() or 1) as pool:
        partes = pool.map(una, tareas, chunksize=10)
    filas = [f for p in partes for f in p]
    out = os.path.join(RAIZ, "04_datos", "detallados")
    os.makedirs(out, exist_ok=True)
    pd.DataFrame(filas, columns=COLS).to_csv(os.path.join(out, "main_provider_month_all_runs.csv.gz"), index=False, compression="gzip")
    print(len(filas), "provider-month rows")
