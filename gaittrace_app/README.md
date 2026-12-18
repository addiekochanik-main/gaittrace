# GaitTrace Platform

A local web platform for running walking experiments with the GaitTrace-V2 ankle wearable. It covers live monitoring, condition labeling, session history and personalized anomaly analysis. It runs on your MacBook, and your phone can use it over the same Wi-Fi network or your personal hotspot.

```
XIAO nRF52840 ──BLE──▶ MacBook: Python server (Bleak + FastAPI) ──Wi-Fi/hotspot──▶ iPhone / Mac browser
                         │  saves CSVs incrementally to recordings/platform/
```

Only the Mac talks to the wearable, so the phone needs no Bluetooth. Recording happens on the Mac. If the phone locks or closes its browser, the recording keeps going.

## Run it

From the repository root, on the Mac:

```bash
cd ~/path/to/gaittrace
python3 -m venv .venv            # skip if you already use .venv
source .venv/bin/activate
pip install -r requirements.txt -r gaittrace_app/requirements.txt

python -m gaittrace_app.server          # Mac + phone
# python -m gaittrace_app.server --local  # this Mac only
```

Then:

1. Open **http://localhost:8000** on the Mac.
2. On the iPhone, join the same Wi-Fi network as the Mac. You can also turn on Personal Hotspot and join it from the Mac. Scan the QR code on the **Overview** page with the Camera app. The link contains a private access key; without it, other devices get *401 Access key required*.
3. The first time, macOS may ask you to allow **Bluetooth** for Terminal (or VS Code) and to allow incoming connections for Python. Allow both. If you missed the prompt, go to System Settings → Privacy & Security → Bluetooth.

Self-test with synthetic packets (no hardware needed; writes only to a temp folder):

```bash
python -m gaittrace_app.tests.test_platform
```

## Running an experiment

1. Power the wearable and close any other script that is connected to it (only one BLE connection at a time).
2. On the **Record** page, tap **Connect wearable**. Wait for *GaitTrace-V2 streaming* and a rate of about 16.4 Hz.
3. Choose the participant (P01/P02) and the session type:
   * **Baseline:** normal walking only. The personal model trains on these.
   * **Experimental:** intentional gait changes.
   * **Test:** anything else.
4. Tap **Start recording**. Nothing is saved before this.
5. Tap a condition whenever you change how you walk. The Mac timestamps the tap when it arrives, and the label applies to every following sample.
6. Tap **Stop & save** twice. The second tap confirms, which prevents accidental stops.

**Range:** BLE reaches roughly 5–10 m. Keep the Mac close: walk loops near it, or carry it in a backpack. If the link drops, the server reconnects on its own, logs the drop, and keeps the session open.

**Suggested protocol for the analysis:** For each participant, record at least two baseline sessions of 1–2 minutes of normal walking each. Then record experimental sessions that alternate normal / slow / brisk, with *Transition* tapped between conditions.

**Demo mode** streams **simulated** data for rehearsing without the wearable. It is marked on every screen. It is saved to `recordings/platform_demo/` and is always excluded from analysis.

## Saved data

```
recordings/platform/<P01|P02>/<P01_YYYYMMDD_HHMMSS_type>/
  samples.csv    timestamp_ms, ax, ay, az, gx, gy, gz, host_elapsed_s, sample_index, device_sequence,
                 host_unix_s, condition, seq_gap_before, seq_status
  events.csv     recording_started / condition_change / ble_disconnected / ble_reconnected / recording_stopped
  session.json   participant, type, status, integrity stats, protocol, calibration reference
```

* The first 10 columns match `hardware/collect_ble_imu_v2.py`, so existing scripts read these files unchanged. Values are stored exactly as decoded (g, °/s). Calibration is never applied to saved data.
* `seq_status` can be `ok`, `gap`, `duplicate`, `out_of_order` or `reset`. A `reset` means the firmware restarted its sequence numbers after a reconnect. Every packet is kept; flagged packets are skipped only during analysis.
* Rows are flushed to disk every 0.5 s and `session.json` is rewritten atomically every 2 s. If the server stops mid-recording, the data stays on disk and the session is marked **interrupted** at the next launch.
* Existing files in `hardware/recordings/` appear under **Sessions → Hardware validation**. They are read-only and never assigned to P01/P02.
* Pandas: `pd.read_csv(".../samples.csv")`. To exclude transitions: `df[df.condition != "transition"]`.

## Analysis method

The analysis lives in `analysis.py` and reuses `src/features.py`, the same 24 features as the UCI study.

* Recordings are cut into 4 s windows with a 1 s step on the device clock and resampled to 64 points. Gyro bias from `hardware/analysis/v2/calibration/gyro_calibration.json` is subtracted from an in-memory copy.
* A per-participant StandardScaler and IsolationForest(200 trees, `random_state=42`) are trained **only** on windows labeled *Normal walking*, from that participant's **baseline** sessions. The threshold is the 95th percentile of the training scores.
* **No leakage:** a baseline session is always scored by a model trained without it. With two or more baseline sessions, the page reports a leave-one-session-out false-alarm rate.
* The interface keeps manual labels and model flags in separate strips. The "peak frequency" feature is a spectral peak of the gyroscope magnitude. It is **not** a step count or a validated cadence.
* The AUROC chart reads `results/auroc_results.csv`, from the UCI HAR study with simulated perturbations. It is labeled as such and was not measured on the wearable.

## Files

| Path | Purpose |
|---|---|
| `gaittrace_app/server.py` | FastAPI app, REST + WebSocket, access key, launch |
| `gaittrace_app/sensors.py` | Bleak BLE client with auto-reconnect; simulated demo source |
| `gaittrace_app/recorder.py` | Incremental crash-safe CSV/event/metadata writer |
| `gaittrace_app/sessions.py` | Session index, legacy recordings, payloads for graphs |
| `gaittrace_app/analysis.py` | Personalized IsolationForest scoring |
| `gaittrace_app/config.py` | BLE protocol, participants, conditions, paths |
| `gaittrace_app/static/` | Interface (HTML/CSS/JS). uPlot, QR library and DM Sans are bundled, so it works offline on a hotspot |
| `gaittrace_app/tests/test_platform.py` | Synthetic-packet end-to-end checks |

## Direct iPhone ↔ wearable

iOS Safari has no Web Bluetooth. The third-party **Bluefy** browser does implement it, so a page could connect to the Nordic UART service directly. That would move recording, file storage and integrity handling onto the phone browser, though, and none of it has been tested here. A native Swift/CoreBluetooth app is the robust route, but it is a multi-day project. For this deadline the Mac-as-hub design above is the reliable choice.

Research prototype, not a medical device.
