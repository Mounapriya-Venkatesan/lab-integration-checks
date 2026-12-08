# labcheck: lab subsystem acceptance checks

A small Python tool that reads time-series telemetry from three lab-testbed subsystems,
runs pass/fail acceptance checks against limits kept in a JSON file, and writes a test
report (Markdown table, JSON results, plots). It exits with code 1 when any check fails,
so it can run in CI or at the end of a lab procedure.

| Subsystem | Input file | Checks |
|---|---|---|
| Vacuum | `vacuum.csv` (`time_s, pressure_torr`) | final pressure, time to reach a threshold, log-pressure trend over the final window |
| Laser power | `laser_power.csv` (`time_s, power_norm`) | detrended relative RMS noise, linear drift, Allan deviation at a chosen tau, largest step between block means (mode-hop detector) |
| TEC temperature | `temperature.csv` (`time_s, temp_C`) | settling time into a band around the setpoint, peak-to-peak and steady-state error over a final stability window |

Any file that is missing is reported as SKIPPED, so you can run a single subsystem.

> **Data notice.** Everything under `data/` and `sample_output/` is **synthetic**, made by
> `labcheck/synth.py` from simple models. The limits in `limits/testbed_default.json` are
> illustrative and are not specifications for any real instrument or company system.

## Setup

```bash
python3 -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Tested with Python 3.13, NumPy, pandas, matplotlib and pytest.

## Run

```bash
python -m pytest -q                                   # 14 tests
python -m labcheck generate --out data                # 4 synthetic scenarios
python -m labcheck run --data data/nominal --limits limits/testbed_default.json --out sample_output/nominal
python -m labcheck run --data data/laser_drift --limits limits/testbed_default.json --out sample_output/laser_drift
```

## Recorded results (synthetic data, seed 7)

| Scenario | Injected fault | Checks failed | Exit code |
|---|---|---|---|
| nominal | none | 0 of 10 | 0 |
| vacuum_leak | base pressure stalls near 3e-10 Torr and creeps up | 2 (final pressure, time to 1e-9 Torr) | 1 |
| laser_drift | 3 %/h drift plus a 2 % step at t = 2000 s | 4 (RMS, drift, Allan deviation, step) | 1 |
| temp_oscillation | 30 mK sustained oscillation, 60 s period | 1 (peak-to-peak over final 300 s) | 1 |

Each fault failed only the checks of its own subsystem. One known limitation: the
vacuum trend check did **not** trip on `vacuum_leak`, because the slow creep is about
0.01 decade/h, inside the 0.02 decade/h limit that tolerates gauge scatter. That scenario
is caught by the other two vacuum checks.

## How it works

- `labcheck/analysis.py`: metrics in plain NumPy. The Allan deviation is the overlapping
  estimator computed from the integrated fractional signal; a test confirms that white
  noise gives sigma/sqrt(tau) to within 15 %.
- `labcheck/checks.py`: loads each CSV, validates the columns and that timestamps increase,
  applies limits, returns PASS/FAIL/SKIPPED results.
- `labcheck/report.py`: writes `report.md`, `results.json` and PNG plots.
- `labcheck/synth.py`: synthetic scenarios with deterministic seeds.
- `tools/capture_serial.py`: records the Arduino logger's serial output to a labcheck-ready CSV.
- `tests/test_labcheck.py`: metric correctness, fault isolation per scenario, schema errors,
  missing-file handling, and CLI exit codes.

## Using it with real data (your own TEC rig)

1. Wire the MAX6675 and upload `arduino/max6675_logger.ino` (set the pins first; this sketch
   has **not** been compiled or run on hardware yet).
2. Close the Arduino Serial Monitor, then record the serial output to `real/temperature.csv`.
   Start recording before you switch on the TEC or change its setpoint (settling time is
   measured from the first row), and record for at least settle time + stability window:
   ```bash
   pip install pyserial
   python tools/capture_serial.py --port COM3 --out real/temperature.csv --minutes 20
   ```
   Use `/dev/cu.usbmodem…` on macOS or `/dev/ttyACM0` on Linux. The script skips boot noise
   and garbled lines and keeps timestamps strictly increasing, as labcheck requires.
3. Edit `limits/tec_rig_example.json` to your setpoint and test-plan limits. The MAX6675
   reads in 0.25 C steps, so bands tighter than about 0.5 C mean little.
4. `python -m labcheck run --data real --limits limits/tec_rig_example.json --out real_report`
