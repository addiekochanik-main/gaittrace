
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

recordings = Path(__file__).parent / "recordings"

# Load the latest recording
latest = max(
    recordings.glob("*.csv"),
    key=lambda p: p.stat().st_mtime
)

df = pd.read_csv(latest)

# Convert timestamps to elapsed seconds
df["time_s"] = (
    df["timestamp_ms"] - df["timestamp_ms"].iloc[0]
) / 1000

duration = df["time_s"].iloc[-1]
sampling_rate = (len(df) - 1) / duration

print(f"Dataset: {latest.name}")
print(f"Samples: {len(df)}")
print(f"Duration: {duration:.2f} seconds")
print(f"Average sampling rate: {sampling_rate:.2f} Hz")

fig, axes = plt.subplots(2, 1, figsize=(14, 8),
                         sharex=True)

fig.suptitle(
    "GaitTrace V1 | Physical Motion Sensor Experiment",
    fontsize=16,
    fontweight="bold"
)

# Accelerometer
for axis in ["ax", "ay", "az"]:
    axes[0].plot(df["time_s"], df[axis],
                 label=axis, linewidth=1)

axes[0].set_title("Three-Axis Acceleration")
axes[0].set_ylabel("Acceleration (g)")
axes[0].legend()
axes[0].grid(alpha=0.2)

# Gyroscope
for axis in ["gx", "gy", "gz"]:
    axes[1].plot(df["time_s"], df[axis],
                 label=axis, linewidth=1)

axes[1].set_title("Three-Axis Angular Velocity")
axes[1].set_ylabel("Angular velocity (°/s)")
axes[1].set_xlabel("Elapsed time (seconds)")
axes[1].legend()
axes[1].grid(alpha=0.2)

plt.tight_layout()

output = latest.with_suffix(".png")
plt.savefig(output, dpi=300, bbox_inches="tight")

print(f"Graph saved to: {output}")

plt.show()
