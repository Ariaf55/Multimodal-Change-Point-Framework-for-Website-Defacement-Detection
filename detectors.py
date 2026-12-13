"""The four change-point detectors + k-of-4 agreement.

Every detector exposes   run(X, warmup) -> list[int]   (alarm time indices).
No alarms are raised during warm-up (THESIS 4.3.3).
"""
import numpy as np
from river.drift import ADWIN
import ruptures as rpt
from config import Config
from generate_data import fuse


def _baseline(sig, warmup):
    mu = float(np.mean(sig[:warmup]))
    sd = float(np.std(sig[:warmup]))
    return mu, max(sd, 1e-6)


# --------------------------------------------------------------------- CUSUM
def cusum(X, warmup, cfg: Config):
    """Two-sided CUSUM on the fused scalar signal (THESIS 4.2.1).
    After an alarm the in-control mean is re-estimated over the next `warmup` points."""
    z = fuse(X)
    mu, sd = _baseline(z, warmup)
    cp_, cm_, alarms, rebase_until, buf = 0.0, 0.0, [], warmup, []
    for t in range(warmup, len(z)):
        if t < rebase_until:
            buf.append(z[t])
            if t == rebase_until - 1:
                mu, sd = float(np.mean(buf)), max(float(np.std(buf)), 1e-6)
                buf = []
            continue
        v = (z[t] - mu) / sd
        cp_ = max(0.0, cp_ + v - cfg.cusum_k)
        cm_ = max(0.0, cm_ - v - cfg.cusum_k)
        if cp_ > cfg.cusum_h or cm_ > cfg.cusum_h:
            alarms.append(t)
            cp_ = cm_ = 0.0
            rebase_until, buf = t + 1 + warmup, []
    return alarms


# --------------------------------------------------------------------- ADWIN
def adwin(X, warmup, cfg: Config):
    """ADWIN (River) on the fused scalar signal (THESIS 4.2.2, delta = 0.002)."""
    z = fuse(X)
    det, alarms = ADWIN(delta=cfg.adwin_delta), []
    for t, v in enumerate(z):
        det.update(float(v))
        if det.drift_detected and t >= warmup:
            alarms.append(t)
    return alarms


# ---------------------------------------------------------------------- PELT
def pelt(X, warmup, cfg: Config):
    """PELT with RBF cost (ruptures) applied online on a trailing window (THESIS 4.2.3).
    Every `pelt_step` points the window is segmented; a breakpoint inside the window
    raises an alarm and the window restarts at the breakpoint."""
    z = fuse(X)
    mu, sd = _baseline(z, warmup)
    zs = (z - mu) / sd
    start, alarms = 0, []
    for t in range(warmup, len(zs)):
        if (t - warmup) % cfg.pelt_step:
            continue
        lo = max(start, t - cfg.pelt_window + 1)
        win = zs[lo:t + 1]
        if len(win) < 2 * cfg.pelt_min_size:
            continue
        algo = rpt.Pelt(model="rbf", min_size=cfg.pelt_min_size, jump=1).fit(win.reshape(-1, 1))
        bks = algo.predict(pen=cfg.pelt_penalty)[:-1]
        bks = [b for b in bks if cfg.pelt_min_size <= b <= len(win) - cfg.pelt_min_size]
        if bks:
            alarms.append(t)
            start = lo + bks[-1]
    return alarms


# ---------------------------------------------------------------- Kernel-MMD
def _rbf(A, B, bw):
    d2 = ((A[:, None, :] - B[None, :, :]) ** 2).sum(-1)
    return np.exp(-d2 / (2 * bw ** 2))


def kernel_mmd(X, warmup, cfg: Config):
    """Sliding-window Kernel-MMD (biased MMD^2, RBF kernel) on the six channels (THESIS 4.2.4)."""
    mu = X[:warmup].mean(0)
    sd = np.maximum(X[:warmup].std(0), 1e-6)
    Z = (X - mu) / sd
    W = cfg.mmd_window
    ref0 = Z[:warmup]
    dd = np.sqrt(((ref0[:, None] - ref0[None]) ** 2).sum(-1))
    bw = max(float(np.median(dd[dd > 0])) if (dd > 0).any() else 1.0, 1e-3)
    alarms, cool = [], warmup
    for t in range(max(warmup, 2 * W), len(Z)):
        if t < cool:
            continue
        A, B = Z[t - 2 * W + 1:t - W + 1], Z[t - W + 1:t + 1]
        m = _rbf(A, A, bw).mean() - 2 * _rbf(A, B, bw).mean() + _rbf(B, B, bw).mean()
        if m > cfg.mmd_threshold:
            alarms.append(t)
            cool = t + 2 * W
    return alarms


DETECTORS = {"CUSUM": cusum, "ADWIN": adwin, "Kernel-MMD": kernel_mmd, "PELT": pelt}


def run_all(X, warmup, cfg: Config):
    return {name: fn(X, warmup, cfg) for name, fn in DETECTORS.items()}


# ------------------------------------------------------------- k-of-4 agreement
def k_of_4(alarms: dict, k: int, T: int, cfg: Config):
    """Ensemble alarm when >= k detectors have alarmed within the trailing agreement window."""
    A = cfg.agreement_window
    arrays = [np.array(v, dtype=int) for v in alarms.values()]
    out, cool = [], -1
    events = sorted({t for a in arrays for t in a})
    for t in events:
        if t < cool:
            continue
        n = sum(((a >= t - A) & (a <= t)).any() for a in arrays)
        if n >= k:
            out.append(int(t))
            cool = t + A
    return out
