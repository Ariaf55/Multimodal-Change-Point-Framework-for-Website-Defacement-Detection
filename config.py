"""Central configuration.

These are the settings that produced the results reported in Chapter 5 of the thesis
(saved for each run in results/config_used.json and listed in Appendix B).
Each value is marked by how it was chosen (thesis Section 3.6):
  DESIGN  - fixed by the research design
  DEFAULT - default value chosen for the synthetic benchmark
  TUNED   - detector threshold tuned on a separate development seed (9999)
            of the same generator before the reported run
"""
from dataclasses import dataclass, asdict, field


@dataclass
class Config:
    # ---- benchmark (DESIGN: 50 trials x 4 scenarios + 50 controls, six channels)
    n_trials: int = 50                 # DESIGN
    n_controls: int = 50               # DESIGN
    n_channels: int = 6                # DESIGN
    gradual_len: int = 60              # DESIGN (S3 transition = 60 intervals)
    series_len: int = 300              # DEFAULT
    change_point: int = 150            # DEFAULT
    baseline: float = 0.10             # DEFAULT
    noise_sd: float = 0.05             # DEFAULT (Gaussian)
    base_seed: int = 2026              # DEFAULT (seed = base + 1000*scenario_idx + trial)
    # scenario magnitudes (DEFAULT; channels/pattern are DESIGN)
    s1_shift: float = 0.40             # strong, abrupt, all six channels
    s2_shift: float = 0.30             # moderate, abrupt, two channels
    s3_shift: float = 0.30             # gradual over 60 intervals, all six
    s4_shift: float = 0.15             # weak, abrupt, one channel

    # ---- evaluation (DEFAULT tolerance)
    tolerance: int = 80                # an alarm in [cp, cp+tolerance] is a true detection
    warmup: int = 30                   # DESIGN (W_init = 30)

    # ---- CUSUM (DESIGN formula; k,h TUNED on dev seed 9999, in sigma units)
    cusum_k: float = 0.5
    cusum_h: float = 16.0
    # ---- ADWIN (DESIGN: River, delta = 0.002)
    adwin_delta: float = 0.002
    # ---- PELT with RBF cost (DESIGN: ruptures); window/step/min_size DEFAULT, penalty TUNED on dev seed 9999
    pelt_window: int = 100
    pelt_step: int = 5
    pelt_min_size: int = 10
    pelt_penalty: float = 10.0
    # ---- sliding-window Kernel-MMD (DESIGN: RBF kernel, two consecutive windows)
    mmd_window: int = 20               # DEFAULT
    mmd_threshold: float = 0.35        # TUNED on dev seed 9999 (on standardised data)
    # ---- k-of-4 agreement (DESIGN: k in 1..4, reference k=3); window DEFAULT
    agreement_window: int = 30
    k_reference: int = 3

    def to_dict(self):
        return asdict(self)
