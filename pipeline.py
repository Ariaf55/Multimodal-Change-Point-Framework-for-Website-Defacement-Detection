"""Shared experiment pipeline used by the CLI scripts and the UI."""
from concurrent.futures import ProcessPoolExecutor
import os
import pandas as pd
from config import Config
from generate_data import make_benchmark
from detectors import run_all, k_of_4, DETECTORS
from evaluation import evaluate, per_scenario_recall


def _one(args):
    X, warmup, cfg = args
    return run_all(X, warmup, cfg)


def compute_alarms(trials, cfg: Config, warmup=None, workers=None, progress=None):
    warmup = cfg.warmup if warmup is None else warmup
    jobs = [(t["X"], warmup, cfg) for t in trials]
    workers = workers or max(1, (os.cpu_count() or 2) - 0)
    res = []
    if workers > 1 and len(jobs) > 8:
        with ProcessPoolExecutor(workers) as ex:
            for i, r in enumerate(ex.map(_one, jobs, chunksize=4)):
                res.append(r)
                if progress: progress((i + 1) / len(jobs))
    else:
        for i, j in enumerate(jobs):
            res.append(_one(j))
            if progress: progress((i + 1) / len(jobs))
    return res


def detector_table(trials, alarms, cfg):
    rows = {}
    for name in DETECTORS:
        rows[name] = evaluate(trials, [a[name] for a in alarms], cfg.tolerance)
    return pd.DataFrame(rows).T


def agreement_table(trials, alarms, cfg):
    T = len(trials[0]["X"])
    rows = {}
    for k in (1, 2, 3, 4):
        ens = [k_of_4(a, k, T, cfg) for a in alarms]
        rows[f"{k}-of-4"] = evaluate(trials, ens, cfg.tolerance)
    return pd.DataFrame(rows).T


def scenario_table(trials, alarms, cfg):
    rows = {n: per_scenario_recall(trials, [a[n] for a in alarms], cfg.tolerance) for n in DETECTORS}
    T = len(trials[0]["X"])
    ens = [k_of_4(a, cfg.k_reference, T, cfg) for a in alarms]
    rows[f"{cfg.k_reference}-of-4"] = per_scenario_recall(trials, ens, cfg.tolerance)
    return pd.DataFrame(rows).T


def warmup_table(trials, cfg, lengths=(10, 20, 30, 50), progress=None):
    T = len(trials[0]["X"])
    rows = {}
    for i, w in enumerate(lengths):
        al = compute_alarms(trials, cfg, warmup=w)
        ens = [k_of_4(a, cfg.k_reference, T, cfg) for a in al]
        m = evaluate(trials, ens, cfg.tolerance)
        rows[w] = {"Precision": m["Precision"], "Recall": m["Recall"], "FAR/1000": m["FAR/1000"]}
        if progress: progress((i + 1) / len(lengths))
    df = pd.DataFrame(rows).T
    df.index.name = "Warm-up"
    return df
