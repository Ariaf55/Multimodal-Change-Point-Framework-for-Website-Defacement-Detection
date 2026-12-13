"""k-of-4 agreement sensitivity (Table 5.2 / Figure 5.1)."""
import os
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from config import Config
from generate_data import make_benchmark
from pipeline import compute_alarms, agreement_table

if __name__ == "__main__":
    cfg = Config(); os.makedirs("results", exist_ok=True)
    trials = make_benchmark(cfg)
    df = agreement_table(trials, compute_alarms(trials, cfg), cfg)
    df.to_csv("results/table_5_2_agreement.csv"); print(df)
    ax = df[["Precision", "Recall"]].plot(kind="bar", rot=0, figsize=(5.6, 3.2))
    ax.set_title("Precision and recall by k-of-4 threshold"); plt.tight_layout()
    plt.savefig("results/figure_5_1_agreement.png", dpi=200)
