"""Import an authenticated GaitTrace cloud download into the local dashboard.

Run: python -m gaittrace_app.import_cloud ~/Downloads/P01_..._baseline.json
No existing file is overwritten; raw sensor values are preserved.
"""
import argparse
import csv
import json
import math
import re
import shutil
import tempfile
from pathlib import Path

from .config import SAMPLE_COLUMNS, EVENT_COLUMNS, PLATFORM_DIR, CONDITION_IDS, SESSION_TYPES


def import_session(path, root=PLATFORM_DIR):
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if payload.get("format") != "gaittrace-cloud-v1":
        raise ValueError("Not a GaitTrace cloud export")
    meta = dict(payload["meta"])
    sid, pid, stype = (meta[k] for k in ("session_id", "participant_id", "session_type"))
    if pid not in ("P01", "P02") or stype not in SESSION_TYPES:
        raise ValueError("Invalid participant or session type")
    if not isinstance(sid, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", sid) or not sid.startswith(pid + "_"):
        raise ValueError("Invalid session ID")
    if meta.get("source") != "wearable":
        raise ValueError("Only actual wearable sessions are supported")
    rows, events = payload["samples"], payload["events"]
    if not isinstance(rows, list) or not rows or not isinstance(events, list):
        raise ValueError("Recording has no samples or invalid events")
    for i, r in enumerate(rows):
        if set(r) != set(SAMPLE_COLUMNS):
            raise ValueError(f"Invalid sample fields at {i}")
        for k in SAMPLE_COLUMNS:
            if k not in ("condition", "seq_status"):
                if isinstance(r[k], bool) or not isinstance(r[k], (int,float)) or not math.isfinite(r[k]):
                    raise ValueError(f"Invalid numeric sample value at {i}: {k}")
        if r["sample_index"] != i:
            raise ValueError(f"Missing/duplicate sample index at {i}; cannot safely import")
        if r["condition"] not in CONDITION_IDS or r["seq_status"] not in ("ok","gap","duplicate","out_of_order","reset"):
            raise ValueError("Invalid condition or sequence status")
    for i, e in enumerate(events):
        if set(e) != set(EVENT_COLUMNS) or e["event_index"] != i:
            raise ValueError(f"Invalid event at {i}")
    if len(rows) != meta.get("stats", {}).get("samples"):
        raise ValueError("Incomplete export (sample count differs from metadata); retry cloud upload/export or select local backup")
    if meta.get("status") not in ("complete", "complete_with_interruptions"):
        meta["status"] = "interrupted"
        meta["exclude_from_analysis"] = True
    if stype == "test":
        meta["exclude_from_analysis"] = True
    meta["origin"] = "cloud_phone"
    meta["calibration_applied_to_saved_data"] = False
    folder = root / pid
    folder.mkdir(parents=True, exist_ok=True)
    dest = folder / sid
    if dest.exists():
        raise FileExistsError(f"Already imported: {dest}")
    work = Path(tempfile.mkdtemp(prefix=".cloud-import-", dir=folder))
    try:
        for name, fields, data in (("samples.csv", SAMPLE_COLUMNS, rows), ("events.csv", EVENT_COLUMNS, events)):
            with (work/name).open("w", newline="", encoding="utf-8") as f:
                csv_writer = csv.DictWriter(f, fieldnames=fields)
                csv_writer.writeheader()
                csv_writer.writerows(data)
        (work/"session.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
        if dest.exists():
            raise FileExistsError(f"Already imported: {dest}")
        work.rename(dest)
    finally:
        if work.exists():
            shutil.rmtree(work)
    return dest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("download", type=Path, nargs="+")
    args = parser.parse_args()
    for p in args.download:
        print("Imported:", import_session(p))
