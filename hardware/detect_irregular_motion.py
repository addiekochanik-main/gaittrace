
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

recordings = Path(__file__).parent / "recordings"

WINDOW = 1.0
STEP = 0.25

def load_recording(file):
    df = pd.read_csv(file)
    df["time_s"] = (
        df["timestamp_ms"] - df["timestamp_ms"].iloc[0]
    ) / 1000

    dt = np.diff(df["time_s"])

    if np.any(dt <= 0) or np.max(dt) > 0.1:
        raise ValueError(f"Timestamp issue: {file.name}")

    df["acc_mag"] = np.sqrt(
        df["ax"]**2 + df["ay"]**2 + df["az"]**2
    )

    df["gyro_mag"] = np.sqrt(
        df["gx"]**2 + df["gy"]**2 + df["gz"]**2
    )

    return df

def extract_features(df, start, end):
    rows = []

    for t in np.arange(start, end - WINDOW, STEP):
        w = df[
            (df.time_s >= t) &
            (df.time_s < t + WINDOW)
        ]

        if len(w) < 20:
            continue

        rows.append({
            "time_s": t + WINDOW / 2,
            "acc_std": w.acc_mag.std(),
            "acc_range": w.acc_mag.max() - w.acc_mag.min(),
            "gyro_mean": w.gyro_mag.mean(),
            "gyro_std": w.gyro_mag.std()
        })

    return pd.DataFrame(rows)

# Establish reference movement from previous trials
baseline = []

for file in sorted(
    recordings.glob("*_repeatability_trial_*.csv")
):
    df = load_recording(file)
    baseline.append(extract_features(df, 8, 24))

baseline = pd.concat(baseline, ignore_index=True)

features = [
    "acc_std",
    "acc_range",
    "gyro_mean",
    "gyro_std"
]

center = baseline[features].median()

# Robust scaling using median absolute deviation
scale = (
    baseline[features] - center
).abs().median() * 1.4826

scale = scale.clip(lower=0.000001)

def anomaly_score(data):
    z = (data[features] - center) / scale
    return np.sqrt((z**2).mean(axis=1))

baseline_scores = anomaly_score(baseline)
threshold = baseline_scores.quantile(0.99)

# Evaluate separate irregular motion recording
test_file = max(
    recordings.glob("*_irregular_motion.csv"),
    key=lambda p: p.stat().st_mtime
)

test = load_recording(test_file)

# Exclude pickup and set-down transitions
result = extract_features(test, 5, 26)

result["anomaly_score"] = anomaly_score(result)
result["flagged"] = result.anomaly_score > threshold

print("=== GaitTrace Irregular Motion Detection ===")
print(f"Reference windows: {len(baseline)}")
print(f"Test windows: {len(result)}")
print(f"Anomaly threshold: {threshold:.4f}")
print(f"Flagged windows: {result.flagged.sum()}")

print("\nFlagged window centers:")
print(result.loc[
    result.flagged,
    ["time_s", "anomaly_score"]
].round(3).to_string(index=False))

fig, axes = plt.subplots(
    3, 1, figsize=(14, 10), sharex=True
)

fig.suptitle(
    "GaitTrace V1 | Irregular Motion Detection",
    fontsize=16, fontweight="bold"
)

axes[0].plot(test.time_s, test.acc_mag)
axes[0].set_ylabel("Acceleration (g)")
axes[0].set_title("Acceleration Magnitude")

axes[1].plot(test.time_s, test.gyro_mag)
axes[1].set_ylabel("Rotation (deg/s)")
axes[1].set_title("Angular Velocity Magnitude")

axes[2].plot(
    result.time_s,
    result.anomaly_score,
    label="Anomaly score"
)

axes[2].axhline(
    threshold,
    color="red",
    linestyle="--",
    label="Detection threshold"
)

for _, row in result[result.flagged].iterrows():
    axes[2].axvspan(
        row.time_s - STEP / 2,
        row.time_s + STEP / 2,
        color="red",
        alpha=0.15
    )

axes[2].set_title("Window-Based Anomaly Detection")
axes[2].set_ylabel("Anomaly score")
axes[2].set_xlabel("Elapsed time (seconds)")
axes[2].legend()

for ax in axes:
    ax.grid(alpha=0.2)

plt.tight_layout()

output = test_file.with_name(
    test_file.stem + "_detection.png"
)

plt.savefig(output, dpi=300, bbox_inches="tight")

result.to_csv(
    test_file.with_name(
        test_file.stem + "_scores.csv"
    ),
    index=False
)

plt.show()
