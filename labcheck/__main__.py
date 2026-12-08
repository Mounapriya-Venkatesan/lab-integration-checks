"""Command line: python -m labcheck {generate,run} ..."""

from __future__ import annotations

import argparse
import sys

from . import checks, report, synth


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="labcheck", description="Lab subsystem acceptance checks")
    sub = ap.add_subparsers(dest="cmd", required=True)

    g = sub.add_parser("generate", help="write SYNTHETIC telemetry for a scenario")
    g.add_argument("--scenario", choices=synth.SCENARIOS + ("all",), default="all")
    g.add_argument("--out", default="data")
    g.add_argument("--seed", type=int, default=7)

    r = sub.add_parser("run", help="run acceptance checks on a folder of CSVs")
    r.add_argument("--data", required=True, help="folder with vacuum.csv / laser_power.csv / temperature.csv")
    r.add_argument("--limits", default="limits/testbed_default.json")
    r.add_argument("--out", required=True, help="report output folder")

    a = ap.parse_args(argv)
    if a.cmd == "generate":
        for s in synth.SCENARIOS if a.scenario == "all" else (a.scenario,):
            print("wrote", synth.generate(s, a.out, a.seed))
        return 0

    limits = checks.load_limits(a.limits)
    results = checks.run_all(a.data, limits)
    path = report.write(results, a.data, a.limits, limits, a.out)
    for x in results:
        print(f"{x.status:8s} {x.subsystem:12s} {x.check}")
    print("report:", path)
    return 1 if any(x.status == "FAIL" for x in results) else 0


if __name__ == "__main__":
    sys.exit(main())
