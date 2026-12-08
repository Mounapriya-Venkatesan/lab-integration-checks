"""Write a Markdown test report, JSON results, and plots."""

from __future__ import annotations

import datetime as dt
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from . import analysis as A  # noqa: E402
from .checks import load, to_json  # noqa: E402


def _fmt(v):
    if v is None:
        return "n/a"
    return f"{v:.3e}" if (abs(v) < 1e-3 or abs(v) >= 1e4) and v != 0 else f"{v:.4g}"


def plots(data_dir: Path, out: Path, limits: dict) -> list[str]:
    files = []
    df = load(data_dir, "vacuum")
    if df is not None:
        fig, ax = plt.subplots(figsize=(6, 3.2))
        ax.semilogy(df.time_s / 3600, df.pressure_torr, lw=1)
        if "vacuum" in limits:
            ax.axhline(limits["vacuum"]["final_pressure_max_torr"], ls="--", c="r", lw=1, label="final limit")
            ax.legend()
        ax.set(xlabel="time (h)", ylabel="pressure (Torr)", title="Vacuum pump-down")
        fig.tight_layout(); fig.savefig(out / "vacuum.png", dpi=110); plt.close(fig)
        files.append("vacuum.png")
    df = load(data_dir, "laser_power")
    if df is not None:
        p = df.power_norm.to_numpy(); t = df.time_s.to_numpy()
        taus, adev = A.allan_curve(p / p.mean() - 1, A.sample_interval(t))
        fig, (a1, a2) = plt.subplots(1, 2, figsize=(9, 3.2))
        a1.plot(t, p, lw=0.6); a1.set(xlabel="time (s)", ylabel="power (normalized)", title="Laser power")
        a2.loglog(taus, adev, "o-", ms=3)
        if "laser_power" in limits:
            L = limits["laser_power"]
            a2.plot([L["allan_tau_s"]], [L["allan_dev_max"]], "rv", label="limit")
            a2.legend()
        a2.set(xlabel="tau (s)", ylabel="Allan deviation", title="Power stability")
        fig.tight_layout(); fig.savefig(out / "laser_power.png", dpi=110); plt.close(fig)
        files.append("laser_power.png")
    df = load(data_dir, "temperature")
    if df is not None:
        fig, ax = plt.subplots(figsize=(6, 3.2))
        ax.plot(df.time_s, df.temp_C, lw=0.8)
        if "temperature" in limits:
            L = limits["temperature"]
            for s in (-1, 1):
                ax.axhline(L["setpoint_C"] + s * L["settle_band_C"], ls="--", c="r", lw=0.8)
        ax.set(xlabel="time (s)", ylabel="temperature (C)", title="TEC temperature control")
        fig.tight_layout(); fig.savefig(out / "temperature.png", dpi=110); plt.close(fig)
        files.append("temperature.png")
    return files


def write(results, data_dir, limits_path, limits, out_dir) -> Path:
    data_dir, out = Path(data_dir), Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "results.json").write_text(to_json(results))
    imgs = plots(data_dir, out, limits)
    n = {s: sum(r.status == s for r in results) for s in ("PASS", "FAIL", "SKIPPED")}
    verdict = "FAIL" if n["FAIL"] else "PASS"
    synthetic = (data_dir / "SYNTHETIC_DATA.txt").exists()
    lines = [
        "# Subsystem Acceptance Test Report",
        "",
        f"- Generated: {dt.datetime.now().isoformat(timespec='seconds')}",
        f"- Data: `{data_dir}`" + ("  (**SYNTHETIC data**)" if synthetic else ""),
        f"- Limits: `{limits_path}`",
        f"- Overall: **{verdict}** ({n['PASS']} pass, {n['FAIL']} fail, {n['SKIPPED']} skipped)",
        "",
        "| Subsystem | Check | Measured | Unit | Limit | Result |",
        "|---|---|---|---|---|---|",
    ]
    for r in results:
        lines.append(f"| {r.subsystem} | {r.check} | {_fmt(r.measured)} | {r.unit} | {r.limit} | {r.status} |")
    lines += ["", "## Plots", ""] + [f"![{i}]({i})" for i in imgs]
    path = out / "report.md"
    path.write_text("\n".join(lines) + "\n")
    return path
