"""Signal metrics used by the acceptance checks. Pure NumPy, no I/O."""

from __future__ import annotations

import numpy as np


def sample_interval(t: np.ndarray) -> float:
    """Median sample interval in seconds; raises if timestamps are not increasing."""
    t = np.asarray(t, dtype=float)
    if t.size < 2:
        raise ValueError("need at least two samples")
    dt = np.diff(t)
    if np.any(dt <= 0):
        raise ValueError("timestamps must be strictly increasing")
    return float(np.median(dt))


def allan_deviation(y: np.ndarray, dt: float, tau: float) -> float:
    """Overlapping Allan deviation of fractional data y at averaging time tau.

    y is a fractional fluctuation series (e.g. P/mean - 1) sampled every dt seconds.
    """
    y = np.asarray(y, dtype=float)
    m = int(round(tau / dt))
    if m < 1:
        raise ValueError("tau shorter than sample interval")
    x = np.concatenate([[0.0], np.cumsum(y) * dt])  # integrated "phase"
    n = x.size
    if n < 2 * m + 1:
        raise ValueError("record too short for requested tau")
    d = x[2 * m:] - 2 * x[m:-m] + x[: n - 2 * m]
    tau_actual = m * dt
    avar = np.sum(d ** 2) / (2.0 * tau_actual ** 2 * d.size)
    return float(np.sqrt(avar))


def allan_curve(y: np.ndarray, dt: float, n_points: int = 20) -> tuple[np.ndarray, np.ndarray]:
    """Allan deviation over log-spaced tau from dt to 1/4 of the record."""
    t_max = len(y) * dt / 4
    taus = np.unique(np.round(np.logspace(0, np.log10(t_max / dt), n_points)).astype(int)) * dt
    adev = np.array([allan_deviation(y, dt, tau) for tau in taus])
    return taus, adev


def linear_fit(t: np.ndarray, y: np.ndarray) -> tuple[float, float]:
    """Least-squares slope and intercept."""
    slope, intercept = np.polyfit(np.asarray(t, float), np.asarray(y, float), 1)
    return float(slope), float(intercept)


def max_block_step(t: np.ndarray, y: np.ndarray, window_s: float) -> float:
    """Largest absolute change between consecutive window means (detects mode hops / steps)."""
    dt = sample_interval(t)
    m = max(1, int(round(window_s / dt)))
    nblocks = len(y) // m
    if nblocks < 2:
        return 0.0
    means = np.asarray(y[: nblocks * m], float).reshape(nblocks, m).mean(axis=1)
    return float(np.max(np.abs(np.diff(means))))


def settling_time(t: np.ndarray, y: np.ndarray, setpoint: float, band: float) -> float | None:
    """Time (relative to record start) after which |y - setpoint| <= band for the rest of the record.

    Returns None if the signal never settles.
    """
    t = np.asarray(t, float)
    outside = np.abs(np.asarray(y, float) - setpoint) > band
    if not outside.any():
        return 0.0
    last_out = int(np.flatnonzero(outside)[-1])
    if last_out == len(t) - 1:
        return None
    return float(t[last_out + 1] - t[0])


def time_to_threshold(t: np.ndarray, y: np.ndarray, threshold: float) -> float | None:
    """First time (relative to start) that y falls to or below threshold; None if never."""
    t = np.asarray(t, float)
    idx = np.flatnonzero(np.asarray(y, float) <= threshold)
    return None if idx.size == 0 else float(t[idx[0]] - t[0])
