"""Matching protocol and metrics (THESIS 3.7).

An alarm at time t matches a change point c if c <= t <= c + tolerance.
Per change trial at most one alarm is counted as the true detection; every other alarm
(before the change, after the window, or any alarm in a control trial) is a false alarm.
"""
import numpy as np


def evaluate(trials, alarms_per_trial, tolerance):
    tp = fa = det = n_change = 0
    delays, intervals = [], 0
    for tr, al in zip(trials, alarms_per_trial):
        intervals += len(tr["X"])
        cp = tr["cp"]
        if cp is None:
            fa += len(al)
            continue
        n_change += 1
        hits = [t for t in al if cp <= t <= cp + tolerance]
        if hits:
            tp += 1
            det += 1
            delays.append(hits[0] - cp)
            fa += len(al) - 1
        else:
            fa += len(al)
    precision = tp / (tp + fa) if (tp + fa) else 0.0
    recall = det / n_change if n_change else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
    return {"Precision": round(precision, 3), "Recall": round(recall, 3), "F1": round(f1, 3),
            "FAR/1000": round(1000 * fa / intervals, 2),
            "Mean delay": round(float(np.mean(delays)), 1) if delays else float("nan")}


def per_scenario_recall(trials, alarms_per_trial, tolerance):
    out = {}
    for s in ["S1", "S2", "S3", "S4"]:
        idx = [i for i, t in enumerate(trials) if t["scenario"] == s]
        hit = 0
        for i in idx:
            cp = trials[i]["cp"]
            hit += any(cp <= t <= cp + tolerance for t in alarms_per_trial[i])
        out[s] = round(hit / len(idx), 3) if idx else float("nan")
    return out
