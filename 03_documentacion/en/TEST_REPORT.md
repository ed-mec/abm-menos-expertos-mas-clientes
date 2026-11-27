# Test report

- Date: 2026-10-13 21:04
- Platform: Linux-6.18.44-fc-v114-x86_64-with-glibc2.39; Python 3.13.16
- Packages: numpy 2.5.3, pandas 3.0.5, scipy 1.18.1, statsmodels 0.15.0, matplotlib 3.11.2, tabulate 0.10.0, python-docx 1.2.0
- Total running time: 77 s
- Result: **11 of 11 check groups passed** (all of the 28 battery checks — 14 verification tests, 8 extreme conditions, 6 qualitative patterns — and of the 8 reproduction and design checks)

| Block | Check | Result | Detail |
|:--|:--|:--|:--|
| 1 Verification battery | verification tests | PASS | 14/14 passed |
| 1 Verification battery | extreme conditions | PASS | 8/8 passed |
| 1 Verification battery | qualitative patterns | PASS | 6/6 passed (72 s) |
| 2 Reproduction of stored results | main experiment | PASS | 8 random stored runs re-simulated; 8/8 identical in every numeric output |
| 2 Reproduction of stored results | provider-share experiment | PASS | 8 random stored runs re-simulated; 8/8 identical in every numeric output |
| 2 Reproduction of stored results | sensitivity experiment | PASS | 8 random stored runs re-simulated; 8/8 identical in every numeric output |
| 2 Reproduction of stored results | factorial experiment | PASS | 8 random stored runs re-simulated; 8/8 identical in every numeric output |
| 3 Design properties | determinism (same seed, same output) | PASS | rule B, complex service, seed 1010 run twice |
| 3 Design properties | common random numbers | PASS | month 1: same customers and same requests under A, B and C (seed 1004) |
| 3 Design properties | component equivalence | PASS | explicit components reproduce rules A, B and C exactly (both complexity levels, seed 1020) |
| 3 Design properties | selection irrelevant under open entry | PASS | under open entry every candidate is admitted, so the selection order cannot change outcomes |

The full console output of the verification battery is in `verification_battery_log.txt` (messages in Spanish, the language in which the code was written; the English description of each test is in the Supplementary Material, Table S7).
