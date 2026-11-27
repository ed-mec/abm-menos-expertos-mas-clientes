# -*- coding: utf-8 -*-
"""
FACTORIAL EXPERIMENT ON THE COMPONENTS OF THE ENTRY RULE (added in the revision)
================================================================================

The three architectures differ in four components. To identify the causal effect of each one (within the model),
every combination is simulated with common random numbers:

    gate      supply control            A = open, B = fixed core (K0), C = conditioned on demand pressure
    seleccion candidate selection       "orden" (order of application) or "competencia" (highest initial competence)
    entren    training length           "corto" (35% of standard) or "estandar"
    umbral    certification threshold   0.25 or 0.55

3 x 2 x 2 x 2 = 24 configurations x 2 complexity levels x 100 replications (seeds 1000-1099) = 4,800 runs.
Configurations (A, orden, corto, 0.25), (B, competencia, estandar, 0.55) and (C, competencia, estandar, 0.55) reproduce
the original rules A, B and C exactly (same seeds as the main experiment).

Output: 04_datos/crudos/exp_factorial_resumen.csv      Run from 05_analisis:  python 18_experimento_factorial.py [--procesos 4]
"""
import argparse
import itertools
import os
import sys
import time
from multiprocessing import Pool

import pandas as pd

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(RAIZ, "02_modelo"))
from modelo_abm import simular   # noqa: E402

CRUD = os.path.join(RAIZ, "04_datos", "crudos")
GATES, SELS, ENTS, UMBS, CXS = ["A", "B", "C"], ["orden", "competencia"], ["corto", "estandar"], [0.25, 0.55], ["baja", "alta"]


def una(args):
    gate, sel, ent, umb, cx, semilla = args
    r = simular(gate, cx, semilla, P=dict(gate=gate, seleccion=sel, entren=ent, umbral=umb))["resumen"]
    r.update(gate=gate, seleccion=sel, entren=ent, umbral=umb, replica=semilla - 1000)
    return r


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--replicas", type=int, default=100)
    ap.add_argument("--procesos", type=int, default=os.cpu_count() or 1)
    a = ap.parse_args()
    tareas = [(g, s, e, u, cx, 1000 + k) for g, s, e, u in itertools.product(GATES, SELS, ENTS, UMBS) for cx in CXS for k in range(a.replicas)]
    t0 = time.time()
    with Pool(a.procesos) as pool:
        filas = pool.map(una, tareas, chunksize=20)
    pd.DataFrame(filas).to_csv(os.path.join(CRUD, "exp_factorial_resumen.csv"), index=False)
    print(f"{len(filas)} runs in {time.time() - t0:.0f} s")
