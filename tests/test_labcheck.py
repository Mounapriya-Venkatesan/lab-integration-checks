import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from labcheck import analysis as A
from labcheck import checks, synth
from labcheck.__main__ import main

ROOT = Path(__file__).resolve().parents[1]
LIMITS = checks.load_limits(ROOT / "limits" / "testbed_default.json")


# ---------- analysis ----------

def test_allan_white_noise_scales_as_inverse_sqrt_tau():
    rng = np.random.default_rng(0)
    sigma = 1e-3
    y = rng.normal(0, sigma, 200_000)
    for tau in (1, 10, 100):
        expected = sigma / np.sqrt(tau)
        assert A.allan_deviation(y, 1.0, tau) == pytest.approx(expected, rel=0.15)


def test_allan_rejects_too_long_tau():
    with pytest.raises(ValueError):
        A.allan_deviation(np.zeros(10), 1.0, 10)


def test_settling_time_and_never_settles():
    t = np.arange(10.0)
    y = np.array([0, 5, 9, 10.5, 10.1, 9.95, 10.0, 10.02, 9.99, 10.0])
    assert A.settling_time(t, y, 10.0, 0.2) == 4.0
    assert A.settling_time(t, np.zeros(10), 10.0, 0.2) is None


def test_time_to_threshold():
    t = np.arange(5.0)
    assert A.time_to_threshold(t, np.array([5, 4, 3, 2, 1.0]), 2.5) == 3.0
    assert A.time_to_threshold(t, np.full(5, 9.0), 2.5) is None


def test_step_detection():
    t = np.arange(100.0)
    y = np.ones(100); y[50:] += 0.05
    assert A.max_block_step(t, y, 10) == pytest.approx(0.05)


def test_non_monotonic_time_rejected():
    with pytest.raises(ValueError):
        A.sample_interval(np.array([0, 1, 1, 2.0]))


# ---------- scenarios: each fault trips its own checks, nothing else ----------

def _status(results):
    return {(r.subsystem, r.check): r.status for r in results}


@pytest.fixture(scope="module")
def scenario_results(tmp_path_factory):
    base = tmp_path_factory.mktemp("data")
    return {s: checks.run_all(synth.generate(s, base), LIMITS) for s in synth.SCENARIOS}


def test_nominal_all_pass(scenario_results):
    assert all(r.status == "PASS" for r in scenario_results["nominal"])


@pytest.mark.parametrize("scenario,subsystem", [
    ("vacuum_leak", "vacuum"),
    ("laser_drift", "laser_power"),
    ("temp_oscillation", "temperature"),
])
def test_fault_isolated_to_subsystem(scenario_results, scenario, subsystem):
    res = scenario_results[scenario]
    failing = {r.subsystem for r in res if r.status == "FAIL"}
    assert failing == {subsystem}


def test_laser_drift_trips_drift_and_step(scenario_results):
    st = _status(scenario_results["laser_drift"])
    assert st[("laser_power", "linear drift over record")] == "FAIL"
    assert st[("laser_power", "largest step between 10 s means")] == "FAIL"


# ---------- I/O and CLI ----------

def test_missing_file_is_skipped(tmp_path):
    pd.DataFrame({"time_s": np.arange(1200.0), "temp_C": np.full(1200, 25.0)}).to_csv(
        tmp_path / "temperature.csv", index=False)
    res = checks.run_all(tmp_path, LIMITS)
    skipped = {r.subsystem for r in res if r.status == "SKIPPED"}
    assert skipped == {"vacuum", "laser_power"}
    assert all(r.status == "PASS" for r in res if r.subsystem == "temperature")


def test_bad_schema_raises(tmp_path):
    pd.DataFrame({"t": [0, 1], "T": [1, 2]}).to_csv(tmp_path / "temperature.csv", index=False)
    with pytest.raises(ValueError, match="missing columns"):
        checks.load(tmp_path, "temperature")


def test_cli_exit_codes_and_report(tmp_path):
    assert main(["generate", "--out", str(tmp_path / "d")]) == 0
    lim = str(ROOT / "limits" / "testbed_default.json")
    assert main(["run", "--data", str(tmp_path / "d" / "nominal"), "--limits", lim,
                 "--out", str(tmp_path / "r1")]) == 0
    assert main(["run", "--data", str(tmp_path / "d" / "vacuum_leak"), "--limits", lim,
                 "--out", str(tmp_path / "r2")]) == 1
    rep = (tmp_path / "r2" / "report.md").read_text()
    assert "SYNTHETIC" in rep and "| FAIL |" in rep
    assert json.loads((tmp_path / "r2" / "results.json").read_text())
    assert (tmp_path / "r2" / "vacuum.png").exists()
