"""Capture the MAX6675 logger's serial output to a labcheck-ready CSV.

Usage:
    pip install pyserial
    python tools/capture_serial.py --port COM3 --out real/temperature.csv --minutes 20
    (macOS: --port /dev/cu.usbmodem1101   Linux: --port /dev/ttyACM0)

Stops after --minutes, or press Ctrl+C to stop early; the file is kept either way.
Opening the port resets most Arduinos, so the script waits for the sketch's
"time_s,temp_C" header and keeps only rows after it.
"""
import argparse
import os
import sys
import time

import serial  # pyserial


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", required=True, help="serial port, e.g. COM3 or /dev/ttyACM0")
    ap.add_argument("--baud", type=int, default=115200, help="must match Serial.begin() in the sketch")
    ap.add_argument("--out", default="real/temperature.csv")
    ap.add_argument("--minutes", type=float, default=None, help="stop after this long (default: until Ctrl+C)")
    a = ap.parse_args()

    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    deadline = time.time() + a.minutes * 60 if a.minutes else None
    rows, last_t, seen_header = 0, None, False

    with serial.Serial(a.port, a.baud, timeout=2) as ser, open(a.out, "w", newline="") as f:
        f.write("time_s,temp_C\n")
        print(f"Logging {a.port} -> {a.out}  (Ctrl+C to stop)")
        try:
            while deadline is None or time.time() < deadline:
                line = ser.readline().decode("ascii", errors="ignore").strip()
                if not line:
                    continue
                if line == "time_s,temp_C":
                    if seen_header and rows:
                        print("Board reset mid-run (timestamps restarted); stopping so the file stays valid.")
                        break
                    seen_header = True
                    continue
                if not seen_header:
                    continue  # boot noise before the header
                try:
                    t_s, temp = (float(x) for x in line.split(","))
                except ValueError:
                    continue  # partial or garbled line
                if last_t is not None and t_s <= last_t:
                    continue  # labcheck requires strictly increasing time
                f.write(f"{t_s:.3f},{temp:.2f}\n")
                f.flush()
                last_t, rows = t_s, rows + 1
                if rows % 30 == 0:
                    print(f"  {rows} rows, t={t_s:.0f} s, T={temp:.2f} C")
        except KeyboardInterrupt:
            pass

    print(f"Saved {rows} rows to {a.out}")
    if rows == 0:
        print("No data: check the port, baud rate, and that the thermocouple is connected (open TC gives no rows).")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
