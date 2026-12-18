"""Session index: new platform sessions plus existing (legacy) recordings.

Legacy CSVs in hardware/recordings/ are only ever read, never written.
They are grouped under the pseudo-participant "HW" (hardware validation)
so bench tests never mix with participant gait data.
"""

import csv
import json
from pathlib import Path

import numpy as np
import pandas as pd

from .config import DEMO_DIR, LEGACY_DIR, PLATFORM_DIR, REPO_ROOT
from .recorder import write_json_atomic

_legacy_cache = {}


def _platform_sessions():
    out = []
    for root, demo in ((PLATFORM_DIR, False), (DEMO_DIR, True)):
        for meta_path in sorted(root.glob("*/*/session.json")):
            try:
                meta = json.loads(meta_path.read_text())
            except Exception:
                continue
            meta["kind"] = "platform"
            meta["simulated"] = demo or meta.get("source") == "simulated"
            meta["_dir"] = str(meta_path.parent)
            out.append(meta)
    return out


def _is_imu_csv(path: Path):
    if path.name.endswith("_scores.csv") or "calibrated" in path.name:
        return False
    try:
        with path.open() as f:
            header = next(csv.reader(f))
    except Exception:
        return False
    return {"timestamp_ms", "ax", "gx"} <= set(header)


def _legacy_meta(path: Path):
    key = (str(path), path.stat().st_mtime)
    if key in _legacy_cache:
        return _legacy_cache[key]
    df = pd.read_csv(path)
    ts = df["timestamp_ms"].to_numpy(dtype=float)
    n = len(df)
    span = (ts[-1] - ts[0]) / 1000.0 if n > 1 else 0.0
    monotonic = bool(np.all(np.diff(ts) > 0)) if n > 1 else True
    stats = {
        "samples": n,
        "duration_device_s": round(span, 3),
        "rate_hz": round((n - 1) / span, 3) if span > 0 else 0.0,
        "timestamps_monotonic": monotonic,
    }
    if "device_sequence" in df.columns:
        d = np.diff(df["device_sequence"].to_numpy(dtype=np.int64))
        stats.update({
            "missing_sequences": int(np.maximum(d - 1, 0).sum()),
            "duplicates": int((d == 0).sum()),
            "out_of_order": int((d < 0).sum()),
        })
    rel = path.relative_to(REPO_ROOT)
    sid = "legacy__" + "__".join(path.relative_to(LEGACY_DIR).with_suffix("").parts)
    meta = {
        "session_id": sid,
        "participant_id": "HW",
        "session_type": "hardware_validation",
        "source": "legacy",
        "hardware": ("V2" if rel.parts[2] in ("v2", "preliminary_v2") else "V1"),
        "link": "BLE" if "device_sequence" in df.columns else "USB serial",
        "status": "legacy",
        "kind": "legacy",
        "simulated": False,
        "notes": "Existing recording (read-only). No walking-condition labels.",
        "started_at": _date_from_name(path.name),
        "path": str(rel),
        "stats": stats,
        "exclude_from_analysis": True,
        "_file": str(path),
    }
    _legacy_cache[key] = meta
    return meta


def _date_from_name(name):
    import re
    m = re.search(r"(\d{8})_(\d{6})", name)
    if not m:
        return None
    d, t = m.groups()
    return f"{d[:4]}-{d[4:6]}-{d[6:]}T{t[:2]}:{t[2:4]}:{t[4:]}"


def _legacy_sessions():
    out = []
    if LEGACY_DIR.exists():
        for p in sorted(LEGACY_DIR.rglob("*.csv")):
            if _is_imu_csv(p):
                try:
                    out.append(_legacy_meta(p))
                except Exception:
                    continue
    return out


def list_sessions(participant=None, include_legacy=True, include_demo=True):
    items = _platform_sessions()
    if include_legacy:
        items += _legacy_sessions()
    if not include_demo:
        items = [s for s in items if not s.get("simulated")]
    if participant:
        items = [s for s in items if s.get("participant_id") == participant]
    items.sort(key=lambda s: s.get("started_at") or "", reverse=True)
    return items


def get_session(session_id):
    for s in list_sessions():
        if s["session_id"] == session_id:
            return s
    return None


def public(meta):
    return {k: v for k, v in meta.items() if not k.startswith("_")}


def session_files(meta):
    if meta["kind"] == "legacy":
        return {"samples": Path(meta["_file"])}
    d = Path(meta["_dir"])
    return {"samples": d / "samples.csv", "events": d / "events.csv",
            "meta": d / "session.json"}


def load_samples(meta) -> pd.DataFrame:
    df = pd.read_csv(session_files(meta)["samples"])
    if "condition" not in df.columns:
        df["condition"] = "unlabeled"
    if "seq_status" not in df.columns:
        df["seq_status"] = "ok"
    return df


def load_events(meta):
    if meta["kind"] == "legacy":
        return []
    p = session_files(meta)["events"]
    if not p.exists():
        return []
    return pd.read_csv(p).fillna("").to_dict(orient="records")


def time_axis(df: pd.DataFrame):
    """Elapsed seconds from device timestamps; falls back to host time
    when device timestamps are not strictly increasing (e.g. after a
    firmware reset or the known V1 timestamp bug)."""
    ts = df["timestamp_ms"].to_numpy(dtype=float)
    if len(ts) > 1 and np.all(np.diff(ts) > 0):
        return (ts - ts[0]) / 1000.0, "device"
    if "host_elapsed_s" in df.columns:
        h = df["host_elapsed_s"].to_numpy(dtype=float)
        return h - h[0], "host"
    return np.arange(len(df)) * 0.06, "index"


def condition_segments(t, conditions):
    segs = []
    if len(t) == 0:
        return segs
    start = 0
    for i in range(1, len(conditions) + 1):
        if i == len(conditions) or conditions[i] != conditions[start]:
            end_t = t[i] if i < len(t) else t[-1]
            segs.append({"condition": conditions[start],
                         "start": float(t[start]), "end": float(end_t)})
            start = i
    return segs


def session_payload(meta, max_points=30000):
    df = load_samples(meta)
    t, basis = time_axis(df)
    stride = max(1, int(np.ceil(len(df) / max_points)))
    sel = slice(None, None, stride)

    acc = df[["ax", "ay", "az"]].to_numpy(dtype=float)
    gyr = df[["gx", "gy", "gz"]].to_numpy(dtype=float)
    cond = df["condition"].astype(str).tolist()

    def col(a):
        return [None if not np.isfinite(v) else round(float(v), 4) for v in a[sel]]

    return {
        "meta": public(meta),
        "events": load_events(meta),
        "time_basis": basis,
        "stride": stride,
        "t": col(t),
        "ax": col(acc[:, 0]), "ay": col(acc[:, 1]), "az": col(acc[:, 2]),
        "gx": col(gyr[:, 0]), "gy": col(gyr[:, 1]), "gz": col(gyr[:, 2]),
        "amag": col(np.linalg.norm(acc, axis=1)),
        "gmag": col(np.linalg.norm(gyr, axis=1)),
        "segments": condition_segments(t, cond),
        "seq_issues": [
            {"t": float(t[i]), "status": s}
            for i, s in enumerate(df["seq_status"].astype(str))
            if s not in ("ok", "nan")
        ][:500],
    }


def update_metadata(session_id, changes):
    meta = get_session(session_id)
    if meta is None or meta["kind"] != "platform":
        raise ValueError("Only platform sessions can be edited (legacy recordings are read-only).")
    path = Path(meta["_dir"]) / "session.json"
    data = json.loads(path.read_text())
    allowed = {"session_type", "notes", "exclude_from_analysis"}
    for k, v in changes.items():
        if k in allowed:
            data[k] = v
    if data.get("source") == "simulated":
        data["exclude_from_analysis"] = True
    from datetime import datetime
    data.setdefault("edit_log", []).append({"at": datetime.now().isoformat(timespec="seconds"), "changes": {k: changes[k] for k in changes if k in allowed}})
    write_json_atomic(path, data)
    return data
