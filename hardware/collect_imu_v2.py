import serial
import csv
import time
import math
import statistics
from pathlib import Path
from datetime import datetime

PORT = "/dev/cu.usbmodem1101"
BAUD_RATE = 115200
DURATION = 30

output_dir = Path(__file__).parent / "recordings" / "v2"
output_dir.mkdir(parents=True, exist_ok=True)

filename = output_dir / (
    f"imu_v2_{datetime.now():%Y%m%d_%H%M%S}_stationary.csv"
)

columns = [
    "timestamp_ms",
    "ax", "ay", "az",
    "gx", "gy", "gz",
    "host_elapsed_s",
    "sample_index"
]

timestamps = []
invalid_rows = 0

with serial.Serial(PORT, BAUD_RATE, timeout=0.2) as xiao:
    time.sleep(2)
    xiao.reset_input_buffer()

    with filename.open("w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(columns)

        print("GaitTrace V2 | Stationary Baseline")
        print("Recording started. Keep the sensor still.")

        start = time.monotonic()

        while time.monotonic() - start < DURATION:
            raw = xiao.readline()
            host_elapsed = time.monotonic() - start

            if not raw:
                continue

            line = raw.decode(
                "utf-8", errors="replace"
            ).strip()

            values = line.split(",")

            if len(values) != 7:
                invalid_rows += 1
                continue

            try:
                numbers = [float(v) for v in values]
            except ValueError:
                invalid_rows += 1
                continue

            if not all(math.isfinite(v) for v in numbers):
                invalid_rows += 1
                continue

            timestamps.append(numbers[0])
            count = len(timestamps)

            writer.writerow(
                numbers + [round(host_elapsed, 6), count]
            )

            if count % 100 == 0:
                print(f"Collected {count} samples")

print("\n=== Recording Summary ===")
print(f"Samples collected: {len(timestamps)}")
print(f"Invalid rows: {invalid_rows}")

if len(timestamps) > 1:
    intervals = [
        b - a for a, b in zip(timestamps, timestamps[1:])
    ]

    positive = [dt for dt in intervals if dt > 0]

    print(f"Device duration: "
          f"{(timestamps[-1] - timestamps[0]) / 1000:.3f} s")

    print(f"Duplicate timestamps: "
          f"{sum(dt == 0 for dt in intervals)}")

    print(f"Backward timestamps: "
          f"{sum(dt < 0 for dt in intervals)}")

    print(f"Gaps over 100 ms: "
          f"{sum(dt > 100 for dt in intervals)}")

    if positive:
        median_dt = statistics.median(positive)

        print(f"Median interval: {median_dt:.2f} ms")
        print(f"Estimated sampling rate: "
              f"{1000 / median_dt:.2f} Hz")

print(f"Saved to: {filename}")