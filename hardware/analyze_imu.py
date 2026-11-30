
import numpy as np
import pandas as pd
from pathlib import Path

recordings = Path(__file__).parent / "recordings"

latest = max(
    recordings.glob("*.csv"),
    key=lambda p: p.stat().st_mtime
)

df = pd.read_csv(latest)

df["time_s"] = (
    df["timestamp_ms"] - df["timestamp_ms"].iloc[0]
) / 1000

dt = np.diff(df["time_s"])

if np.any(dt <= 0) or np.max(dt) > 0.1:
    raise ValueError("Unexpected timestamp gaps detected.")

duration = df["time_s"].iloc[-1]
fs = 1 / np.median(dt)

print(f"Recording: {latest.name}")
print(f"Samples: {len(df)}")
print(f"Duration: {duration:.2f} seconds")
print(f"Estimated sampling rate: {fs:.2f} Hz")

def dominant_frequency(start, end):
    segment = df[
        (df["time_s"] >= start) &
        (df["time_s"] < end)
    ]

    # Resample onto evenly spaced timestamps
    t = segment["time_s"].to_numpy()
    uniform_t = np.arange(t[0], t[-1], 1 / fs)

    signal = np.interp(
        uniform_t, t, segment["gz"]
    )

    # Remove constant offset and apply window
    signal = signal - np.mean(signal)
    signal *= np.hanning(len(signal))

    # Fast Fourier Transform
    spectrum = np.abs(np.fft.rfft(signal))
    frequencies = np.fft.rfftfreq(
        len(signal), d=1 / fs
    )

    valid = (frequencies >= 0.2) & (frequencies <= 5)

    return frequencies[valid][
        np.argmax(spectrum[valid])
    ]

slow = dominant_frequency(7, 14)
fast = dominant_frequency(16, 24)

print("\n--- Movement Frequency Analysis ---")
print(f"Slow movement: {slow:.2f} Hz")
print(f"Fast movement: {fast:.2f} Hz")
print(f"Slow cycles/min: {slow * 60:.1f}")
print(f"Fast cycles/min: {fast * 60:.1f}")
print(f"Frequency ratio: {fast / slow:.2f}x")
