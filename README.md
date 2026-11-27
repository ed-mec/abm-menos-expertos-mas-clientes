# Fewer experts, more customers: an agent-based model of sustainable network organizations

Replication package of the article. Every result comes from a single agent-based model implemented in Python (`02_modelo/modelo_abm.py`). Parameters are model assumptions, not values calibrated with empirical data.

## Contents

| Folder | Content |
|:--|:--|
| `01_manuscrito/` | **`manuscript_journal_format_en.docx`** (and `.pdf`): the article in the journal template (about 7,200 words in total, 5 tables, 7 figures). `manuscript_en.docx`: the same text without the template. `response_to_reviewers.docx`: point-by-point response to the editorial evaluation. `manuscript_base_en.md`: source text. `plantilla_revista.docx`: journal template. |
| `02_modelo/` | `modelo_abm.py` (the model; function `simular(rule, complexity, seed, P)`), `experiment_configuration.json` (design of the four experiments). |
| `03_documentacion/en/` | English documentation: `ODD_protocol.md`, `EXECUTION_GUIDE.md` (and `.docx`), `DATA_DICTIONARY.md`, `TEST_REPORT.md`, `verification_battery_log.txt`, and the documentation tables (roles, agents, parameter dictionary, role transitions, entry-rule components, sustainability criteria, verification log, extreme conditions, qualitative patterns, test results) as CSV files. The files directly in `03_documentacion/` are the Spanish source tables read by the scripts. |
| `04_datos/crudos/` | Raw results of every experiment (one row per run) and detailed records (monthly series, role transitions, provider summaries, customer events). |
| `04_datos/detallados/` | Provider-month panel for all 600 runs of the main experiment. |
| `04_datos/limpios/` | Run summaries with the six sustainability criteria. |
| `05_analisis/` | Scripts (numbered by pipeline step), `run_all.py`, `requirements.txt`. |
| `06_figuras/en/` | Figures with English labels (PNG 300 dpi and SVG with editable text), used by the manuscript and the supplementary material. `05_figuras.py` first draws them with the code's Spanish labels and `16_figuras_ingles.py` relabels them in English. |
| `07_tablas/` | Analysis tables (CSV). |
| `08_suplementario/` | **`supplementary_material.docx`** (and `.md`): Parts A–H, Tables S1–S32, Figures S1–S11. |
| `MANIFEST_SHA256.txt` | SHA-256 checksums of every data and model file. |

## Experiments

| Experiment | Design | Runs | Seeds |
|:--|:--|:--|:--|
| Main | 3 rules × 2 complexity levels × 100 replications | 600 | 1000–1099 |
| Provider share | 6 initial shares × 3 rules × 2 complexity levels × 40 | 1,440 | 2000–2039 |
| Sensitivity | 11 parameters × 3 levels × 3 rules × 20 (complex service) | 1,980 | 3000–3019 |
| Factorial on rule components | supply control (3) × selection (2) × training (2) × certification threshold (2) × 2 complexity levels × 100 | 4,800 | 1000–1099 |
| **Total** | | **8,820** | |

All configurations use common random numbers: runs with the same seed share the population and the demand draws.

## Reproduction

Requirements: Python 3.12 or later and the packages in `05_analisis/requirements.txt` (exact versions used are pinned); pandoc 3.x to build the Word documents; LibreOffice only for PDF copies. From `05_analisis/`:

```
pip install -r requirements.txt
python 21_run_test_suite.py       # full test suite (about 80 s); writes 03_documentacion/en/TEST_REPORT.md
python run_all.py --from-stored   # rebuild every analysis, figure and document from the stored data
python run_all.py                 # rerun every simulation as well (about 30 min with 2 cores)
```

Pipeline (what `run_all.py` executes, in order):

| Step | Script | Output |
|:--|:--|:--|
| Verification battery | `01_verificacion.py` | 14 tests, 8 extreme conditions, 6 qualitative patterns |
| Experiments | `02_experimentos.py principal / proporcion / sensibilidad`, `18_experimento_factorial.py`, `22_datos_detallados.py` | `04_datos/` |
| Descriptive analysis | `03_analisis.py`, `08_anova_posthoc.py`, `04_tablas_estaticas.py`, `06_tablas_resultados.py`, `09_tablas_figuras_anova.py`, `12_demo_simulacion.py todos` | `07_tablas/` |
| Revision analyses | `14_analisis_revision.py` (blocked ANOVA, η² stability, thresholds), `19_inferencia_emparejada.py` (paired inference), `20_analisis_factorial.py` (factorial effects) | `07_tablas/revision_*`, `inference_*`, `factorial_*` |
| Figures | `05_figuras.py` (Spanish labels), `16_figuras_ingles.py` (English labels) | `06_figuras/`, `06_figuras/en/` |
| Documents | `23_tablas_documentacion_en.py`, `15_construir_manuscrito_ingles.py`, `13_construir_plantilla_revista.py --lang en`, `17_construir_suplemento_ingles.py` | manuscript and supplementary material |
| Tests | `21_run_test_suite.py` | `TEST_REPORT.md` |

The model is deterministic given the pair (seed, parameters). The test suite re-simulates randomly chosen stored runs of every experiment and requires every numeric output to match exactly; the latest execution passed every check (`03_documentacion/en/TEST_REPORT.md`).

## Language of the code

The code (variable names, comments and console messages) was written in Spanish. Every file, column and parameter is documented in English in `03_documentacion/en/` (data dictionary, parameter dictionary, ODD protocol and execution guide). Scripts `07_construir_manuscrito.py`, `10_construir_suplemento.py` and `11_construir_latex.py` built the earlier Spanish version of the article; that version is not part of this package and these scripts are not needed to reproduce the English deliverables.

## Main code identifiers

`arquitectura` rule (A, B, C); `complejidad` complexity (`baja` simple, `alta` complex); `semilla` seed; `gate` supply control; `seleccion` selection (`orden` order of application, `competencia` competence); `entren` training (`corto` short, `estandar` standard); `umbral` certification threshold; `satisfaccion` satisfaction (0–1); `utilizacion` capacity use; `ingreso_mediano` median provider income; `salidas_subutilizacion` exits for lack of customers; `margen_operativo` operating margin; `sostenible_conjunto` all six sustainability criteria met.

## Data availability

Code and data will be deposited in a public repository with a persistent identifier upon acceptance; until then they are provided to editors and reviewers with the submission. No data on real people were used.
