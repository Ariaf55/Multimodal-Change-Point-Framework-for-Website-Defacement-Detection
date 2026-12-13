"""Central configuration.

IMPORTANT
---------
The thesis states that several implementation values (series length, change-point
positions, noise model, Kernel-MMD settings, agreement window, matching tolerance)
must be *verified against the original experiment scripts*.  Those scripts were not
available when this project was assembled, so every value marked ASSUMED below is a
reasonable default chosen for this re-implementation.  Replace them with the verified
values from your original code if you need to reproduce Chapter 5 exactly.
Values taken directly from the thesis are marked THESIS.
"""
from dataclasses import dataclass, asdict, field


@dataclass
class Config:
    # ---- benchmark (THESIS: 50 trials x 4 scenarios + 50 controls, six channels)
    n_trials: int = 50                 # THESIS
    n_controls: int = 50               # THESIS
    n_channels: int = 6                # THESIS
    gradual_len: int = 60              # THESIS (S3 transition = 60 intervals)
    series_len: int = 300              # ASSUMED
    change_point: int = 150            # ASSUMED
    baseline: float = 0.10             # ASSUMED
    noise_sd: float = 0.05             # ASSUMED (Gaussian)
    base_seed: int = 2026              # ASSUMED (seed = base + 1000*scenario_idx + trial)
    # scenario magnitudes (ASSUMED; channels/pattern are THESIS)
    s1_shift: float = 0.40             # strong, abrupt, all six channels
    s2_shift: float = 0.30             # moderate, abrupt, two channels
    s3_shift: float = 0.30             # gradual over 60 intervals, all six
    s4_shift: float = 0.15             # weak, abrupt, one channel

    # ---- evaluation (ASSUMED tolerance)
    tolerance: int = 80                # an alarm in [cp, cp+tolerance] is a true detection
    warmup: int = 30                   # THESIS (W_init = 30)

    # ---- CUSUM (THESIS formula; k,h ASSUMED, in sigma units)
    cusum_k: float = 0.5
    cusum_h: float = 16.0
    # ---- ADWIN (THESIS: River, delta = 0.002)
    adwin_delta: float = 0.002
    # ---- PELT with RBF cost (THESIS: ruptures); online wrapper parameters ASSUMED
    pelt_window: int = 100
    pelt_step: int = 5
    pelt_min_size: int = 10
    pelt_penalty: float = 10.0
    # ---- sliding-window Kernel-MMD (THESIS: RBF kernel, two consecutive windows)
    mmd_window: int = 20               # ASSUMED
    mmd_threshold: float = 0.35        # ASSUMED (on standardised data)
    # ---- k-of-4 agreement (THESIS: k in 1..4, reference k=3); window ASSUMED
    agreement_window: int = 30
    k_reference: int = 3

    def to_dict(self):
        return asdict(self)
