"""Synthetic benchmark generator (six abstract feature channels per trial).

Scenarios (THESIS, Table 3.2):
  S1 strong abrupt change on all six channels
  S2 moderate abrupt change on two channels
  S3 gradual change on all six channels over a 60-interval transition
  S4 weak abrupt change on one channel
  CTRL no change
"""
import numpy as np
from config import Config

SCENARIOS = ["S1", "S2", "S3", "S4", "CTRL"]
DESCRIPTIONS = {
    "S1": "Strong abrupt change on all six channels",
    "S2": "Moderate abrupt change on two channels",
    "S3": "Gradual change on all six channels (60-interval transition)",
    "S4": "Weak abrupt change on one channel",
    "CTRL": "No change (false-alarm control)",
}


def seed_for(scenario: str, trial: int, cfg: Config) -> int:
    return cfg.base_seed + 1000 * SCENARIOS.index(scenario) + trial


def make_trial(scenario: str, trial: int, cfg: Config) -> dict:
    rng = np.random.default_rng(seed_for(scenario, trial, cfg))
    T, C, cp = cfg.series_len, cfg.n_channels, cfg.change_point
    X = cfg.baseline + cfg.noise_sd * rng.standard_normal((T, C))
    shift = np.zeros((T, C))
    if scenario == "S1":
        shift[cp:, :] = cfg.s1_shift
    elif scenario == "S2":
        ch = rng.choice(C, size=2, replace=False)
        shift[cp:, ch] = cfg.s2_shift
    elif scenario == "S3":
        ramp = np.clip((np.arange(T) - cp) / cfg.gradual_len, 0, 1)
        shift[:, :] = (cfg.s3_shift * ramp)[:, None]
    elif scenario == "S4":
        ch = rng.integers(C)
        shift[cp:, ch] = cfg.s4_shift
    X = np.clip(X + shift, 0.0, 1.0)
    return {"scenario": scenario, "trial": trial, "X": X,
            "cp": None if scenario == "CTRL" else cp}


def make_benchmark(cfg: Config, n_trials=None, n_controls=None) -> list:
    n_trials = cfg.n_trials if n_trials is None else n_trials
    n_controls = cfg.n_controls if n_controls is None else n_controls
    out = []
    for s in SCENARIOS:
        n = n_controls if s == "CTRL" else n_trials
        out += [make_trial(s, i, cfg) for i in range(n)]
    return out


def fuse(X: np.ndarray) -> np.ndarray:
    """Combined scalar signal used by the scalar detectors (mean over channels)."""
    return X.mean(axis=1)


if __name__ == "__main__":
    b = make_benchmark(Config())
    print(len(b), "trials generated;", b[0]["X"].shape)
