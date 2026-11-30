
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

recordings = Path(__file__).parent / "recordings"

WINDOW = 4.0
STEP = 0.25
TARGET_HZ = 0.5

def load_recording(file):
    df = pd.read_csv(file)

    df["time_s"] = (
        df["timestamp_ms"] -
        df["timestamp_ms"].iloc[0]
    ) / 1000

    dt = np.diff(df["time_s"])

    if np.any(dt <= 0) or np.max(dt) > 0.1:
        raise ValueError(f"Timestamp issue: {file.name}")

    return df

def extract_features(df, start, end):
    rows = []
    fs = 1 / np.median(np.diff(df.time_s))

    for t in np.arange(start, end - WINDOW + 0.001, STEP):
        w = df[
            (df.time_s >= t) &
            (df.time_s < t + WINDOW)
        ]

        if len(w) < 100:
            continue

        # Resample all three gyroscope axes
        uniform_t = np.arange(
            w.time_s.iloc[0],
            w.time_s.iloc[-1],
            1 / fs
        )

        signal = np.column_stack([
            np.interp(uniform_t, w.time_s, w[axis])
            for axis in ["gx", "gy", "gz"]
        ])

        # Remove constant offsets
        signal -= signal.mean(axis=0)

        # Normalize overall movement intensity
        rms = np.sqrt(np.mean(np.sum(signal**2, axis=1)))

        if rms < 2.0:
            continue

        signal /= rms

        # Frequency-domain analysis
        windowed = signal * np.hanning(len(signal))[:, None]

        power = np.sum(
            np.abs(np.fft.rfft(windowed, axis=0))**2,
            axis=1
        )

        freq = np.fft.rfftfreq(len(signal), d=1 / fs)

        valid = (freq >= 0.25) & (freq <= 5)

        p = power[valid]
        f = freq[valid]

        probability = p / (p.sum() + 1e-12)

        entropy = -np.sum(
            probability * np.log(probability + 1e-12)
        ) / np.log(len(probability))

        dominant = f[np.argmax(p)]

        # Autocorrelation at expected cycle duration
        lag = int(round(fs / TARGET_HZ))

        a = signal[:-lag]
        b = signal[lag:]

        correlation = np.sum(a * b) / (
            np.sqrt(np.sum(a**2) * np.sum(b**2))
            + 1e-12
        )

        # Energy outside the expected rhythm
        outside = np.abs(f - TARGET_HZ) > 0.30

        off_rhythm = p[outside].sum() / (
            p.sum() + 1e-12
        )

        rows.append({
            "time_s": t + WINDOW / 2,
            "frequency_error": abs(dominant - TARGET_HZ),
            "spectral_entropy": entropy,
            "rhythm_loss": 1 - correlation,
            "off_rhythm_energy": off_rhythm
        })

    return pd.DataFrame(rows)

features = [
    "frequency_error",
    "spectral_entropy",
    "rhythm_loss",
    "off_rhythm_energy"
]

# Build reference distribution
baseline = []

for file in sorted(
    recordings.glob("*_repeatability_trial_*.csv")
):
    baseline.append(
        extract_features(load_recording(file), 8, 24)
    )

baseline = pd.concat(baseline, ignore_index=True)

center = baseline[features].median()

scale = (
    baseline[features] - center
).abs().median() * 1.4826

# Prevent tiny baseline variability from
# producing excessively large anomaly scores
scale = scale.clip(lower=0.05)

def anomaly_score(data):
    z = (data[features] - center) / scale
    return np.sqrt((z**2).mean(axis=1))

threshold = anomaly_score(baseline).quantile(0.99)

# Load fresh test recording
test_file = max(
    recordings.glob("*_irregular_motion_v2.csv"),
    key=lambda p: p.stat().st_mtime
)

test = load_recording(test_file)

result = extract_features(test, 5, 26)

result["anomaly_score"] = anomaly_score(result)
result["flagged"] = result.anomaly_score > threshold

print("=== GaitTrace V2: Rhythm-Based Detection ===")
print(f"Recording: {test_file.name}")
print(f"Reference windows: {len(baseline)}")
print(f"Test windows: {len(result)}")
print(f"Threshold: {threshold:.4f}")
print(f"Flagged windows: {result.flagged.sum()}")
print(f"Flagging rate: {result.flagged.mean()*100:.2f}%")
print(f"Peak score: {result.anomaly_score.max():.4f}")

print("\nFlagged window centers:")
print(result.loc[
    result.flagged,
    ["time_s", "anomaly_score"]
].round(3).to_string(index=False))

fig, axes = plt.subplots(
    3, 1, figsize=(14, 10), sharex=True
)

fig.suptitle(
    "GaitTrace V2 | Rhythm-Based Anomaly Detection",
    fontsize=16,
    fontweight="bold"
)

for axis in ["gx", "gy", "gz"]:
    axes[0].plot(test.time_s, test[axis], label=axis)

axes[0].set_title("Raw Gyroscope Signals")
axes[0].set_ylabel("Rotation (deg/s)")
axes[0].legend()

axes[1].plot(
    result.time_s,
    result.rhythm_loss,
    label="Rhythm loss"
)

axes[1].plot(
    result.time_s,
    result.spectral_entropy,
    label="Spectral entropy"
)

axes[1].set_title("Normalized Rhythm Features")
axes[1].legend()

axes[2].plot(
    result.time_s,
    result.anomaly_score,
    label="V2 anomaly score"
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

axes[2].set_title("Rhythm-Based Anomaly Detection")
axes[2].set_ylabel("Anomaly score")
axes[2].set_xlabel("Elapsed time (seconds)")
axes[2].legend()

for ax in axes:
    ax.grid(alpha=0.2)

plt.tight_layout()

output_dir = recordings.parent / "analysis"
output_dir.mkdir(exist_ok=True)

plt.savefig(
    output_dir / "v2_detection.png",
    dpi=300,
    bbox_inches="tight"
)

result.to_csv(
    output_dir / "v2_detection_scores.csv",
    index=False
)

plt.show()
