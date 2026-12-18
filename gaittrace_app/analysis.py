"""Personalized anomaly analysis for wearable recordings.

Method (adapted from src/auroc_study.py, which was validated only on the
UCI HAR dataset with simulated perturbations):

  1. Gyroscope bias from hardware/analysis/v2/calibration/gyro_calibration.json
     is subtracted from an in-memory copy. Saved data is never changed.
  2. Recordings are cut into 4 s windows (1 s step) on the device clock and
     resampled to 64 points, so the 24 features of src/features.py
     (mean, std, RMS, range for six axes) can be computed.
  3. A per-participant StandardScaler + IsolationForest is fit ONLY on
     windows manually labelled "normal" from that participant's sessions
     marked "baseline" (transition windows and simulated data excluded).
  4. Anomaly score = -score_samples (higher = more unusual). Threshold =
     95th percentile of baseline training scores.
  5. If a scored session is itself a baseline session, it is scored by a
     model trained WITHOUT it (no leakage). With >=2 baseline sessions a
     leave-one-session-out false-alarm rate is reported.

This has not been validated on human walking data from the wearable.
Manually labelled conditions are inputs for comparison, never predictions.
"""

import json
import sys

import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

from .config import CALIBRATION_FILE, SRC_DIR
from .sessions import list_sessions, load_samples, public, time_axis

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))
from features import extract_features  # noqa: E402  (existing pipeline)

WINDOW_S = 4.0
STEP_S = 1.0
RESAMPLE_N = 64
MIN_FILL = 0.8          # fraction of expected samples required in a window
MAX_INNER_GAP_S = 0.5   # reject windows spanning a data gap
MIN_TRAIN_WINDOWS = 20
THRESHOLD_Q = 0.95
AXES = ["ax", "ay", "az", "gx", "gy", "gz"]

_model_cache = {}


def gyro_bias():
    try:
        b = json.loads(CALIBRATION_FILE.read_text())["gyroscope_bias"]
        return np.array([b["gx"], b["gy"], b["gz"]]), True
    except Exception:
        return np.zeros(3), False


def windows_for(meta):
    """Return (signals[n,6,64], centers[n], labels[n], purity[n], readable features)."""
    df = load_samples(meta)
    df = df[~df["seq_status"].isin(["duplicate", "out_of_order"])]
    t, basis = time_axis(df)
    if basis != "device" or len(df) < 10:
        return None
    vals = df[AXES].to_numpy(dtype=float)
    bias, _ = gyro_bias()
    vals[:, 3:] -= bias
    cond = df["condition"].astype(str).to_numpy()

    fs = (len(t) - 1) / (t[-1] - t[0]) if t[-1] > t[0] else 0
    expected = fs * WINDOW_S
    sigs, centers, labels, purity, readable = [], [], [], [], []
    for start in np.arange(t[0], t[-1] - WINDOW_S + 1e-9, STEP_S):
        m = (t >= start) & (t < start + WINDOW_S)
        idx = np.flatnonzero(m)
        if len(idx) < max(8, MIN_FILL * expected):
            continue
        tw = t[idx]
        if np.max(np.diff(tw)) > MAX_INNER_GAP_S:
            continue
        grid = np.linspace(tw[0], tw[-1], RESAMPLE_N)
        w = np.stack([np.interp(grid, tw, vals[idx, k]) for k in range(6)])
        sigs.append(w)
        centers.append(start + WINDOW_S / 2)
        c, counts = np.unique(cond[idx], return_counts=True)
        labels.append(c[np.argmax(counts)])
        purity.append(counts.max() / counts.sum())

        amag = np.linalg.norm(w[:3], axis=0)
        gmag = np.linalg.norm(w[3:], axis=0)
        g = gmag - gmag.mean()
        spec = np.abs(np.fft.rfft(g * np.hanning(len(g)))) ** 2
        freqs = np.fft.rfftfreq(len(g), d=(grid[1] - grid[0]))
        band = (freqs >= 0.3) & (freqs <= 3.0)
        dom = float(freqs[band][np.argmax(spec[band])]) if band.any() and spec[band].sum() > 0 else None
        readable.append({
            "acc_mag_std": float(amag.std()),
            "gyro_mag_rms": float(np.sqrt(np.mean(gmag ** 2))),
            "dominant_motion_freq_hz": dom,
        })
    if not sigs:
        return None
    return (np.array(sigs), np.array(centers), np.array(labels),
            np.array(purity), readable)


def _baseline_sessions(pid):
    return [s for s in list_sessions(participant=pid, include_legacy=False)
            if s.get("session_type") == "baseline" and not s.get("simulated")
            and not s.get("exclude_from_analysis") and s.get("status") != "recording"]


def _training_windows(sessions):
    X, per_session = [], {}
    for s in sessions:
        w = windows_for(s)
        if w is None:
            continue
        sigs, _, labels, purity, _ = w
        keep = (labels == "normal") & (purity >= 0.999)
        if keep.any():
            per_session[s["session_id"]] = sigs[keep]
            X.append(sigs[keep])
    return per_session


def _fit(sig_list):
    sigs = np.concatenate(sig_list)
    feats = extract_features(sigs)
    scaler = StandardScaler().fit(feats)
    model = IsolationForest(n_estimators=200, random_state=42).fit(scaler.transform(feats))
    train_scores = -model.score_samples(scaler.transform(feats))
    return {"scaler": scaler, "model": model, "n_windows": len(sigs),
            "threshold": float(np.quantile(train_scores, THRESHOLD_Q)),
            "train_scores": train_scores, "feats": feats}


def participant_model(pid, exclude_session=None):
    sessions = [s for s in _baseline_sessions(pid) if s["session_id"] != exclude_session]
    key = (pid, tuple(sorted((s["session_id"], s.get("stats", {}).get("samples")) for s in sessions)))
    if key in _model_cache:
        return _model_cache[key]
    per_session = _training_windows(sessions)
    total = sum(len(v) for v in per_session.values())
    if total < MIN_TRAIN_WINDOWS:
        result = {"ready": False, "n_windows": total, "sessions": list(per_session),
                  "reason": (f"Needs at least {MIN_TRAIN_WINDOWS} baseline windows labelled "
                             f"'Normal walking' (have {total}). Record a baseline session of "
                             "about 1–2 minutes of normal walking.")}
    else:
        result = _fit(list(per_session.values()))
        result.update({"ready": True, "sessions": list(per_session)})
        # Leave-one-session-out false-alarm rate on held-out baseline sessions
        if len(per_session) >= 2:
            flagged = total_held = 0
            for sid, sigs in per_session.items():
                rest = [v for k, v in per_session.items() if k != sid]
                if sum(len(v) for v in rest) < MIN_TRAIN_WINDOWS:
                    continue
                m = _fit(rest)
                sc = -m["model"].score_samples(m["scaler"].transform(extract_features(sigs)))
                flagged += int((sc > m["threshold"]).sum())
                total_held += len(sc)
            result["loso_false_alarm_rate"] = (flagged / total_held) if total_held else None
            result["loso_windows"] = total_held
    _model_cache[key] = result
    return result


def participant_summary(pid):
    m = participant_model(pid)
    out = {
        "participant_id": pid,
        "baseline_sessions": [public(s) for s in _baseline_sessions(pid)],
        "model_ready": m["ready"],
        "training_windows": m["n_windows"],
        "training_sessions": m.get("sessions", []),
        "reason": m.get("reason"),
        "calibration_applied": gyro_bias()[1],
        "method": {"window_s": WINDOW_S, "step_s": STEP_S, "features": 24,
                   "model": "IsolationForest(n_estimators=200, random_state=42)",
                   "threshold": f"{int(THRESHOLD_Q*100)}th percentile of baseline training scores"},
    }
    if m["ready"]:
        out["threshold"] = m["threshold"]
        out["loso_false_alarm_rate"] = m.get("loso_false_alarm_rate")
        out["loso_windows"] = m.get("loso_windows")
        # Baseline profile in readable units from training feature matrix
        f = m["feats"]  # columns: mean(6), std(6), rms(6), range(6)
        names = ["ax", "ay", "az", "gx", "gy", "gz"]
        out["baseline_profile"] = [
            {"axis": n, "mean": float(f[:, i].mean()), "std_mean": float(f[:, 6 + i].mean()),
             "std_sd": float(f[:, 6 + i].std()), "range_mean": float(f[:, 18 + i].mean())}
            for i, n in enumerate(names)
        ]
    return out


def score_session(meta):
    pid = meta.get("participant_id")
    if meta.get("simulated"):
        note = "Simulated session: scored against the participant model for interface testing only."
    else:
        note = None
    in_baseline = meta.get("session_type") == "baseline" and not meta.get("exclude_from_analysis")
    m = participant_model(pid, exclude_session=meta["session_id"] if in_baseline else None)
    if not m["ready"]:
        return {"ready": False, "reason": m["reason"], "session_id": meta["session_id"]}
    w = windows_for(meta)
    if w is None:
        return {"ready": False, "session_id": meta["session_id"],
                "reason": "Not enough continuous data with valid device timestamps to form 4 s windows."}
    sigs, centers, labels, purity, readable = w
    scores = -m["model"].score_samples(m["scaler"].transform(extract_features(sigs)))
    flagged = scores > m["threshold"]

    # Deviation of readable features from baseline (z-scores)
    base = participant_model(pid)  # full baseline for reference stats
    base_read = []
    for s in _baseline_sessions(pid):
        if in_baseline and s["session_id"] == meta["session_id"]:
            continue
        ws = windows_for(s)
        if ws is None:
            continue
        for lab, pur, r in zip(ws[2], ws[3], ws[4]):
            if lab == "normal" and pur >= 0.999:
                base_read.append(r)
    ref = {}
    for k in ("acc_mag_std", "gyro_mag_rms", "dominant_motion_freq_hz"):
        v = np.array([r[k] for r in base_read if r[k] is not None], dtype=float)
        if len(v) >= 5:
            ref[k] = {"mean": float(v.mean()), "std": float(v.std(ddof=1)) or 1e-9}

    per_condition = {}
    for c in np.unique(labels):
        sel = labels == c
        per_condition[str(c)] = {
            "windows": int(sel.sum()),
            "mean_score": float(scores[sel].mean()),
            "flagged_fraction": float(flagged[sel].mean()),
        }

    return {
        "ready": True,
        "session_id": meta["session_id"],
        "note": note,
        "leakage_guard": ("This baseline session was excluded from the model used to score it."
                          if in_baseline else
                          "Session is not part of the baseline training set."),
        "threshold": m["threshold"],
        "training_windows": m["n_windows"],
        "windows": [
            {"t": float(c), "score": float(s), "flagged": bool(f), "label": str(l),
             "label_purity": float(p), **r}
            for c, s, f, l, p, r in zip(centers, scores, flagged, labels, purity, readable)
        ],
        "per_condition": per_condition,
        "baseline_reference": ref,
        "window_s": WINDOW_S,
    }


def existing_ml_results():
    """Summaries of the existing UCI HAR study results (results/*.csv)."""
    import pandas as pd
    from .config import RESULTS_DIR
    out = {"source": "UCI HAR public dataset, 21 participants, simulated acceleration changes"}
    p = RESULTS_DIR / "auroc_results.csv"
    if p.exists():
        df = pd.read_csv(p)
        g = df.groupby(["model", "change"])["auroc"].mean().reset_index()
        out["auroc"] = g.to_dict(orient="records")
    p = RESULTS_DIR / "statistical_summary.csv"
    if p.exists():
        out["statistical_summary"] = pd.read_csv(p).to_dict(orient="records")
    p = RESULTS_DIR / "false_alarm_results.csv"
    if p.exists():
        df = pd.read_csv(p)
        g = df.groupby(["model", "budget"])[["false_alarm_rate", "detection_rate"]].mean().reset_index()
        out["false_alarm"] = g.to_dict(orient="records")
    return out
