"""Additional analyses requested by the examination committee (thesis Sections 5.3-5.4; the channel-dilution check is in dilution_analysis.py).

  1. counts      TP, FP, FN and monitored intervals for every detector and k-of-4 rule
  2. scenario    matched events, misses, false alarms and mean delay by scenario and detector
  3. alarm log   every detector vote, the ensemble alarms and the matched event (CSV)
  4. pelt_loc    PELT breakpoint location error, reported separately from alert time
  5. paired      delay on events detected by both compared configurations
  6. seeds       repeated runs with 10 independent base seeds (mean and SD)

Usage:  python extra_analysis.py            (about 25 min on two cores)
Outputs are written to results/.
"""
import json, os, time
from dataclasses import replace
import numpy as np
import pandas as pd
import ruptures as rpt
from config import Config
from generate_data import make_benchmark, fuse
from detectors import k_of_4, DETECTORS, _baseline
from pipeline import compute_alarms
from evaluation import evaluate

OUT = "results"
K = (1, 2, 3, 4)


def counts(trials, al, tol):
    tp = fp = fn = 0
    for tr, a in zip(trials, al):
        cp = tr["cp"]
        if cp is None:
            fp += len(a); continue
        hit = [t for t in a if cp <= t <= cp + tol]
        if hit:
            tp += 1; fp += len(a) - 1
        else:
            fn += 1; fp += len(a)
    return tp, fp, fn


def configs(alarms, T, cfg):
    out = {n: [a[n] for a in alarms] for n in DETECTORS}
    for k in K:
        out[f"{k}-of-4"] = [k_of_4(a, k, T, cfg) for a in alarms]
    return out


def counts_table(trials, conf, cfg):
    iv = sum(len(t["X"]) for t in trials)
    rows = {}
    for n, al in conf.items():
        tp, fp, fn = counts(trials, al, cfg.tolerance)
        rows[n] = {"TP": tp, "FP": fp, "FN": fn, "Monitored intervals": iv}
    return pd.DataFrame(rows).T


def scenario_detail(trials, conf, cfg):
    rows = []
    for n, al in conf.items():
        for s in ["S1", "S2", "S3", "S4", "CTRL"]:
            idx = [i for i, t in enumerate(trials) if t["scenario"] == s]
            sub = [trials[i] for i in idx]; a = [al[i] for i in idx]
            tp, fp, fn = counts(sub, a, cfg.tolerance)
            d = []
            for tr, x in zip(sub, a):
                if tr["cp"] is not None:
                    h = [t for t in x if tr["cp"] <= t <= tr["cp"] + cfg.tolerance]
                    if h: d.append(h[0] - tr["cp"])
            rows.append({"Configuration": n, "Scenario": s, "Matched": tp, "Missed": fn,
                         "False alarms": fp, "Mean delay": round(float(np.mean(d)), 1) if d else np.nan})
    return pd.DataFrame(rows)


def alarm_log(trials, alarms, cfg):
    A, rows = cfg.agreement_window, []
    T = len(trials[0]["X"])
    for tr, a in zip(trials, alarms):
        cp = tr["cp"]
        def match(t):
            return "" if cp is None else ("matched" if cp <= t <= cp + cfg.tolerance else "unmatched")
        for n in DETECTORS:
            for t in a[n]:
                rows.append({"scenario": tr["scenario"], "trial": tr["trial"], "change_point": cp,
                             "source": n, "time": t, "votes_in_window": "", "status": match(t)})
        for k in K:
            for t in k_of_4(a, k, T, cfg):
                v = sum(((np.array(x) >= t - A) & (np.array(x) <= t)).any() for x in a.values())
                rows.append({"scenario": tr["scenario"], "trial": tr["trial"], "change_point": cp,
                             "source": f"{k}-of-4", "time": t, "votes_in_window": int(v), "status": match(t)})
    return pd.DataFrame(rows)


def pelt_locations(X, warmup, cfg):
    """Same online PELT as detectors.pelt, but also returns the breakpoint position
    (in series time) found at each alarm, so localisation can be reported apart from alert time."""
    z = fuse(X); mu, sd = _baseline(z, warmup); zs = (z - mu) / sd
    start, out = 0, []
    for t in range(warmup, len(zs)):
        if (t - warmup) % cfg.pelt_step: continue
        lo = max(start, t - cfg.pelt_window + 1); win = zs[lo:t + 1]
        if len(win) < 2 * cfg.pelt_min_size: continue
        bks = rpt.Pelt(model="rbf", min_size=cfg.pelt_min_size, jump=1).fit(win.reshape(-1, 1)).predict(pen=cfg.pelt_penalty)[:-1]
        bks = [b for b in bks if cfg.pelt_min_size <= b <= len(win) - cfg.pelt_min_size]
        if bks:
            out.append((t, lo + bks[-1])); start = lo + bks[-1]
    return out


def pelt_table(trials, cfg):
    rows = []
    for tr in trials:
        cp = tr["cp"]
        if cp is None: continue
        for t, b in pelt_locations(tr["X"], cfg.warmup, cfg):
            if cp <= t <= cp + cfg.tolerance:
                rows.append({"scenario": tr["scenario"], "alert_delay": t - cp, "location_error": b - cp}); break
    df = pd.DataFrame(rows)
    g = df.groupby("scenario").agg(n=("alert_delay", "size"), alert_delay=("alert_delay", "mean"),
                                   loc_error=("location_error", "mean"), abs_loc_error=("location_error", lambda s: s.abs().mean()))
    g.loc["All"] = [len(df), df.alert_delay.mean(), df.location_error.mean(), df.location_error.abs().mean()]
    return g.round(1)


def first_hit(tr, a, tol):
    cp = tr["cp"]; h = [t for t in a if cp <= t <= cp + tol]
    return h[0] - cp if h else None


def paired(trials, conf, cfg, pairs):
    rows = []
    for x, y in pairs:
        dx, dy = [], []
        for i, tr in enumerate(trials):
            if tr["cp"] is None: continue
            a, b = first_hit(tr, conf[x][i], cfg.tolerance), first_hit(tr, conf[y][i], cfg.tolerance)
            if a is not None and b is not None: dx.append(a); dy.append(b)
        rows.append({"Comparison": f"{x} vs {y}", "Events detected by both": len(dx),
                     f"Mean delay (first)": round(np.mean(dx), 1), "Mean delay (second)": round(np.mean(dy), 1)})
    return pd.DataFrame(rows)


def seeds_table(n_rep=10):
    res = []
    for r in range(n_rep):
        cfg = Config(base_seed=2026 + 10000 * r)
        trials = make_benchmark(cfg); al = compute_alarms(trials, cfg)
        conf = configs(al, len(trials[0]["X"]), cfg)
        for n, a in conf.items():
            m = evaluate(trials, a, cfg.tolerance); m["Configuration"] = n; m["run"] = r; res.append(m)
        print("seed run", r, "done", flush=True)
    df = pd.DataFrame(res); df.to_csv(f"{OUT}/seeds_per_run.csv", index=False)
    order = list(DETECTORS) + [f"{k}-of-4" for k in K]
    g = df.groupby("Configuration")[["Precision", "Recall", "F1", "FAR/1000", "Mean delay"]].agg(["mean", "std"]).loc[order]
    return g.round(3)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True); t0 = time.time()
    cfg = Config(); trials = make_benchmark(cfg); alarms = compute_alarms(trials, cfg)
    conf = configs(alarms, len(trials[0]["X"]), cfg)
    counts_table(trials, conf, cfg).to_csv(f"{OUT}/counts.csv")
    scenario_detail(trials, conf, cfg).to_csv(f"{OUT}/scenario_detail.csv", index=False)
    alarm_log(trials, alarms, cfg).to_csv(f"{OUT}/alarm_log.csv", index=False)
    rows = []
    for tr, a in zip(trials, alarms):
        r = {"scenario": tr["scenario"], "trial": tr["trial"], "change_point": tr["cp"]}
        for n, al in a.items(): r[n] = " ".join(map(str, al))
        rows.append(r)
    pd.DataFrame(rows).to_csv(f"{OUT}/per_trial_alarms.csv", index=False)
    pelt_table(trials, cfg).to_csv(f"{OUT}/pelt_localisation.csv")
    paired(trials, conf, cfg, [("3-of-4", "4-of-4"), ("CUSUM", "3-of-4"), ("CUSUM", "Kernel-MMD"),
                               ("2-of-4", "3-of-4")]).to_csv(f"{OUT}/paired_delay.csv", index=False)
    print("base analyses done", round(time.time() - t0), "s", flush=True)
    seeds_table().to_csv(f"{OUT}/seeds_summary.csv")
    print(f"all done in {time.time() - t0:.0f}s")
