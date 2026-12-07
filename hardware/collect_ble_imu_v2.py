import asyncio
import struct
import time
import csv
from datetime import datetime
from pathlib import Path

import numpy as np
from bleak import BleakScanner, BleakClient

DEVICE_NAME = "GaitTrace-V2"
TX_UUID = "6e400003-b5a3-f393-e0a9-e50e24dcca9e"

DURATION = 30

# Two unsigned 32-bit integers
# Six signed 16-bit integers
PACKET_FORMAT = "<II6h"
PACKET_SIZE = struct.calcsize(PACKET_FORMAT)

ROOT = Path(__file__).parent
OUTPUT_DIR = ROOT / "recordings" / "v2"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

rows = []
invalid_packets = 0
start_time = None


def notification_handler(sender, data):
    global invalid_packets, start_time

    received_at = time.monotonic()

    if len(data) != PACKET_SIZE:
        invalid_packets += 1
        return

    if start_time is None:
        start_time = received_at

    seq, timestamp, ax, ay, az, gx, gy, gz = (
        struct.unpack(PACKET_FORMAT, data)
    )

    row = [
        timestamp,
        ax / 1000.0,
        ay / 1000.0,
        az / 1000.0,
        gx / 10.0,
        gy / 10.0,
        gz / 10.0,
        received_at - start_time,
        len(rows),
        seq
    ]

    rows.append(row)

    if len(rows) % 50 == 0:
        print(
            f"Samples: {len(rows):4d} | "
            f"Seq: {seq:4d} | "
            f"Accel: ({row[1]:.3f}, "
            f"{row[2]:.3f}, {row[3]:.3f}) | "
            f"Gyro: ({row[4]:.1f}, "
            f"{row[5]:.1f}, {row[6]:.1f})"
        )


async def main():
    print("=== GaitTrace V2 | Wireless IMU ===")
    print("Searching for GaitTrace V2...")

    device = await BleakScanner.find_device_by_filter(
        lambda d, adv: (
            adv.local_name or d.name
        ) == DEVICE_NAME,
        timeout=15.0
    )

    if device is None:
        print("GaitTrace V2 not found.")
        return

    print("Device found. Connecting...")

    async with BleakClient(device) as client:

        print(f"Connected: {client.is_connected}")
        print(f"Expected packet size: {PACKET_SIZE} bytes")
        print(f"Recording for {DURATION} seconds...\n")

        await client.start_notify(
            TX_UUID, notification_handler
        )

        await asyncio.sleep(DURATION)

        if client.is_connected:
            await client.stop_notify(TX_UUID)
        else:
            print("Warning: Bluetooth disconnected early.")

    print("\nDisconnected.")

    if not rows:
        print("No valid samples received.")
        print(f"Invalid packets: {invalid_packets}")
        return

    # Save raw wireless measurements
    filename = (
        f"imu_v2_{datetime.now():%Y%m%d_%H%M%S}"
        "_ble_stationary_trial_1.csv"
    )

    path = OUTPUT_DIR / filename

    with path.open("w", newline="") as file:
        writer = csv.writer(file)

        writer.writerow([
            "timestamp_ms",
            "ax", "ay", "az",
            "gx", "gy", "gz",
            "host_elapsed_s",
            "sample_index",
            "device_sequence"
        ])

        writer.writerows(rows)

    # Analyze timing and sequence continuity
    sequences = np.array(
        [row[9] for row in rows],
        dtype=np.int64
    )

    timestamps = np.array(
        [row[0] for row in rows],
        dtype=np.int64
    )

    sequence_diffs = np.diff(sequences)
    time_diffs = np.diff(timestamps)

    missing = int(
        np.maximum(sequence_diffs - 1, 0).sum()
    )

    duplicates = int(
        np.sum(sequence_diffs == 0)
    )

    backward = int(
        np.sum(sequence_diffs < 0)
    )

    device_span = (
        timestamps[-1] - timestamps[0]
    ) / 1000.0

    host_span = rows[-1][7]

    rate = (
        (len(rows) - 1) / device_span
        if device_span > 0 else 0
    )

    loss_percent = (
        100 * missing / (len(rows) + missing)
    )

    print("\n=== Wireless Acquisition Results ===")
    print(f"Valid samples: {len(rows)}")
    print(f"Invalid packets: {invalid_packets}")
    print(f"First sequence: {sequences[0]}")
    print(f"Last sequence: {sequences[-1]}")
    print(f"Missing sequence values: {missing}")
    print(f"Duplicate sequences: {duplicates}")
    print(f"Backward sequences: {backward}")
    print(f"Observed sequence loss: {loss_percent:.3f}%")
    print(f"Device duration: {device_span:.3f} s")
    print(f"Host duration: {host_span:.3f} s")
    print(f"Effective received rate: {rate:.2f} Hz")

    if len(time_diffs):
        print(
            f"Median sample interval: "
            f"{np.median(time_diffs):.2f} ms"
        )

        print(
            f"Maximum sample interval: "
            f"{np.max(time_diffs)} ms"
        )

        print(
            f"Non-increasing timestamps: "
            f"{np.sum(time_diffs <= 0)}"
        )

    print(f"\nRecording saved to: {path}")


asyncio.run(main())