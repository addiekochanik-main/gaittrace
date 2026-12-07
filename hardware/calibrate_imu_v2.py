import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import json
from pathlib import Path

root = Path(__file__).parent
recordings = root / "recordings" / "v2"
output_dir = root / "analysis" / "v2" / "calibration"

output_dir.mkdir(parents=True, exist_ok=True)

AXES = ["gx", "gy", "gz"]

# Identify calibration and evaluation datasets
floor_files = sorted(
    recordings.glob("*_floor_trial_*.csv")
)

desk_files = sorted(
    recordings.glob("*_desk_trial_*.csv")
)

if len(floor_files) != 3 or len(desk_files) != 2:
    raise ValueError(
        f"Expected 3 floor and 2 desk trials. "
        f"Found {len(floor_files)} floor and "
        f"{len(desk_files)} desk trials."
    )

# Calculate gyroscope bias from floor trials
floor_data = pd.concat(
    [pd.read_csv(file) for file in floor_files],
    ignore_index=True
)

bias = floor_data[AXES].mean()

print("=== GaitTrace V2 | Gyroscope Calibration ===")

print("\nCalibration dataset:")
print(f"Floor trials: {len(floor_files)}")
print(f"Total samples: {len(floor_data)}")

print("\nEstimated gyroscope bias (deg/s):")

for axis in AXES:
    print(f"{axis}: {bias[axis]:.6f}")

# Save calibration parameters
calibration = {
    "device": "XIAO nRF52840 Sense",
    "units": "degrees_per_second",
    "method": "stationary_mean_bias",
    "calibration_files": [
        file.name for file in floor_files
    ],
    "sample_count": len(floor_data),
    "gyroscope_bias": {
        axis: float(bias[axis])
        for axis in AXES
    }
}

with (output_dir / "gyro_calibration.json").open("w") as file:
    json.dump(calibration, file, indent=4)

# Evaluate on separate desk recordings
results = []

fig, axes = plt.subplots(
    2, 2, figsize=(14, 9)
)

fig.suptitle(
    "GaitTrace V2 | Gyroscope Bias Calibration",
    fontsize=16,
    fontweight="bold"
)

for i, file in enumerate(desk_files):

    df = pd.read_csv(file)

    time_s = (
        df.timestamp_ms - df.timestamp_ms.iloc[0]
    ) / 1000

    raw = df[AXES]

    corrected = raw - bias

    raw_mag = np.linalg.norm(
        raw.to_numpy(), axis=1
    )

    corrected_mag = np.linalg.norm(
        corrected.to_numpy(), axis=1
    )

    before = raw_mag.mean()
    after = corrected_mag.mean()

    reduction = (
        (before - after) / before * 100
        if before > 0 else np.nan
    )

    results.append({
        "recording": file.name,
        "samples": len(df),
        "raw_mean_magnitude": before,
        "corrected_mean_magnitude": after,
        "raw_std_magnitude": raw_mag.std(ddof=1),
        "corrected_std_magnitude": corrected_mag.std(ddof=1),
        "magnitude_reduction_percent": reduction
    })

    # Preserve raw data and add corrected channels
    for axis in AXES:
        df[f"{axis}_corrected"] = corrected[axis]

    df["gyro_mag_raw"] = raw_mag
    df["gyro_mag_corrected"] = corrected_mag

    df.to_csv(
        output_dir / f"{file.stem}_calibrated.csv",
        index=False
    )

    # Plot individual axes before and after
    for axis in AXES:
        axes[i, 0].plot(
            time_s, raw[axis], label=axis
        )

        axes[i, 1].plot(
            time_s, corrected[axis], label=axis
        )

    # Use identical vertical scales for fair comparison
    limit = max(
        np.abs(raw.to_numpy()).max(),
        np.abs(corrected.to_numpy()).max()
    ) * 1.1

    limit = max(limit, 0.1)

    for j in range(2):
        axes[i, j].set_ylim(-limit, limit)
        axes[i, j].axhline(
            0, color="black",
            linestyle="--", alpha=0.5
        )
        axes[i, j].set_xlabel("Time (s)")
        axes[i, j].set_ylabel("Angular velocity (deg/s)")
        axes[i, j].legend()
        axes[i, j].grid(alpha=0.25)

    axes[i, 0].set_title(
        f"Desk Trial {i + 1} | Before Calibration"
    )

    axes[i, 1].set_title(
        f"Desk Trial {i + 1} | After Calibration"
    )

results_df = pd.DataFrame(results)

results_df.to_csv(
    output_dir / "calibration_results.csv",
    index=False
)

print("\n=== Independent Desk Trial Results ===")

print(results_df.round(6).to_string(index=False))

print("\n=== Overall Results ===")

print(
    f"Mean magnitude before: "
    f"{results_df.raw_mean_magnitude.mean():.6f} deg/s"
)

print(
    f"Mean magnitude after: "
    f"{results_df.corrected_mean_magnitude.mean():.6f} deg/s"
)

print(
    f"Average percentage reduction: "
    f"{results_df.magnitude_reduction_percent.mean():.2f}%"
)

plt.tight_layout()

plt.savefig(
    output_dir / "gyro_calibration_comparison.png",
    dpi=300,
    bbox_inches="tight"
)

print(f"\nResults saved to: {output_dir}")

plt.show()