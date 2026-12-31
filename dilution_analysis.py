"""Channel-dilution check (thesis Section 5.3.5).

An abrupt shift of fixed size (0.15, as in S4) is added to m = 1..6 channels, with the same
noise, change position and warm-up as the main benchmark. Each detector is run on the exact
signal used in the main experiment (channel mean for CUSUM, ADWIN and PELT; all six standardised
channels for Kernel-MMD). Channel-wise CUSUM and channel-wise ADWIN run the same detector on
each channel separately; alarms from different channels that fall within the agreement window
(30 intervals) are merged into one alarm.

Usage: python dilution_analysis.py   -> results/channel_dilution.csv
"""
import numpy as np
import pandas as pd
from dataclasses import replace
from config import Config
from detectors import cusum, adwin, pelt, kernel_mmd


def one_channel(fn, X, warmup, cfg, j):
    # run a mean-based detector on a single channel (fuse of a one-column matrix = that channel)
    return fn(X[:, [j]], warmup, cfg)


def merge(times, window):
    out, last = [], -10 ** 9
    for t in sorted(times):
        if t - last > window:
            out.append(t); last = t
    return out


def score(alarms, cp, tol):
    if cp is None:
        return 0, len(alarms)
    hit = [t for t in alarms if cp <= t <= cp + tol]
    return int(bool(hit)), len(alarms) - int(bool(hit))


if __name__ == "__main__":
    cfg = Config(); n = 50; shift = cfg.s4_shift
    rows = []
    for m in range(0, 7):
        acc = {}
        for i in range(n):
            rng = np.random.default_rng(900000 + 100 * m + i)
            T, C, cp = cfg.series_len, cfg.n_channels, cfg.change_point
            X = cfg.baseline + cfg.noise_sd * rng.standard_normal((T, C))
            if m:
                X[cp:, rng.choice(C, size=m, replace=False)] += shift
            X = np.clip(X, 0, 1); c = cp if m else None
            res = {"CUSUM (mean)": cusum(X, cfg.warmup, cfg), "ADWIN (mean)": adwin(X, cfg.warmup, cfg),
                   "PELT (mean)": pelt(X, cfg.warmup, cfg), "Kernel-MMD (joint)": kernel_mmd(X, cfg.warmup, cfg),
                   "CUSUM (channel-wise)": merge([t for j in range(C) for t in one_channel(cusum, X, cfg.warmup, cfg, j)], cfg.agreement_window),
                   "ADWIN (channel-wise)": merge([t for j in range(C) for t in one_channel(adwin, X, cfg.warmup, cfg, j)], cfg.agreement_window)}
            for k, a in res.items():
                h, f = score(a, c, cfg.tolerance)
                acc.setdefault(k, [0, 0]); acc[k][0] += h; acc[k][1] += f
        for k, (h, f) in acc.items():
            rows.append({"Changed channels": m, "Detector": k, "Recall": round(h / n, 2) if m else np.nan, "False alarms": f})
        print("m =", m, "done", flush=True)
    df = pd.DataFrame(rows)
    rec = df[df["Changed channels"] > 0].pivot(index="Detector", columns="Changed channels", values="Recall")
    fa = df.pivot(index="Detector", columns="Changed channels", values="False alarms")
    rec.to_csv("results/channel_dilution_recall.csv"); fa.to_csv("results/channel_dilution_false_alarms.csv")
    print(rec); print(fa)
