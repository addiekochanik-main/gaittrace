"""End-to-end checks with synthetic BLE packets (no hardware needed).

    python -m gaittrace_app.tests.test_platform

Everything is written to a temporary folder; real recordings are untouched.
"""

import math
import random
import struct
import tempfile
import time
from pathlib import Path

import pandas as pd

from gaittrace_app import analysis, config, recorder, sessions
from gaittrace_app.sensors import SensorHub


def packet(seq, ts, ax, ay, az, gx, gy, gz):
    return struct.pack(config.PACKET_FORMAT, seq, ts,
                       int(round(ax * 1000)), int(round(ay * 1000)), int(round(az * 1000)),
                       int(round(gx * 10)), int(round(gy * 10)), int(round(gz * 10)))


def walk(seq, ts, cond, rng):
    f = {"normal": 0.9, "brisk": 1.2, "slow": 0.6, "transition": 0.3, "standing": 0}[cond]
    a = {"normal": 1.0, "brisk": 1.6, "slow": 0.55, "transition": 0.3, "standing": 0}[cond]
    ph = 2 * math.pi * f * ts / 1000
    return packet(seq, ts, a * 0.3 * math.sin(2 * ph) + rng.gauss(0, .01), a * .2 * math.sin(ph),
                  1 + a * .4 * max(0, math.sin(2 * ph)), 1.2 + a * 170 * math.sin(ph) + rng.gauss(0, 1),
                  -3.5 + a * 40 * math.sin(2 * ph), 1.7 + a * 20 * math.sin(ph + .4))


def main():
    tmp = Path(tempfile.mkdtemp(prefix="gaittrace_test_"))
    for mod in (recorder, sessions):
        mod.PLATFORM_DIR = tmp / "platform"
        mod.DEMO_DIR = tmp / "platform_demo"
    rng = random.Random(1)

    # 1. Packet decoding matches collect_ble_imu_v2.py scaling
    hub = SensorHub()
    hub.ingest_packet(packet(5, 1234, 0.012, -0.5, 1.03, 1.2, -3.5, 250.0), time.time())
    row = hub.live[-1]
    assert row[:8] == [5, 1234, 0.012, -0.5, 1.03, 1.2, -3.5, 250.0], row
    hub.ingest_packet(b"\x00" * 19, time.time())
    assert hub.invalid == 1
    print("✓ packet decoding (<II6h, /1000 g, /10 deg/s) and invalid-length rejection")

    # 2. Nothing is saved before recording starts
    assert not (tmp / "platform").exists()
    print("✓ no samples saved before Start")

    def record(pid, stype, plan, faults=False):
        hub = SensorHub()
        hub.recorder = recorder.SessionRecorder(pid, stype, "wearable", "test", plan[0][0], {})
        seq, ts = 0, 50_000
        done = set()

        def once(name, cond):
            if faults and cond and name not in done:
                done.add(name)
                return True
            return False

        for cond, secs in plan:
            hub.condition = cond
            hub.recorder.set_condition(cond, time.time())
            for _ in range(int(secs * 1000 / 60)):
                if once('gap', seq == 40):
                    seq += 2                                   # 2 lost packets
                hub.ingest_packet(walk(seq, ts, cond, rng), time.time())
                if once('dup', seq == 80):
                    hub.ingest_packet(walk(seq, ts, cond, rng), time.time())  # duplicate
                if once('reset', seq == 120):
                    hub.on_disconnected(); hub.on_reconnected(); seq = -1    # firmware restarts at 0
                seq += 1
                ts += 60
        rec = hub.recorder
        hub.recorder = None
        return rec.stop()

    m = record("P01", "experimental", [("normal", 20), ("brisk", 15), ("transition", 5)], faults=True)
    st = m["stats"]
    assert st["missing_sequences"] == 2 and st["duplicates"] == 1, st
    assert st["sequence_resets"] == 1 and st["disconnects"] == 1, st
    assert m["status"] == "complete_with_interruptions"
    d = Path(sessions.get_session(m["session_id"])["_dir"])
    df = pd.read_csv(d / "samples.csv")
    ev = pd.read_csv(d / "events.csv")
    assert list(df.columns[:10]) == ["timestamp_ms", "ax", "ay", "az", "gx", "gy", "gz",
                                    "host_elapsed_s", "sample_index", "device_sequence"]
    assert set(df.condition) == {"normal", "brisk", "transition"}
    assert {"condition_change", "ble_disconnected", "ble_reconnected"} <= set(ev.event)
    print(f"✓ integrity: {st['samples']} samples, gaps/duplicates/resets/disconnects detected; "
          "labels + event log saved")

    # 3. Crash safety
    hub = SensorHub()
    hub.recorder = recorder.SessionRecorder("P02", "test", "wearable", "", "normal", {})
    for i in range(30):
        hub.ingest_packet(walk(i, 1000 + 60 * i, "normal", rng), time.time())
    hub.recorder.flush()
    hub.recorder._write_meta()
    fixed = recorder.mark_stale_sessions_interrupted()
    assert hub.recorder.session_id in fixed
    assert len(pd.read_csv(hub.recorder.dir / "samples.csv")) == 30
    print("✓ crash safety: partial data kept, session marked interrupted")

    # 4. Participant separation + analysis without leakage
    time.sleep(1.1)
    record("P01", "baseline", [("normal", 60)])
    time.sleep(1.1)
    record("P01", "baseline", [("normal", 45), ("transition", 5)])
    assert all(s["participant_id"] == "P02" for s in sessions.list_sessions("P02", False))
    summ = analysis.participant_summary("P01")
    assert summ["model_ready"], summ
    assert analysis.participant_summary("P02")["model_ready"] is False
    res = analysis.score_session(sessions.get_session(m["session_id"]))
    pc = res["per_condition"]
    print(f"✓ P01 model: {summ['training_windows']} baseline windows, threshold "
          f"{summ['threshold']:.3f}, LOSO false-alarm "
          f"{summ['loso_false_alarm_rate']:.2%}")
    print("  synthetic per-condition mean score:",
          {k: round(v['mean_score'], 3) for k, v in pc.items()})
    assert pc["brisk"]["mean_score"] > pc["normal"]["mean_score"]
    print("✓ P02 has no model (no baseline) — participants are not mixed")
    print(f"\nAll checks passed. Temporary files: {tmp}")


if __name__ == "__main__":
    main()
