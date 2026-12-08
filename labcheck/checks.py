"""Load telemetry CSVs, apply limits, return PASS/FAIL/SKIPPED results."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from . import analysis as A

SCHEMAS = {
    "vacuum": ("vacuum.csv", ["time_s", "pressure_torr"]),
    "laser_power": ("laser_power.csv", ["time_s", "power_norm"]),
    "temperature": ("temperature.csv", ["time_s", "temp_C"]),
}


@dataclass
class Result:
    subsystem: str
    check: str
    measured: float | None
    limit: str
    status: str  # PASS / FAIL / SKIPPED
    unit: str = ""


def load(data_dir: str | Path, subsystem: str) -> pd.DataFrame | None:
    fname, cols = SCHEMAS[subsystem]
    path = Path(data_dir) / fname
    if not path.exists():
        return None
    df = pd.read_csv(path)
    missing = [c for c in cols if c not in df.columns]
    if missing:
        raise ValueError(f"{path}: missing columns {missing}; expected {cols}")
    df = df[cols].dropna()
    if df.empty:
        raise ValueError(f"{path}: no data rows")
    A.sample_interval(df["time_s"].to_numpy())  # validates monotonic time
    return df


def _r(sub, name, val, ok, limit, unit=""):
    return Result(sub, name, None if val is None else float(val), limit, "PASS" if ok else "FAIL", unit)


def check_vacuum(df: pd.DataFrame, lim: dict) -> list[Result]:
    t, p = df["time_s"].to_numpy(), df["pressure_torr"].to_numpy()
    out = []
    final = float(np.median(p[-10:]))
    out.append(_r("vacuum", "final pressure (median of last 10 samples)", final,
                  final <= lim["final_pressure_max_torr"], f"<= {lim['final_pressure_max_torr']:.1e}", "Torr"))
    ttt = A.time_to_threshold(t, p, lim["threshold_torr"])
    ttt_h = None if ttt is None else ttt / 3600
    out.append(_r("vacuum", f"time to reach {lim['threshold_torr']:.0e} Torr", ttt_h,
                  ttt_h is not None and ttt_h <= lim["time_to_threshold_max_h"],
                  f"<= {lim['time_to_threshold_max_h']}", "h"))
    win = t >= t[-1] - lim["final_trend_window_h"] * 3600
    slope, _ = A.linear_fit(t[win] / 3600, np.log10(p[win]))
    out.append(_r("vacuum", f"log10 pressure trend, final {lim['final_trend_window_h']} h", slope,
                  slope <= lim["final_trend_max_decades_per_h"],
                  f"<= {lim['final_trend_max_decades_per_h']}", "decades/h"))
    return out


def check_laser(df: pd.DataFrame, lim: dict) -> list[Result]:
    t, p = df["time_s"].to_numpy(), df["power_norm"].to_numpy()
    mean = p.mean()
    y = p / mean - 1
    dt = A.sample_interval(t)
    slope, intercept = A.linear_fit(t, p)
    resid = p - (slope * t + intercept)
    out = []
    rel_rms = float(np.std(resid) / mean)
    out.append(_r("laser_power", "relative RMS noise (detrended)", rel_rms,
                  rel_rms <= lim["relative_rms_max"], f"<= {lim['relative_rms_max']}", "fraction"))
    drift = float(abs(slope) * (t[-1] - t[0]) / mean)
    out.append(_r("laser_power", "linear drift over record", drift,
                  drift <= lim["drift_max_fraction"], f"<= {lim['drift_max_fraction']}", "fraction"))
    adev = A.allan_deviation(y, dt, lim["allan_tau_s"])
    out.append(_r("laser_power", f"Allan deviation at tau = {lim['allan_tau_s']} s", adev,
                  adev <= lim["allan_dev_max"], f"<= {lim['allan_dev_max']}", "fraction"))
    step = A.max_block_step(t, p / mean, lim["step_window_s"])
    out.append(_r("laser_power", f"largest step between {lim['step_window_s']} s means", step,
                  step <= lim["step_max_fraction"], f"<= {lim['step_max_fraction']}", "fraction"))
    return out


def check_temperature(df: pd.DataFrame, lim: dict) -> list[Result]:
    t, T = df["time_s"].to_numpy(), df["temp_C"].to_numpy()
    sp, band = lim["setpoint_C"], lim["settle_band_C"]
    out = []
    ts = A.settling_time(t, T, sp, band)
    out.append(_r("temperature", f"settling time to +/-{band} C of {sp} C", ts,
                  ts is not None and ts <= lim["settle_time_max_s"], f"<= {lim['settle_time_max_s']}", "s"))
    win_s = lim["stability_window_s"]
    names = [(f"peak-to-peak over final {win_s} s", "post_settle_pp_max_C"),
             (f"steady-state error over final {win_s} s", "steady_state_error_max_C")]
    if ts is None or ts > (t[-1] - t[0]) - win_s:
        # never settled, or settled too late to leave a full stability window
        for name, key in names:
            out.append(Result("temperature", name, None, f"<= {lim[key]}", "FAIL", "C"))
        return out
    final = T[t >= t[-1] - win_s]
    pp = float(final.max() - final.min())
    out.append(_r("temperature", names[0][0], pp, pp <= lim[names[0][1]], f"<= {lim[names[0][1]]}", "C"))
    sse = float(abs(final.mean() - sp))
    out.append(_r("temperature", names[1][0], sse, sse <= lim[names[1][1]], f"<= {lim[names[1][1]]}", "C"))
    return out


CHECKERS = {"vacuum": check_vacuum, "laser_power": check_laser, "temperature": check_temperature}


def run_all(data_dir: str | Path, limits: dict) -> list[Result]:
    results: list[Result] = []
    for sub, fn in CHECKERS.items():
        df = load(data_dir, sub)
        if df is None or sub not in limits:
            reason = "no data file" if df is None else "no limits"
            results.append(Result(sub, f"all checks ({reason})", None, "-", "SKIPPED"))
            continue
        results.extend(fn(df, limits[sub]))
    return results


def load_limits(path: str | Path) -> dict:
    return json.loads(Path(path).read_text())


def to_json(results: list[Result]) -> str:
    return json.dumps([asdict(r) for r in results], indent=2)
