import serial
import csv
import time
import math
from pathlib import Path
from datetime import datetime

PORT = "/dev/cu.usbmodemE8F60AD44FBC2"
BAUD_RATE = 115200
DURATION = 30

output_dir = Path(__file__).parent / "recordings"
output_dir.mkdir(exist_ok=True)

filename = output_dir / (
    f"imu_{datetime.now():%Y%m%d_%H%M%S}.csv"
)

columns = [
    "timestamp_ms",
    "ax", "ay", "az",
    "gx", "gy", "gz"
]

count = 0

with serial.Serial(PORT, BAUD_RATE, timeout=1) as arduino:
    time.sleep(2)
    arduino.reset_input_buffer()

    with filename.open("w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(columns)

        print("Recording started!")
        start = time.monotonic()

        while time.monotonic() - start < DURATION:
            line = arduino.readline().decode(
                "utf-8", errors="ignore"
            ).strip()

            values = line.split(",")

            if len(values) != 7:
                continue

            try:
                numbers = [float(v) for v in values]
            except ValueError:
                continue

            if not all(math.isfinite(v) for v in numbers):
                continue

            writer.writerow(values)
            count += 1

            if count % 50 == 0:
                print(f"Collected {count} samples")

print(f"Recording complete: {count} samples")
print(f"Saved to: {filename}")
