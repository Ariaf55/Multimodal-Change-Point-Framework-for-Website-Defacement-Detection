"""Warm-up sensitivity (Table 5.3 / Figure 5.2): 10, 20, 30, 50 observations, reference k-of-4.
Usage: python warmup_sensitivity.py [--lengths 10 20 30 50] [--append]"""
import argparse, os
import pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from config import Config
from generate_data import make_benchmark
from pipeline import warmup_table

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--lengths", type=int, nargs="+", default=[10, 20, 30, 50])
    ap.add_argument("--append", action="store_true", help="merge with an existing results file")
    a = ap.parse_args()
    cfg = Config(); os.makedirs("results", exist_ok=True)
    df = warmup_table(make_benchmark(cfg), cfg, lengths=tuple(a.lengths))
    path = "results/table_5_3_warmup.csv"
    if a.append and os.path.exists(path):
        old = pd.read_csv(path, index_col=0)
        df = pd.concat([old[~old.index.isin(df.index)], df]).sort_index()
    df.to_csv(path); print(df)
    ax = df["Recall"].plot(kind="bar", rot=0, figsize=(5.6, 3.2))
    ax.set_title("Recall by warm-up length"); plt.tight_layout()
    plt.savefig("results/figure_5_2_warmup.png", dpi=200)
