# Website Defacement Detection — Multimodal Change-Point Framework

Runnable implementation of the experiments in the thesis: a synthetic six-channel benchmark,
four change-point detectors (CUSUM, ADWIN, PELT-RBF, sliding-window Kernel-MMD), k-of-4
detector agreement, and the k-of-4 / warm-up sensitivity analyses — with a web UI.

## Quick start (UI)
Requires Python 3.10+.

| System | Command |
|---|---|
| Windows | double-click `run.bat` |
| Linux / macOS | `./run.sh` |
| Manual | `pip install -r requirements.txt` then `streamlit run app.py` |

The browser opens at http://localhost:8501.

## UI tabs
1. **Single trial** – pick a scenario (S1–S4, CTRL) and trial; see the six channels, the fused signal, every detector's alarms and the k-of-4 alarm, with detection delay.
2. **Benchmark** – run all detectors on N trials per scenario; Tables 5.1 / 5.2 style results and recall by scenario.
3. **k-of-4 sensitivity** – precision/recall for k = 1…4.
4. **Warm-up sensitivity** – 10 / 20 / 30 / 50 observations.
5. **Saved results** – full-size results from the command-line scripts.
All thresholds, warm-up, tolerance, noise and seed are adjustable from the sidebar.

## Command line (full size: 200 change trials + 50 controls)
Run the scripts in this order:
```
python run_experiment.py          # ~2 min  -> results/table_5_1_*.csv, table_5_2_*.csv, scenario_recall.csv
python sensitivity.py             # ~2 min  -> results/figure_5_1_agreement.png
python warmup_sensitivity.py      # ~8 min  -> results/table_5_3_warmup.csv, figure_5_2_warmup.png
python extra_analysis.py          # ~25 min -> counts, scenario detail, alarm log, PELT localisation,
                                  #            paired delays, ten repeated runs
python dilution_analysis.py       # ~6 min  -> channel-dilution check
```
Times are for a two-core machine. `requirements.txt` pins the package versions used for the
reported results.

## Output files (results/)
| File | Content |
|---|---|
| `table_5_1_detectors.csv`, `table_5_2_agreement.csv`, `table_5_3_warmup.csv`, `scenario_recall.csv` | main tables |
| `counts.csv` | TP, FP, FN and monitored intervals |
| `scenario_detail.csv` | matched, missed, false alarms and delay by scenario |
| `alarm_log.csv` | every detector vote and ensemble alarm, with its matching status |
| `per_trial_alarms.csv` | alarm times of each detector in each trial |
| `pelt_localisation.csv`, `paired_delay.csv` | PELT breakpoint location; delays on shared events |
| `seeds_summary.csv`, `seeds_per_run.csv` | ten repeated runs |
| `channel_dilution_recall.csv`, `channel_dilution_false_alarms.csv` | channel-dilution check |
| `config_used.json` | settings of the reported run |

## Files
| File | Role |
|---|---|
| `config.py` | all parameters (marked DESIGN, DEFAULT or TUNED, see thesis Section 3.6) |
| `generate_data.py` | synthetic benchmark S1–S4 + controls |
| `detectors.py` | CUSUM, ADWIN (River), PELT (ruptures, RBF), Kernel-MMD, k-of-4 |
| `evaluation.py` | matching protocol, precision/recall/F1/FAR per 1000/mean delay |
| `pipeline.py` | shared experiment code |
| `run_experiment.py`, `sensitivity.py`, `warmup_sensitivity.py` | thesis scripts (Tables 5.1, 5.2, 5.4, 5.5; Figures 5.1, 5.2) |
| `extra_analysis.py` | alarm counts, scenario detail, alarm log, PELT localisation, paired delays, repeated runs (Tables 5.3, 5.6, 5.8) |
| `dilution_analysis.py` | channel-dilution check (Table 5.7) |
| `app.py` | Streamlit UI |
| `results/` | outputs of the full-size run |

## Relation to the thesis
This code and the settings in `config.py` produced the results reported in Chapter 5 of the
thesis (Tables 5.1 to 5.8 and Figures 5.1 and 5.2). Running the five scripts above writes the
files in `results/`, which match those tables and figures (see Table A.3 of the thesis).
The results are the same as those reported in the published paper
(IJAAS, vol. 13, no. 12, 2026, doi: 10.21833/ijaas.2026.12.001).
How the values in `config.py` were chosen (thesis Section 3.6 and Appendix B):
- **DESIGN** – fixed by the research design (benchmark size, six channels, scenario patterns,
  60-interval S3 transition, 30-observation warm-up, ADWIN with δ = 0.002, k-of-4 with k = 1…4).
- **DEFAULT** – default values chosen for the synthetic benchmark (series length, change-point
  position, noise model, seed rule, scenario magnitudes, matching tolerance, Kernel-MMD window,
  PELT window settings, agreement window).
- **TUNED** – detector thresholds (CUSUM k and h, PELT penalty, Kernel-MMD threshold) tuned on a
  separate development seed (9999) of the same generator before the reported run.
No real websites or Zone-H data are used; everything is synthetic.
