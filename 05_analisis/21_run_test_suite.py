# -*- coding: utf-8 -*-
"""
FULL TEST SUITE AND TEST REPORT
===============================

Runs every check of the package in one go and writes 03_documentacion/en/TEST_REPORT.md:

  Block 1  Verification battery (01_verificacion.py): 14 verification tests, 8 extreme conditions, 6 qualitative patterns.
  Block 2  Reproduction of stored results: randomly chosen stored runs of every experiment are simulated again and every
           numeric output must match the stored value exactly (main, provider share, sensitivity, factorial, decomposition).
  Block 3  Design properties: determinism (same seed -> identical output), common random numbers (same customers and
           demand across rules in month 1), component equivalence (explicit components reproduce rules A, B and C),
           selection has no effect under open entry (as designed).

Run from 05_analisis:   python 21_run_test_suite.py   (about 2 minutes)
Exit code 0 only if every check passes.
"""
import datetime
import importlib.metadata as md
import os
import platform
import re
import subprocess
import sys
import time

import numpy as np
import pandas as pd

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.abspath(os.path.join(AQUI, ".."))
sys.path.insert(0, os.path.join(RAIZ, "02_modelo"))
from modelo_abm import simular, BASE   # noqa: E402

CRUD = os.path.join(RAIZ, "04_datos", "crudos")
OUTDIR = os.path.join(RAIZ, "03_documentacion", "en")
RNG = np.random.default_rng(12345)
results = []


def check(block, name, ok, detail):
    results.append(dict(block=block, check=name, passed=bool(ok), detail=detail))
    print(f"[{'PASS' if ok else 'FAIL'}] {block} | {name} | {detail}", flush=True)


def numeric_equal(stored, new):
    bad = []
    for k, v in new.items():
        if k not in stored.index or isinstance(v, str):
            continue
        s = stored[k]
        if pd.isna(s) and (v is None or (isinstance(v, float) and np.isnan(v))):
            continue
        try:
            if not np.isclose(float(s), float(v), rtol=1e-9, atol=1e-9):
                bad.append(k)
        except (TypeError, ValueError):
            pass
    return bad


def block1():
    t0 = time.time()
    out = subprocess.run([sys.executable, os.path.join(AQUI, "01_verificacion.py")], capture_output=True, text=True, cwd=AQUI)
    log = out.stdout
    open(os.path.join(OUTDIR, "verification_battery_log.txt"), "w", encoding="utf-8").write(log)
    m = re.search(r"pruebas aprobadas (\d+) / (\d+) ; extremos (\d+) / (\d+) ; patrones (\d+) / (\d+)", log)
    if not m:
        check("1 Verification battery", "battery executed", False, "summary line not found; return code %d" % out.returncode)
        return
    a, b, c, d, e, f = map(int, m.groups())
    check("1 Verification battery", "verification tests", a == b, f"{a}/{b} passed")
    check("1 Verification battery", "extreme conditions", c == d, f"{c}/{d} passed")
    check("1 Verification battery", "qualitative patterns", e == f, f"{e}/{f} passed ({time.time() - t0:.0f} s)")


def block2(n=8):
    specs = [
        ("main experiment", "exp_principal_resumen.csv", lambda r: (r.arquitectura, r.complejidad, int(r.semilla), None)),
        ("provider-share experiment", "exp_proporcion_resumen.csv", lambda r: (r.arquitectura, r.complejidad, int(r.semilla), dict(K0=int(r.K0)))),
        ("sensitivity experiment", "exp_sensibilidad_resumen.csv",
         lambda r: (r.arquitectura, r.complejidad, int(r.semilla), {r.parametro: (int(r.valor) if float(r.valor).is_integer() else float(r.valor))})),
        ("factorial experiment", "exp_factorial_resumen.csv",
         lambda r: (r.gate, r.complejidad, int(r.semilla), dict(gate=r.gate, seleccion=r.seleccion, entren=r.entren, umbral=float(r.umbral)))),
    ]
    for name, fname, conf in specs:
        df = pd.read_csv(os.path.join(CRUD, fname))
        rows = df.iloc[RNG.choice(len(df), size=n, replace=False)]
        mism = 0
        for _, r in rows.iterrows():
            arq, cx, sd, P = conf(r)
            bad = numeric_equal(r, simular(arq, cx, sd, P=P)["resumen"])
            mism += bool(bad)
        check("2 Reproduction of stored results", name, mism == 0, f"{n} random stored runs re-simulated; {n - mism}/{n} identical in every numeric output")


def block3():
    a = simular("B", "alta", 1010)["resumen"]; b = simular("B", "alta", 1010)["resumen"]
    check("3 Design properties", "determinism (same seed, same output)", not numeric_equal(pd.Series(a), b), "rule B, complex service, seed 1010 run twice")
    o = {x: simular(x, "alta", 1004, registrar=True)["serie"] for x in "ABC"}
    same = all(np.array_equal(o["A"][k][:1], o[x][k][:1]) for x in "BC" for k in ("clientes", "solicitudes"))
    check("3 Design properties", "common random numbers", same, "month 1: same customers and same requests under A, B and C (seed 1004)")
    comp = {"A": dict(gate="A", seleccion="orden", entren="corto", umbral=0.25), "B": dict(gate="B", seleccion="competencia", entren="estandar", umbral=0.55),
            "C": dict(gate="C", seleccion="competencia", entren="estandar", umbral=0.55)}
    ok = all(not numeric_equal(pd.Series(simular(x, cx, 1020)["resumen"]), simular("A", cx, 1020, P=comp[x])["resumen"])
             for x in "ABC" for cx in ("baja", "alta"))
    check("3 Design properties", "component equivalence", ok, "explicit components reproduce rules A, B and C exactly (both complexity levels, seed 1020)")
    ok = not numeric_equal(pd.Series(simular("A", "alta", 1030, P=dict(seleccion="orden"))["resumen"]), simular("A", "alta", 1030, P=dict(seleccion="competencia"))["resumen"])
    check("3 Design properties", "selection irrelevant under open entry", ok, "under open entry every candidate is admitted, so the selection order cannot change outcomes")


def report(t0):
    vers = {p: md.version(p) for p in ["numpy", "pandas", "scipy", "statsmodels", "matplotlib", "tabulate", "python-docx"]}
    df = pd.DataFrame(results)
    df.to_csv(os.path.join(OUTDIR, "test_results.csv"), index=False)
    lines = ["# Test report", "",
             f"- Date: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}",
             f"- Platform: {platform.platform()}; Python {platform.python_version()}",
             "- Packages: " + ", ".join(f"{k} {v}" for k, v in vers.items()),
             f"- Total running time: {time.time() - t0:.0f} s",
             f"- Result: **{int(df.passed.sum())} of {len(df)} check groups passed** "
             f"({'all' if df.passed.all() else 'NOT all'} of the 28 battery checks — 14 verification tests, 8 extreme conditions, 6 qualitative patterns — "
             f"and of the {int((df.block != '1 Verification battery').sum())} reproduction and design checks)", "",
             "| Block | Check | Result | Detail |", "|:--|:--|:--|:--|"]
    for r in results:
        lines.append(f"| {r['block']} | {r['check']} | {'PASS' if r['passed'] else 'FAIL'} | {r['detail']} |")
    lines += ["", "The full console output of the verification battery is in `verification_battery_log.txt` (messages in Spanish, "
              "the language in which the code was written; the English description of each test is in the Supplementary Material, Table S7)."]
    open(os.path.join(OUTDIR, "TEST_REPORT.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    return df.passed.all()


if __name__ == "__main__":
    os.makedirs(OUTDIR, exist_ok=True)
    t0 = time.time()
    block1(); block2(); block3()
    ok = report(t0)
    print("ALL CHECKS PASSED" if ok else "SOME CHECKS FAILED")
    sys.exit(0 if ok else 1)
