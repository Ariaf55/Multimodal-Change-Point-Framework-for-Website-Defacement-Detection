"""Main experiment: four detectors + k-of-4 agreement on the synthetic benchmark."""
import argparse, json, os, time
from config import Config
from generate_data import make_benchmark
from pipeline import compute_alarms, detector_table, agreement_table, scenario_table


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trials", type=int, default=50)
    ap.add_argument("--controls", type=int, default=50)
    ap.add_argument("--out", default="results")
    a = ap.parse_args()
    cfg = Config(n_trials=a.trials, n_controls=a.controls)
    os.makedirs(a.out, exist_ok=True)
    t0 = time.time()
    trials = make_benchmark(cfg)
    alarms = compute_alarms(trials, cfg)
    d, g, s = detector_table(trials, alarms, cfg), agreement_table(trials, alarms, cfg), scenario_table(trials, alarms, cfg)
    d.to_csv(f"{a.out}/table_5_1_detectors.csv"); g.to_csv(f"{a.out}/table_5_2_agreement.csv")
    s.to_csv(f"{a.out}/scenario_recall.csv")
    json.dump(cfg.to_dict(), open(f"{a.out}/config_used.json", "w"), indent=2)
    print("\nIndividual detectors\n", d, "\n\nk-of-4 agreement\n", g, "\n\nRecall by scenario\n", s)
    print(f"\nDone in {time.time()-t0:.1f}s -> {a.out}/")


if __name__ == "__main__":
    main()
