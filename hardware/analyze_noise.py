
import numpy as np
import pandas as pd
from pathlib import Path

recordings = Path(__file__).parent / "recordings"

latest = max(
    recordings.glob("*_stationary_baseline.csv"),
    key=lambda p: p.stat().st_mtime
)

df = pd.read_csv(latest)

dt = np.diff(df["timestamp_ms"]) / 1000

if np.any(dt <= 0) or np.max(dt) > 0.1:
    raise ValueError("Unexpected timestamp gaps detected.")

print("=== GaitTrace Stationary Noise Analysis ===")
print(f"Recording: {latest.name}")
print(f"Samples: {len(df)}")
print(f"Duration: {dt.sum():.2f} seconds")
print(f"Sampling rate: {1 / np.median(dt):.2f} Hz")

axes = ["ax", "ay", "az", "gx", "gy", "gz"]

stats = df[axes].agg(
    ["mean", "std", "min", "max"]
).T

print("\nPer-axis statistics:")
print(stats.round(4))

acc_mag = np.sqrt(
    df["ax"]**2 + df["ay"]**2 + df["az"]**2
)

gyro_mag = np.sqrt(
    df["gx"]**2 + df["gy"]**2 + df["gz"]**2
)

print("\nAcceleration magnitude:")
print(f"Mean: {acc_mag.mean():.4f} g")
print(f"Standard deviation: {acc_mag.std():.4f} g")

print("\nAngular velocity magnitude:")
print(f"Mean: {gyro_mag.mean():.4f} deg/s")
print(f"Standard deviation: {gyro_mag.std():.4f} deg/s")
print(f"95th percentile: {gyro_mag.quantile(0.95):.4f} deg/s")
print(f"99th percentile: {gyro_mag.quantile(0.99):.4f} deg/s")
