
import argparse
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path

parser = argparse.ArgumentParser(
    description="Visualize GaitTrace V2 IMU recordings"
)

parser.add_argument("file", type=Path)
parser.add_argument("--title", default="IMU Recording")
args = parser.parse_args()

file = args.file

df = pd.read_csv(file)

df["time_s"] = (
    df["timestamp_ms"] - df["timestamp_ms"].iloc[0]
) / 1000

df["accel_mag"] = np.sqrt(
    df.ax**2 + df.ay**2 + df.az**2
)

df["gyro_mag"] = np.sqrt(
    df.gx**2 + df.gy**2 + df.gz**2
)

fig, axes = plt.subplots(
    4, 1, figsize=(14, 12), sharex=True
)

fig.suptitle(
    f"GaitTrace V2 | {args.title}",
    fontsize=16,
    fontweight="bold"
)

for axis in ["ax", "ay", "az"]:
    axes[0].plot(df.time_s, df[axis], label=axis)

axes[0].set_title("Three-Axis Acceleration")
axes[0].set_ylabel("Acceleration (g)")
axes[0].legend()

for axis in ["gx", "gy", "gz"]:
    axes[1].plot(df.time_s, df[axis], label=axis)

axes[1].set_title("Three-Axis Angular Velocity")
axes[1].set_ylabel("Rotation (deg/s)")
axes[1].legend()

axes[2].plot(df.time_s, df.accel_mag)
axes[2].axhline(1, linestyle="--", color="red")
axes[2].set_title("Acceleration Magnitude")
axes[2].set_ylabel("Acceleration (g)")

axes[3].plot(df.time_s, df.gyro_mag)
axes[3].set_title("Angular Velocity Magnitude")
axes[3].set_ylabel("Rotation (deg/s)")
axes[3].set_xlabel("Elapsed Time (seconds)")

for ax in axes:
    ax.grid(alpha=0.25)

plt.tight_layout()

output = file.with_suffix(".png")
plt.savefig(output, dpi=300, bbox_inches="tight")

print(f"\nRecording: {file.name}")
print(f"Samples: {len(df)}")
print(f"\nGaitTrace V2 | {args.title}")

print(
    df[
        ["ax", "ay", "az", "gx", "gy", "gz",
         "accel_mag", "gyro_mag"]
    ].agg(["mean", "std", "min", "max"]).round(6)
)

print(f"\nGraph saved to: {output}")

plt.show()
