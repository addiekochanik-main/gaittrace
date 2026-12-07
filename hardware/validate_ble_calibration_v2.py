import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import json
from pathlib import Path

root = Path(__file__).parent

recordings = root / "recordings" / "v2"

calibration_path = (
    root / "analysis" / "v2" / "calibration"
    / "gyro_calibration.json"
)

output_dir = (
    root / "analysis" / "v2" / "wireless_calibration"
)

output_dir.mkdir(parents=True, exist_ok=True)

AXES = ["gx", "gy", "gz"]

# Load existing calibration parameters
with calibration_path.open() as f:
    calibration = json.load(f)

bias = pd.Series(calibration["gyroscope_bias"])

files = sorted(
    recordings.glob("*_ble_stationary_trial_*.csv")
)

if len(files) != 2:
    raise ValueError(
        f"Expected 2 wireless stationary trials, "
        f"found {len(files)}."
    )

results = []

fig, axes = plt.subplots(
    2, 2, figsize=(14, 9)
)

fig.suptitle(
    "GaitTrace V2 | Wireless Gyroscope Calibration",
    fontsize=16,
    fontweight="bold"
)

print("=== GaitTrace V2 | Wireless Calibration ===")

print("\nExisting USB-derived calibration offsets:")
print(bias.round(6))

for i, file in enumerate(files):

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

    reduction = (1 - after / before) * 100

    results.append({
        "recording": file.name,
        "samples": len(df),
        "raw_mean_magnitude": before,
        "corrected_mean_magnitude": after,
        "reduction_percent": reduction
    })

    for axis in AXES:
        df[f"{axis}_corrected"] = corrected[axis]

        axes[i, 0].plot(
            time_s, raw[axis], label=axis
        )

        axes[i, 1].plot(
            time_s, corrected[axis], label=axis
        )

    df["gyro_mag_raw"] = raw_mag
    df["gyro_mag_corrected"] = corrected_mag

    df.to_csv(
        output_dir / f"{file.stem}_calibrated.csv",
        index=False
    )

    limit = max(
        np.abs(raw.to_numpy()).max(),
        np.abs(corrected.to_numpy()).max(),
        0.1
    ) * 1.1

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
        f"Wireless Trial {i + 1} | Before"
    )

    axes[i, 1].set_title(
        f"Wireless Trial {i + 1} | After"
    )

results_df = pd.DataFrame(results)

results_df.to_csv(
    output_dir / "wireless_calibration_results.csv",
    index=False
)

print("\n=== Wireless Calibration Results ===")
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
    f"Average reduction: "
    f"{results_df.reduction_percent.mean():.2f}%"
)

plt.tight_layout()

plt.savefig(
    output_dir / "wireless_calibration_comparison.png",
    dpi=300,
    bbox_inches="tight"
)

print(f"\nResults saved to: {output_dir}")

plt.show()