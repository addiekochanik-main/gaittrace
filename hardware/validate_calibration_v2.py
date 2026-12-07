import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import json
from pathlib import Path

root = Path(__file__).parent
recordings = root / "recordings" / "v2"

calibration_dir = root / "analysis" / "v2" / "calibration"

output_dir = root / "analysis" / "v2" / "validation"
output_dir.mkdir(parents=True, exist_ok=True)

AXES = ["gx", "gy", "gz"]

# Load existing calibration without recalculating it
with (calibration_dir / "gyro_calibration.json").open() as f:
    calibration = json.load(f)

bias = pd.Series(calibration["gyroscope_bias"])

# Load fresh power-cycle recording
file = max(
    recordings.glob("*_power_cycle_trial_1.csv"),
    key=lambda p: p.stat().st_mtime
)

df = pd.read_csv(file)

time_s = (
    df.timestamp_ms - df.timestamp_ms.iloc[0]
) / 1000

raw = df[AXES]
corrected = raw - bias

raw_mag = np.linalg.norm(raw.to_numpy(), axis=1)
corrected_mag = np.linalg.norm(
    corrected.to_numpy(), axis=1
)

before = raw_mag.mean()
after = corrected_mag.mean()

reduction = (1 - after / before) * 100

print("=== GaitTrace V2 | Power Cycle Validation ===")
print(f"Recording: {file.name}")
print(f"Samples: {len(df)}")

print("\nOriginal calibration offsets:")
print(bias.round(6))

print("\nNew stationary axis means:")
print(raw.mean().round(6))

print("\nResidual axis offsets after correction:")
print(corrected.mean().round(6))

print("\n=== Validation Results ===")
print(f"Before: {before:.6f} deg/s")
print(f"After: {after:.6f} deg/s")
print(f"Reduction: {reduction:.2f}%")

# Preserve raw and corrected data
for axis in AXES:
    df[f"{axis}_corrected"] = corrected[axis]

df["gyro_mag_raw"] = raw_mag
df["gyro_mag_corrected"] = corrected_mag

df.to_csv(
    output_dir / f"{file.stem}_calibrated.csv",
    index=False
)

results = pd.DataFrame([{
    "recording": file.name,
    "samples": len(df),
    "raw_mean_magnitude": before,
    "corrected_mean_magnitude": after,
    "reduction_percent": reduction
}])

results.to_csv(
    output_dir / "power_cycle_results.csv",
    index=False
)

# Generate comparison graphs
fig, axes = plt.subplots(
    2, 1, figsize=(14, 8), sharex=True
)

fig.suptitle(
    "GaitTrace V2 | Calibration After Power Cycle",
    fontsize=16,
    fontweight="bold"
)

for axis in AXES:
    axes[0].plot(time_s, raw[axis], label=axis)
    axes[1].plot(time_s, corrected[axis], label=axis)

limit = max(
    np.abs(raw.to_numpy()).max(),
    np.abs(corrected.to_numpy()).max(),
    0.1
) * 1.1

axes[0].set_title("Before Calibration")
axes[1].set_title("After Applying Existing Calibration")

for ax in axes:
    ax.set_ylim(-limit, limit)
    ax.axhline(0, color="black", linestyle="--", alpha=0.5)
    ax.set_ylabel("Angular Velocity (deg/s)")
    ax.legend()
    ax.grid(alpha=0.25)

axes[1].set_xlabel("Elapsed Time (seconds)")

plt.tight_layout()

plt.savefig(
    output_dir / "power_cycle_comparison.png",
    dpi=300,
    bbox_inches="tight"
)

print(f"\nResults saved to: {output_dir}")

plt.show()