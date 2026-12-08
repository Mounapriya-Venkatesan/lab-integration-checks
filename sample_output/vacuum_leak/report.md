# Subsystem Acceptance Test Report

- Generated: 2026-12-08T16:18:03
- Data: `data/vacuum_leak`  (**SYNTHETIC data**)
- Limits: `limits/testbed_default.json`
- Overall: **FAIL** (8 pass, 2 fail, 0 skipped)

| Subsystem | Check | Measured | Unit | Limit | Result |
|---|---|---|---|---|---|
| vacuum | final pressure (median of last 10 samples) | 1.323e-09 | Torr | <= 1.0e-10 | FAIL |
| vacuum | time to reach 1e-09 Torr | n/a | h | <= 24 | FAIL |
| vacuum | log10 pressure trend, final 2 h | 0.005776 | decades/h | <= 0.02 | PASS |
| laser_power | relative RMS noise (detrended) | 9.972e-04 | fraction | <= 0.005 | PASS |
| laser_power | linear drift over record | 0.001962 | fraction | <= 0.01 | PASS |
| laser_power | Allan deviation at tau = 100 s | 1.172e-04 | fraction | <= 0.002 | PASS |
| laser_power | largest step between 10 s means | 0.001144 | fraction | <= 0.01 | PASS |
| temperature | settling time to +/-0.05 C of 25.0 C | 148 | s | <= 300 | PASS |
| temperature | peak-to-peak over final 300 s | 0.005258 | C | <= 0.02 | PASS |
| temperature | steady-state error over final 300 s | 1.443e-05 | C | <= 0.01 | PASS |

## Plots

![vacuum.png](vacuum.png)
![laser_power.png](laser_power.png)
![temperature.png](temperature.png)
