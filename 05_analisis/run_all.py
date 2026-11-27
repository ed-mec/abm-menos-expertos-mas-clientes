# -*- coding: utf-8 -*-
"""
ONE-COMMAND REPRODUCTION OF THE WHOLE PACKAGE (English deliverables)
====================================================================

    python run_all.py                  # everything: simulations, analyses, figures, documents, tests (about 25-30 min, 2 cores)
    python run_all.py --from-stored    # skip the simulations and rebuild analyses, figures and documents from the stored data
    python run_all.py --manifest-only  # only recompute MANIFEST_SHA256.txt

Run from the folder 05_analisis. Every step prints its running time; the script stops at the first failure.
Re-running the simulations overwrites 04_datos with identical results (same seeds), which the test suite then checks.
"""
import argparse
import hashlib
import os
import subprocess
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.abspath(os.path.join(AQUI, ".."))

SIMULATIONS = [
    ("Verification battery", ["01_verificacion.py"]),
    ("Main experiment (600 runs)", ["02_experimentos.py", "principal"]),
    ("Provider-share experiment (1,440 runs)", ["02_experimentos.py", "proporcion"]),
    ("Sensitivity experiment (1,980 runs)", ["02_experimentos.py", "sensibilidad"]),
    ("Factorial experiment on rule components (4,800 runs)", ["18_experimento_factorial.py"]),
    ("Full provider-month panel (600 runs)", ["22_datos_detallados.py"]),
]
ANALYSES = [
    ("Descriptive statistics and criteria", ["03_analisis.py"]),
    ("ANOVA and post hoc tables", ["08_anova_posthoc.py"]),
    ("Static tables", ["04_tablas_estaticas.py"]),
    ("Figures (Spanish labels)", ["05_figuras.py"]),
    ("Result tables", ["06_tablas_resultados.py"]),
    ("ANOVA tables and figure", ["09_tablas_figuras_anova.py"]),
    ("Individual runs versus scenario means", ["12_demo_simulacion.py", "todos"]),
    ("Revision analyses (blocked ANOVA, eta-squared stability, thresholds)", ["14_analisis_revision.py", "--sin-simular"]),
    ("Paired inference", ["19_inferencia_emparejada.py"]),
    ("Factorial analysis", ["20_analisis_factorial.py"]),
]
DOCUMENTS = [
    ("English documentation tables", ["23_tablas_documentacion_en.py"]),
    ("English figures", ["16_figuras_ingles.py"]),
    ("English manuscript", ["15_construir_manuscrito_ingles.py"]),
    ("English manuscript in the journal template", ["13_construir_plantilla_revista.py", "--lang", "en"]),
    ("Full test suite and test report", ["21_run_test_suite.py"]),
    ("English supplementary material", ["17_construir_suplemento_ingles.py"]),
]


def run(name, args):
    t0 = time.time()
    print(f"\n=== {name}: python {' '.join(args)}", flush=True)
    r = subprocess.run([sys.executable] + args, cwd=AQUI)
    if r.returncode != 0:
        sys.exit(f"FAILED: {name} (exit code {r.returncode})")
    print(f"--- done in {time.time() - t0:.0f} s", flush=True)


def manifest():
    lines = []
    for carpeta in ["04_datos", "04_datos_detallados", "02_modelo"]:
        for base, _, files in sorted(os.walk(os.path.join(RAIZ, carpeta))):
            for f in sorted(files):
                ruta = os.path.join(base, f)
                h = hashlib.sha256(open(ruta, "rb").read()).hexdigest()
                lines.append(f"{h}  {os.path.relpath(ruta, RAIZ)}")
    open(os.path.join(RAIZ, "MANIFEST_SHA256.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print(f"MANIFEST_SHA256.txt: {len(lines)} files")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--from-stored", action="store_true")
    ap.add_argument("--manifest-only", action="store_true")
    a = ap.parse_args()
    if not a.manifest_only:
        t0 = time.time()
        steps = ([] if a.from_stored else SIMULATIONS) + ANALYSES + DOCUMENTS
        for name, args in steps:
            run(name, args)
        print(f"\nAll steps completed in {(time.time() - t0) / 60:.1f} min")
    manifest()
