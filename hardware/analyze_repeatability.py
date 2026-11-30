
import numpy as np
import pandas as pd
from pathlib import Path

recordings = Path(__file__).parent / "recordings"

TARGET_HZ = 0.5
START = 8
END = 24

files = sorted(
    recordings.glob("*_repeatability_trial_*.csv")
)

if len(files) != 3:
    raise ValueError("Expected exactly three trials.")

results = []

for file in files:
    df = pd.read_csv(file)

    df["time_s"] = (
        df["timestamp_ms"] - df["timestamp_ms"].iloc[0]
    ) / 1000

    dt = np.diff(df["time_s"])

    if np.any(dt <= 0) or np.max(dt) > 0.1:
        raise ValueError(f"Timestamp issue: {file.name}")

    fs = 1 / np.median(dt)

    segment = df[
        (df["time_s"] >= START) &
        (df["time_s"] < END)
    ]

    t = segment["time_s"].to_numpy()
    uniform_t = np.arange(t[0], t[-1], 1 / fs)

    signal = np.interp(
        uniform_t, t, segment["gz"]
    )

    signal -= np.mean(signal)
    signal *= np.hanning(len(signal))

    spectrum = np.abs(np.fft.rfft(signal))
    frequencies = np.fft.rfftfreq(
        len(signal), d=1 / fs
    )

    valid = (frequencies >= 0.2) & (frequencies <= 5)

    dominant = frequencies[valid][
        np.argmax(spectrum[valid])
    ]

    error = abs(dominant - TARGET_HZ)

    results.append({
        "trial": file.stem.split("_")[-1],
        "samples": len(df),
        "sampling_hz": fs,
        "frequency_hz": dominant,
        "error_hz": error,
        "error_pct": error / TARGET_HZ * 100
    })

results = pd.DataFrame(results)

print("=== GaitTrace Repeatability Analysis ===")
print(f"Target frequency: {TARGET_HZ} Hz")
print(f"Analysis window: {START}-{END} seconds")

print("\nIndividual trial results:")
print(results.round(4).to_string(index=False))

print("\n--- Overall Results ---")
print(f"Mean frequency: {results.frequency_hz.mean():.4f} Hz")
print(f"Standard deviation: {results.frequency_hz.std():.4f} Hz")
print(f"Mean absolute error: {results.error_hz.mean():.4f} Hz")
print(f"Mean percentage error: {results.error_pct.mean():.2f}%")

output = recordings.parent / "repeatability_results.csv"
results.to_csv(output, index=False)

print(f"\nResults saved to: {output}")
