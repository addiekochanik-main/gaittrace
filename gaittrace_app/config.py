"""Shared constants for the GaitTrace platform.

The BLE protocol values below were verified against
hardware/collect_ble_imu_v2.py and the BLE recordings in
hardware/recordings/v2/ (60 ms device interval, contiguous device_sequence).
"""

from pathlib import Path

APP_VERSION = "1.0.0"

APP_DIR = Path(__file__).resolve().parent
REPO_ROOT = APP_DIR.parent

# New platform recordings. Simulated (demo) recordings are kept in a
# separate folder so they can never mix with real participant data.
PLATFORM_DIR = REPO_ROOT / "recordings" / "platform"
DEMO_DIR = REPO_ROOT / "recordings" / "platform_demo"

# Existing experimental recordings: read-only, never modified.
LEGACY_DIR = REPO_ROOT / "hardware" / "recordings"

CALIBRATION_FILE = (
    REPO_ROOT / "hardware" / "analysis" / "v2" / "calibration" / "gyro_calibration.json"
)
RESULTS_DIR = REPO_ROOT / "results"
SRC_DIR = REPO_ROOT / "src"

# ---- BLE protocol (GaitTrace-V2 firmware) ----
DEVICE_NAME = "GaitTrace-V2"
TX_UUID = "6e400003-b5a3-f393-e0a9-e50e24dcca9e"
PACKET_FORMAT = "<II6h"  # seq, timestamp_ms, ax, ay, az, gx, gy, gz
PACKET_SIZE = 20
ACCEL_SCALE = 1000.0  # raw / 1000 -> g
GYRO_SCALE = 10.0     # raw / 10   -> deg/s
NOMINAL_INTERVAL_MS = 60

# ---- Participants (identifiers only, no personal information) ----
PARTICIPANTS = [
    {"id": "P01", "label": "Addie", "note": "Primary participant"},
    {"id": "P02", "label": "Participant 2", "note": ""},
]

# ---- Walking conditions (manual labels) ----
CONDITIONS = [
    {"id": "normal", "label": "Normal walking", "short": "Normal"},
    {"id": "slow", "label": "Slow walking", "short": "Slow"},
    {"id": "brisk", "label": "Brisk walking", "short": "Brisk"},
    {"id": "standing", "label": "Standing still", "short": "Standing"},
    {"id": "transition", "label": "Transition / pause", "short": "Transition"},
    {"id": "unlabeled", "label": "Unlabeled movement", "short": "Unlabeled"},
]
CONDITION_IDS = {c["id"] for c in CONDITIONS}

SESSION_TYPES = ["baseline", "experimental", "test"]

SAMPLE_COLUMNS = [
    # Same first 10 columns as hardware/collect_ble_imu_v2.py output
    "timestamp_ms", "ax", "ay", "az", "gx", "gy", "gz",
    "host_elapsed_s", "sample_index", "device_sequence",
    # Platform additions
    "host_unix_s", "condition", "seq_gap_before", "seq_status",
]

EVENT_COLUMNS = [
    "event_index", "host_unix_s", "host_elapsed_s", "event",
    "condition", "last_device_sequence", "last_timestamp_ms",
    "samples_so_far", "note",
]
