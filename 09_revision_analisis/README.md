# Revision DTR 45 – new analysis scripts / Scripts del nuevo análisis

All scripts read data already stored in the replication package; no simulation is rerun.
Todos los scripts leen datos ya guardados en el paquete; no se vuelve a simular.

| File | Purpose |
|---|---|
| `temporal_analysis_v2.py` | Monthly operating zones and milestones of the 600 main-experiment runs (Figure 6, Table S33). `python3 -I temporal_analysis_v2.py <package_root> <out_dir>` |
| `fig_temporal.py` | Draws Figure 6 from the outputs above. `python3 -I fig_temporal.py <out_dir> <fig_dir>` |
| `build_supp_tables.py` | Builds Tables S33, S34 and S35 (CSV). `python3 -I build_supp_tables.py <package_root> <out_dir_of_temporal> <out_dir>` |
| `build_round2.py` | Second round: extended Tables S34 and S35, new Tables S36 (Wilson intervals of sustainable shares) and S37 (referral-probability sensitivity), Figure S12. `python3 -I build_round2.py <package_root> <tables_dir> <fig_dir>` |
| `verify_numbers.py`, `verify_more.py` | Audit checks of manuscript numbers against stored data (Table 3, zones, H3/H5/H6, thresholds, Figure 5 filter, income risk). |
| `figure_monthly_zones.png/.svg` | New Figure 6 (300 dpi PNG and SVG). |
| `table_S33_*.csv` … `table_S37_*.csv`, `figure_S12_*` | New supplementary tables and figure. |

Suggested location in the package: `05_analisis/` (scripts), `06_figuras/en/` (figure), `07_tablas/` (CSV).
Requirements: same as `05_analisis/requirements.txt` (numpy, pandas, scipy, matplotlib).
