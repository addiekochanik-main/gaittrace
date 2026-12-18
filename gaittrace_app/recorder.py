"""Incremental, crash-safe session recording.

Each session is a folder:
    recordings/platform/<participant>/<session_id>/
        samples.csv   one row per received packet (raw values preserved)
        events.csv    recording start/stop, condition changes, disconnects
        session.json  metadata + integrity stats (rewritten atomically)

Rows are flushed to disk at least every 0.5 s, so a crash or BLE
dropout loses at most a fraction of a second. A session whose status is
still "recording" when the server starts is marked "interrupted".
"""

import csv
import json
import os
import time
from datetime import datetime
from pathlib import Path

from .config import (
    APP_VERSION, CALIBRATION_FILE, DEMO_DIR, EVENT_COLUMNS, PLATFORM_DIR,
    SAMPLE_COLUMNS, REPO_ROOT,
)


def write_json_atomic(path: Path, data: dict) -> None:
    tmp = path.with_suffix(".json.tmp")
    with tmp.open("w") as f:
        json.dump(data, f, indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


class SessionRecorder:
    FLUSH_INTERVAL_S = 0.5
    META_INTERVAL_S = 2.0

    def __init__(self, participant_id, session_type, source, notes,
                 initial_condition, protocol_info):
        now = datetime.now()
        root = DEMO_DIR if source == "simulated" else PLATFORM_DIR
        self.session_id = f"{participant_id}_{now:%Y%m%d_%H%M%S}_{session_type}"
        self.dir = root / participant_id / self.session_id
        self.dir.mkdir(parents=True, exist_ok=False)

        self.start_unix = time.time()
        self.condition = initial_condition
        self.timeline = [{"t": 0.0, "condition": initial_condition}]

        self.samples_f = (self.dir / "samples.csv").open("w", newline="")
        self.samples_w = csv.writer(self.samples_f)
        self.samples_w.writerow(SAMPLE_COLUMNS)

        self.events_f = (self.dir / "events.csv").open("w", newline="")
        self.events_w = csv.writer(self.events_f)
        self.events_w.writerow(EVENT_COLUMNS)

        # integrity tracking
        self.n = 0
        self.n_events = 0
        self.last_seq = None
        self.last_ts = None
        self.first_ts = None
        self.last_host = None
        self.missing = 0
        self.gap_events = 0
        self.duplicates = 0
        self.out_of_order = 0
        self.seq_resets = 0
        self.disconnects = 0
        self.condition_counts = {}
        self._last_flush = time.monotonic()
        self._last_meta = 0.0
        self._expect_reset = False

        self.meta = {
            "session_id": self.session_id,
            "participant_id": participant_id,
            "session_type": session_type,
            "source": source,  # "wearable" or "simulated"
            "status": "recording",
            "notes": notes,
            "exclude_from_analysis": source == "simulated",
            "started_at": now.isoformat(timespec="seconds"),
            "started_unix": self.start_unix,
            "ended_at": None,
            "app_version": APP_VERSION,
            "protocol": protocol_info,
            "calibration_reference": (
                str(CALIBRATION_FILE.relative_to(REPO_ROOT))
                if CALIBRATION_FILE.exists() else None
            ),
            "calibration_applied_to_saved_data": False,
            "stats": {},
        }
        self._write_meta()
        self.log_event("recording_started", note=f"type={session_type}")

    # ------------------------------------------------------------------
    def expect_sequence_reset(self):
        """Called after a BLE reconnect: firmware sequence restarts at 0."""
        self._expect_reset = True

    def add_sample(self, seq, ts_ms, ax, ay, az, gx, gy, gz, host_unix):
        gap = 0
        status = "ok"
        if self.last_seq is not None:
            if self._expect_reset and seq <= self.last_seq:
                status = "reset"
                self.seq_resets += 1
            elif seq == self.last_seq:
                status = "duplicate"
                self.duplicates += 1
            elif seq < self.last_seq:
                status = "out_of_order"
                self.out_of_order += 1
            elif seq > self.last_seq + 1:
                gap = seq - self.last_seq - 1
                status = "gap"
                self.missing += gap
                self.gap_events += 1
        self._expect_reset = False

        if status not in ("duplicate", "out_of_order"):
            self.last_seq = seq
        if self.first_ts is None:
            self.first_ts = ts_ms
        self.last_ts = ts_ms
        self.last_host = host_unix

        self.samples_w.writerow([
            ts_ms, f"{ax:.3f}", f"{ay:.3f}", f"{az:.3f}",
            f"{gx:.1f}", f"{gy:.1f}", f"{gz:.1f}",
            f"{host_unix - self.start_unix:.6f}", self.n, seq,
            f"{host_unix:.6f}", self.condition, gap, status,
        ])
        self.n += 1
        self.condition_counts[self.condition] = self.condition_counts.get(self.condition, 0) + 1

        now = time.monotonic()
        if now - self._last_flush >= self.FLUSH_INTERVAL_S:
            self.flush()
        if now - self._last_meta >= self.META_INTERVAL_S:
            self._write_meta()
        return gap, status

    def set_condition(self, condition, host_unix):
        self.condition = condition
        self.timeline.append({"t": round(host_unix - self.start_unix, 3), "condition": condition})
        self.log_event("condition_change", condition=condition, host_unix=host_unix)

    def log_event(self, event, condition=None, note="", host_unix=None):
        host_unix = host_unix or time.time()
        self.events_w.writerow([
            self.n_events, f"{host_unix:.6f}",
            f"{host_unix - self.start_unix:.6f}", event,
            condition or self.condition,
            "" if self.last_seq is None else self.last_seq,
            "" if self.last_ts is None else self.last_ts,
            self.n, note,
        ])
        self.n_events += 1
        if event == "ble_disconnected":
            self.disconnects += 1
        self.events_f.flush()

    def flush(self):
        self.samples_f.flush()
        self.events_f.flush()
        self._last_flush = time.monotonic()

    def stats(self):
        dur_dev = ((self.last_ts - self.first_ts) / 1000.0) if self.n > 1 else 0.0
        dur_host = (time.time() - self.start_unix)
        rate = (self.n - 1) / dur_dev if dur_dev > 0 else 0.0
        expected = self.n + self.missing
        return {
            "samples": self.n,
            "duration_device_s": round(dur_dev, 3),
            "duration_host_s": round(dur_host, 3),
            "rate_hz": round(rate, 3),
            "missing_sequences": self.missing,
            "gap_events": self.gap_events,
            "duplicates": self.duplicates,
            "out_of_order": self.out_of_order,
            "sequence_resets": self.seq_resets,
            "disconnects": self.disconnects,
            "loss_percent": round(100 * self.missing / expected, 3) if expected else 0.0,
            "condition_samples": dict(self.condition_counts),
            "first_timestamp_ms": self.first_ts,
            "last_timestamp_ms": self.last_ts,
        }

    def _write_meta(self):
        self.meta["stats"] = self.stats()
        write_json_atomic(self.dir / "session.json", self.meta)
        self._last_meta = time.monotonic()

    def stop(self, reason="user_stop"):
        self.log_event("recording_stopped", note=reason)
        self.flush()
        os.fsync(self.samples_f.fileno())
        os.fsync(self.events_f.fileno())
        self.samples_f.close()
        self.events_f.close()
        if reason == "user_stop":
            self.meta["status"] = (
                "complete_with_interruptions" if self.disconnects else "complete"
            )
        else:
            self.meta["status"] = "interrupted"
            self.meta["interruption_reason"] = reason
        self.meta["ended_at"] = datetime.now().isoformat(timespec="seconds")
        self._write_meta()
        return self.meta


def mark_stale_sessions_interrupted():
    """Sessions left in 'recording' state (e.g. after a crash)."""
    fixed = []
    for root in (PLATFORM_DIR, DEMO_DIR):
        for meta_path in root.glob("*/*/session.json"):
            try:
                meta = json.loads(meta_path.read_text())
            except Exception:
                continue
            if meta.get("status") == "recording":
                meta["status"] = "interrupted"
                meta["interruption_reason"] = "server stopped while recording"
                write_json_atomic(meta_path, meta)
                fixed.append(meta.get("session_id"))
    return fixed
