# Subsystem Acceptance Test Report

- Generated: 2026-12-08T16:18:04
- Data: `data/laser_drift`  (**SYNTHETIC data**)
- Limits: `limits/testbed_default.json`
- Overall: **FAIL** (6 pass, 4 fail, 0 skipped)

| Subsystem | Check | Measured | Unit | Limit | Result |
|---|---|---|---|---|---|
| vacuum | final pressure (median of last 10 samples) | 5.717e-11 | Torr | <= 1.0e-10 | PASS |
| vacuum | time to reach 1e-09 Torr | 18.12 | h | <= 24 | PASS |
| vacuum | log10 pressure trend, final 2 h | -0.01039 | decades/h | <= 0.02 | PASS |
| laser_power | relative RMS noise (detrended) | 0.005058 | fraction | <= 0.005 | FAIL |
| laser_power | linear drift over record | 0.05819 | fraction | <= 0.01 | FAIL |
| laser_power | Allan deviation at tau = 100 s | 0.002125 | fraction | <= 0.002 | FAIL |
| laser_power | largest step between 10 s means | 0.01979 | fraction | <= 0.01 | FAIL |
| temperature | settling time to +/-0.05 C of 25.0 C | 148 | s | <= 300 | PASS |
| temperature | peak-to-peak over final 300 s | 0.005258 | C | <= 0.02 | PASS |
| temperature | steady-state error over final 300 s | 1.443e-05 | C | <= 0.01 | PASS |

## Plots

![vacuum.png](vacuum.png)
![laser_power.png](laser_power.png)
![temperature.png](temperature.png)
