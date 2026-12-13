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
```
python run_experiment.py          # ~2 min  -> results/table_5_1_*.csv, table_5_2_*.csv
python sensitivity.py             # ~2 min  -> results/figure_5_1_agreement.png
python warmup_sensitivity.py      # ~8 min  -> results/table_5_3_warmup.csv, figure_5_2_warmup.png
```

## Files
| File | Role |
|---|---|
| `config.py` | all parameters (THESIS vs ASSUMED marked) |
| `generate_data.py` | synthetic benchmark S1–S4 + controls |
| `detectors.py` | CUSUM, ADWIN (River), PELT (ruptures, RBF), Kernel-MMD, k-of-4 |
| `evaluation.py` | matching protocol, precision/recall/F1/FAR per 1000/mean delay |
| `pipeline.py` | shared experiment code |
| `run_experiment.py`, `sensitivity.py`, `warmup_sensitivity.py` | thesis scripts |
| `app.py` | Streamlit UI |
| `results/` | outputs of the full-size run |
| `docs/` | edited thesis draft and Figure 4.1 |

## ⚠ Read before citing any number
The original experiment scripts were **not available** when this project was assembled. It is a
re-implementation built from the thesis text. Values the thesis itself says must be verified
(series length, change-point position, noise model, seed rule, Kernel-MMD window/bandwidth/threshold,
agreement window, matching tolerance) are **assumed defaults** in `config.py`, and detector
thresholds were tuned on a separate dev seed (9999). Therefore **the numbers in `results/` do not
reproduce Tables 5.1–5.3 of the thesis** and must not be pasted into it as if they did.
To reproduce Chapter 5 exactly, put the verified values from your original `generate_data.py`,
`detectors.py` and `run_experiment.py` into `config.py` (or replace those modules).
No real websites or Zone-H data are used; everything is synthetic.
