"""Streamlit UI for the Multimodal Change-Point Defacement Detection project.
Run:  streamlit run app.py
"""
import os
from dataclasses import replace
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import streamlit as st

from config import Config
from generate_data import SCENARIOS, DESCRIPTIONS, make_trial, make_benchmark, fuse
from detectors import run_all, k_of_4, DETECTORS
from pipeline import compute_alarms, detector_table, agreement_table, scenario_table, warmup_table

st.set_page_config(page_title="Defacement Change-Point Detection", layout="wide")
st.title("Website Defacement Detection — Change-Point Framework")
st.caption("Synthetic-benchmark implementation of the thesis experiments. "
           "The settings in config.py are those used for the results in Chapter 5 of the thesis.")

# ----------------------------------------------------------------- sidebar
d = Config()
with st.sidebar:
    st.header("Settings")
    warm = st.slider("Warm-up (observations)", 10, 60, d.warmup, 5)
    tol = st.slider("Matching tolerance (intervals)", 20, 150, d.tolerance, 5)
    st.subheader("Detectors")
    cusum_h = st.slider("CUSUM threshold h (σ units)", 4.0, 30.0, d.cusum_h, 1.0)
    adwin_delta = st.select_slider("ADWIN δ", [0.0005, 0.001, 0.002, 0.005, 0.01, 0.05], d.adwin_delta)
    pelt_pen = st.slider("PELT penalty", 2.0, 40.0, d.pelt_penalty, 1.0)
    mmd_th = st.slider("Kernel-MMD threshold", 0.1, 1.5, d.mmd_threshold, 0.05)
    st.subheader("Agreement")
    agree_w = st.slider("Agreement window", 5, 80, d.agreement_window, 5)
    k_ref = st.selectbox("Reference k (k-of-4)", [1, 2, 3, 4], index=d.k_reference - 1)
    st.subheader("Synthetic data")
    noise = st.slider("Noise SD", 0.01, 0.15, d.noise_sd, 0.01)
    seed = st.number_input("Base seed", value=d.base_seed, step=1)

cfg = replace(d, warmup=warm, tolerance=tol, cusum_h=cusum_h, adwin_delta=float(adwin_delta),
              pelt_penalty=pelt_pen, mmd_threshold=mmd_th, agreement_window=agree_w,
              k_reference=int(k_ref), noise_sd=noise, base_seed=int(seed))

tab1, tab2, tab3, tab4, tab5 = st.tabs(
    ["① Single trial", "② Benchmark", "③ k-of-4 sensitivity", "④ Warm-up sensitivity", "⑤ Saved results"])

# ---------------------------------------------------------------- tab 1
with tab1:
    c1, c2 = st.columns([1, 3])
    with c1:
        sc = st.selectbox("Scenario", SCENARIOS, format_func=lambda s: f"{s} — {DESCRIPTIONS[s]}")
        idx = st.number_input("Trial index", 0, 49, 0)
        go = st.button("Run detectors", type="primary")
    tr = make_trial(sc, int(idx), cfg)
    X, cp = tr["X"], tr["cp"]
    if go or True:
        with st.spinner("Running detectors…"):
            al = run_all(X, warm, cfg)
        ens = k_of_4(al, cfg.k_reference, len(X), cfg)
        with c2:
            fig, ax = plt.subplots(2, 1, figsize=(10, 5.6), sharex=True)
            for j in range(X.shape[1]):
                ax[0].plot(X[:, j], lw=0.8, alpha=0.8, label=f"ch{j+1}")
            ax[0].plot(fuse(X), "k", lw=1.6, label="fused")
            ax[0].set_ylabel("signal"); ax[0].legend(ncol=7, fontsize=7, loc="upper left")
            colors = dict(zip(DETECTORS, ["tab:red", "tab:green", "tab:purple", "tab:orange"]))
            for r, (n, a) in enumerate(al.items()):
                ax[1].scatter(a, [r] * len(a), c=colors[n], s=35, label=n)
            ax[1].scatter(ens, [4] * len(ens), c="k", marker="D", s=45, label=f"{cfg.k_reference}-of-4")
            ax[1].set_yticks(range(5)); ax[1].set_yticklabels(list(DETECTORS) + [f"{cfg.k_reference}-of-4"])
            ax[1].set_xlabel("interval")
            for a_ in ax:
                a_.axvspan(0, warm, color="grey", alpha=0.12)
                if cp is not None:
                    a_.axvline(cp, color="crimson", ls="--", lw=1.2)
            ax[0].set_title("Grey = warm-up, red dashed = true change point")
            st.pyplot(fig)
        rows = []
        for n, a in {**al, f"{cfg.k_reference}-of-4": ens}.items():
            first = next((t for t in a if cp is not None and cp <= t <= cp + tol), None)
            rows.append({"Detector": n, "Alarms": len(a), "Alarm times": ", ".join(map(str, a[:8])),
                         "Detected": "—" if cp is None else ("yes" if first is not None else "no"),
                         "Delay": "" if first is None else str(first - cp)})
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")

# ---------------------------------------------------------------- tab 2
with tab2:
    st.write("Runs all four detectors and the k-of-4 ensemble over the benchmark. "
             "Full size = 50 trials × 4 scenarios + 50 controls (≈2 min on one core).")
    n = st.slider("Trials per scenario (controls = same number)", 5, 50, 10, 5, key="n2")
    if st.button("Run benchmark", type="primary", key="b2"):
        trials = make_benchmark(cfg, n_trials=n, n_controls=n)
        bar = st.progress(0.0, text="Running detectors…")
        al = compute_alarms(trials, cfg, progress=lambda p: bar.progress(p, text="Running detectors…"))
        bar.empty()
        st.session_state["bench"] = (detector_table(trials, al, cfg), agreement_table(trials, al, cfg),
                                     scenario_table(trials, al, cfg), n)
    if "bench" in st.session_state:
        dt, gt, stb, nn = st.session_state["bench"]
        st.caption(f"Results for {nn} trials per scenario + {nn} controls")
        st.subheader("Individual detector performance"); st.dataframe(dt, width="stretch")
        st.subheader("k-of-4 agreement"); st.dataframe(gt, width="stretch")
        st.subheader("Recall by scenario"); st.dataframe(stb, width="stretch")
        st.download_button("Download detector table (CSV)", dt.to_csv().encode(), "detectors.csv")

# ---------------------------------------------------------------- tab 3
with tab3:
    n3 = st.slider("Trials per scenario", 5, 50, 10, 5, key="n3")
    if st.button("Run k-of-4 sensitivity", type="primary", key="b3"):
        trials = make_benchmark(cfg, n_trials=n3, n_controls=n3)
        al = compute_alarms(trials, cfg)
        st.session_state["agree"] = agreement_table(trials, al, cfg)
    if "agree" in st.session_state:
        g = st.session_state["agree"]; st.dataframe(g, width="stretch")
        fig, ax = plt.subplots(figsize=(6, 3.2)); g[["Precision", "Recall"]].plot(kind="bar", rot=0, ax=ax)
        ax.set_title("Precision and recall by agreement threshold"); st.pyplot(fig)

# ---------------------------------------------------------------- tab 4
with tab4:
    n4 = st.slider("Trials per scenario", 5, 50, 5, 5, key="n4")
    lens = st.multiselect("Warm-up lengths", [10, 20, 30, 50], [10, 20, 30, 50])
    st.caption("Each length re-runs all detectors, so this is the slowest analysis.")
    if st.button("Run warm-up sensitivity", type="primary", key="b4") and lens:
        trials = make_benchmark(cfg, n_trials=n4, n_controls=n4)
        st.session_state["warm"] = warmup_table(trials, cfg, tuple(lens))
    if "warm" in st.session_state:
        w = st.session_state["warm"]; st.dataframe(w, width="stretch")
        fig, ax = plt.subplots(figsize=(6, 3.2)); w["Recall"].plot(kind="bar", rot=0, ax=ax)
        ax.set_title("Recall by warm-up length"); st.pyplot(fig)

# ---------------------------------------------------------------- tab 5
with tab5:
    st.write("Full-size results produced by the command-line scripts (`results/`).")
    for f, t in [("table_5_1_detectors.csv", "Detectors"), ("table_5_2_agreement.csv", "k-of-4 agreement"),
                 ("table_5_3_warmup.csv", "Warm-up sensitivity"), ("scenario_recall.csv", "Recall by scenario")]:
        p = os.path.join("results", f)
        if os.path.exists(p):
            st.subheader(t); st.dataframe(pd.read_csv(p, index_col=0), width="stretch")
    c = st.columns(2)
    for col, f in zip(c, ["figure_5_1_agreement.png", "figure_5_2_warmup.png"]):
        p = os.path.join("results", f)
        if os.path.exists(p): col.image(p)
