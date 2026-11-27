# Execution guide

This guide explains which part of the code to run, and how to configure it, to reproduce each experiment of the article or to run new ones with a different number of simulations. No programming is needed: copy the commands into a terminal.

## 1. Set-up (once)

1. Install Python 3.12 or later.
2. Open a terminal in the package folder and create an environment with the required libraries:

```
python -m venv .venv
.venv\Scripts\activate          # Windows;  macOS/Linux: source .venv/bin/activate
pip install -r 05_analisis/requirements.txt
```

3. Move to the scripts folder. **Every command in this guide is run from there:**

```
cd 05_analisis
```

Pandoc 3.x is needed only to build the Word documents, and LibreOffice only to export PDF copies.

## 2. Folder map

| Folder or file | Purpose |
|---|---|
| `02_modelo/modelo_abm.py` | The model. It contains `BASE` (general parameters), `COMPLEJIDAD` (simple or complex service) and the function `simular(...)`, which runs one 60-month simulation. |
| `02_modelo/experiment_configuration.json` | Design of the four experiments (rules, levels, replications, seeds). |
| `05_analisis/02_experimentos.py` | Runs the main, provider-share and sensitivity experiments. |
| `05_analisis/18_experimento_factorial.py` | Runs the factorial experiment on the components of the entry rule. |
| `05_analisis/12_demo_simulacion.py` | Runs **one** simulation per rule and compares it with the mean of its experiment. |
| `05_analisis/21_run_test_suite.py` | Runs every verification and reproduction check and writes `03_documentacion/en/TEST_REPORT.md`. |
| `05_analisis/run_all.py` | Reproduces the whole package in one command. |
| `04_datos/` | Stored results (see `03_documentacion/en/DATA_DICTIONARY.md`). |

## 3. Minimal vocabulary

- **Rule** (`arquitectura`): `A` universal entry, `B` fixed expert core, `C` entry conditioned on competence and demand.
- **Complexity** (`complejidad`): `baja` (simple service) or `alta` (complex service).
- **Seed** (`semilla`): the number that fixes the randomness of a run. Same seed and same parameters give an identical result. Rules run with the same seed face the same population and the same demand.
- **Replication**: a run repeated with another seed. Replication *k* uses seed `first seed + k`.
- **Satisfaction**: the model computes it between 0 and 1; the article reports it on a 1–5 scale as **1 + 4 × satisfaction**.

## 4. The four experiments of the article

| Experiment | What varies | Replications | Runs | Seeds | Command |
|---|---|---|---|---|---|
| Main | 3 rules × 2 complexity levels | 100 | **600** | 1000–1099 | `python 02_experimentos.py principal` |
| Provider share | 6 initial shares (1, 2, 5, 10, 20, 30%) × 3 rules × 2 complexity levels | 40 | **1,440** | 2000–2039 | `python 02_experimentos.py proporcion` |
| Sensitivity | 11 parameters × 3 levels × 3 rules, complex service | 20 | **1,980** | 3000–3019 | `python 02_experimentos.py sensibilidad` |
| Factorial | supply control (3) × selection (2) × training (2) × threshold (2) × 2 complexity levels | 100 | **4,800** | 1000–1099 | `python 18_experimento_factorial.py` |

Approximate running time on an ordinary computer: 0.1 to 0.25 seconds per run; about 2 minutes for the main experiment, 3–4 minutes for the provider-share and sensitivity experiments and 3–4 minutes for the factorial experiment with two processor cores (`--procesos` sets the number of cores).

> **Caution:** by default results are written to `04_datos/crudos/` and **replace** the stored data (with identical values if the seeds are unchanged). For trials, use `--salida` (Section 6).

## 5. Changing the number of simulations

The number of runs is the number of combinations times the replications. Options of `02_experimentos.py` (all optional):

| Option | Effect |
|---|---|
| `--replicas N` | Replications per scenario; the most direct way to change the number of runs. |
| `--semilla0 N` | First seed; another first seed gives another sample of populations. |
| `--arquitecturas A B C` | Only the rules listed. |
| `--complejidad baja alta` | Only the complexity levels listed (sensitivity uses one level; complex by default). |
| `--proporciones 0.05 0.30` | Only these initial shares (provider-share experiment). |
| `--parametros cap_media prob_ref` | Only these parameters (sensitivity). Valid names: `nivel_demanda`, `tasa_organica`, `cap_media`, `mult_lam`, `mult_kappa`, `efect_entren`, `umbral_comp`, `umbral_demanda_C`, `prob_ref`, `interes`, `rep_nuevo`. |
| `--registradas N` | Main experiment: replications that also store the detailed provider-month and customer records (default 10). |
| `--salida FOLDER` | Where to write the results. |

`18_experimento_factorial.py` accepts `--replicas N` and `--procesos N`.

Examples: main experiment with 30 replications, 3 × 2 × 30 = **180** runs: `python 02_experimentos.py principal --replicas 30`. Provider share with 5% and 30% only and 20 replications, 2 × 3 × 2 × 20 = **240** runs: `python 02_experimentos.py proporcion --replicas 20 --proporciones 0.05 0.30`.

## 6. A quick trial that does not touch the stored data

```
python 02_experimentos.py principal --replicas 5 --registradas 0 --salida ../04_datos/trial
```

This runs 5 × 6 = 30 simulations in a few seconds and writes `exp_principal_resumen.csv` to `04_datos/trial/`. Each row is a run; the columns are the indicators described in the data dictionary.

## 7. A single simulation

**With the demonstration script** (compares the run with the mean of its experiment and checks that it reproduces the stored data):

```
python 12_demo_simulacion.py principal --semilla 1000 --complejidad alta
python 12_demo_simulacion.py todos          # the three cases of the supplementary material
```

**Directly from Python**, for any combination:

```python
import sys
sys.path.insert(0, "../02_modelo")              # from the folder 05_analisis
from modelo_abm import simular, a_likert
import pandas as pd

o = simular("C", "alta", 1000)                   # rule, complexity, seed
print(o["resumen"]["proveedores_activos"])       # final indicators (one number per indicator)
print(a_likert(o["resumen"]["satisfaccion"]))    # satisfaction on the 1-5 scale
print(pd.DataFrame(o["serie"]).head())           # month-by-month evolution
```

The fourth argument `P` changes parameters for that run only (it takes precedence over `BASE` and `COMPLEJIDAD`):

```python
o = simular("B", "alta", 1000, P=dict(cap_media=12, K0=25))
```

The components of the entry rule can be set individually; for example, universal entry with the training and certification of B and C:

```python
o = simular("A", "alta", 1000, P=dict(gate="A", seleccion="orden", entren="estandar", umbral=0.55))
```

## 8. Changing model parameters permanently

Edit the dictionaries `BASE` or `COMPLEJIDAD` in `02_modelo/modelo_abm.py`; every parameter has a comment explaining its role (Table S3 lists them in English). Changing `BASE` moves every experiment to another scenario, so results will no longer match the article; to compare with the article, use `P` or the options of Section 5 instead.

## 9. Tests, analyses and documents

```
python 21_run_test_suite.py       # full test suite (about 80 s); exit code 0 only if every check passes
python run_all.py --from-stored   # rebuild every analysis, figure and document from the stored data
python run_all.py                 # also rerun every simulation (about 30 min)
```

The English deliverables are written to `01_manuscrito/manuscript_journal_format_en.docx`, `08_suplementario/supplementary_material.docx` and `03_documentacion/en/`.

## 10. Frequent problems

| Symptom | Cause and solution |
|---|---|
| `ModuleNotFoundError` | A library is missing: `pip install -r requirements.txt`. |
| The demonstration script reports "NO coincide" (does not match) | `BASE`, `COMPLEJIDAD` or the model were changed, or another seed or parameters were used. With the original model the match is exact. |
| The stored results changed | An experiment was run with modified parameters without `--salida`. Restore the original package. |
| It takes too long | Use a smaller `--replicas`, `--registradas 0`, or more processes for the factorial experiment. |
