# GaitTrace | Hardware Experimental Log

**Development period:** November 29 – December 6, 2026  
**Project:** Horowitz Andreessen Academy SideQuest Sundays  
**Status:** Exploratory embedded systems and motion-sensing research; not clinical or human gait validation.

## 1. Objective

Extend GaitTrace beyond public-dataset-based machine learning research by developing a physical motion-sensing prototype, collecting independent IMU measurements, and evaluating signal-processing and anomaly-detection methods.

The hardware development investigates sensor reliability, motion characterization, calibration, acquisition timing, wireless communication, and the transition toward a compact ankle-mounted wearable.

## 2. Hardware Generations

| Component | Hardware V1 | Hardware V2 |
|---|---|---|
| Microcontroller | Arduino Nano ESP32 | Seeed XIAO nRF52840 Sense |
| IMU | External Modulino Movement | Onboard LSM6DS3 |
| Architecture | Solderless breadboard | Compact integrated board |
| Communication | USB serial | USB serial and BLE |
| Power during testing | USB | USB |
| Observed acquisition rate | ~41.67 Hz | 16.34–16.38 Hz over BLE |
| Device sequence tracking | No | Yes, wireless firmware |
| Gyroscope bias correction | Not implemented | Implemented offline |

Hardware generation numbers are separate from the version numbers of the statistical anomaly detection algorithms.

---

# Session 1 — Initial Physical Hardware Development

**November 29–30, 2026**

## Hardware and Acquisition Pipeline

- Arduino Nano ESP32 and Arduino Modulino Movement six-axis IMU.
- Solderless breadboard and Qwiic breakout cable; 3.3 V, GND, SDA (A4), SCL (A5).
- Arduino C++ firmware using the Arduino_Modulino library and GPIO pin numbering.
- USB serial acquisition using Python and PySerial at 115200 baud.
- Timestamped CSV storage, NumPy/Pandas analysis, and Matplotlib visualization.
- Firmware loop delay of 20 ms; observed median-interval sampling estimate of approximately 41.67 Hz rather than the nominal 50 Hz target.

Each raw sample contains:

```text
timestamp_ms, ax, ay, az, gx, gy, gz
```

Acceleration is expressed in g and angular velocity in degrees per second.

**Pipeline:** Physical motion → IMU → ESP32 firmware → USB → Python acquisition → CSV → visualization and statistical analysis.

![V1 assembled prototype](media/v1/05_assembled_prototype.png)

## Experiment 001 — Initial Acquisition Test

**Objective:** Verify end-to-end communication and persistent recording.

**Method:** Record approximately 30 seconds of bench-top sensor data, including incidental movement, and visualize all six channels.

**Results:** 1,319 samples saved. Stationary acceleration was approximately 1 g along the Z-axis, with visible responses to movement. The plotted device-time span was approximately 31.5 seconds.

**Conclusion:** The hardware-to-Python acquisition pipeline produced usable initial recordings. This was an informal test, not a controlled stationary baseline.

[Raw data](recordings/v1/imu_20261129_230803_initial_test.csv) · [Visualization](recordings/v1/imu_20261129_230803_initial_test.png)

## Experiment 002 — Controlled Motion Response

**Objective:** Assess response to stationary conditions, orientation changes, and repetitive translation.

**Method:** Alternate between resting flat, lifting and tilting, resting again, sliding back and forth on the table, and returning to rest.

**Results:**

| Approximate interval | Motion |
|---|---|
| 0–4 s | Stationary |
| 4–10.5 s | Tilting |
| 10.5–15 s | Stationary |
| 15–24.5 s | Repetitive sliding |
| 24.5–31.5 s | Stationary |

Acceleration shifted between axes during tilting and exhibited repetitive peaks during sliding. Angular velocity increased during rotation and returned near baseline during rest.

**Conclusion:** The prototype captured distinct physical motion patterns. These observations are qualitative, not classification accuracy measurements.

[Raw data](recordings/v1/imu_20261129_232208_controlled_motion.csv) · [Visualization](recordings/v1/imu_20261129_232208_controlled_motion.png)

## Experiment 003 — Rhythmic Motion Frequency Estimation

**Objective:** Determine whether dominant-frequency analysis distinguishes slower from faster repetitive movement.

**Method:** Manually rock the sensor at two speeds with stationary periods before and after. Resample the Z-axis gyroscope signal onto a uniform time grid, remove its mean, apply a Hann window, and estimate the dominant FFT frequency in the 0.2–5 Hz band.

Analyze intervals of 7–14 s and 16–24 s, selected after inspecting the recording.

| Metric | Result |
|---|---:|
| Samples | 1,318 |
| Device-time span | 31.51 s |
| Median-interval sampling estimate | 41.67 Hz |
| Slow dominant frequency | 0.86 Hz |
| Fast dominant frequency | 1.88 Hz |
| Slow cycles/min | 51.5 |
| Fast cycles/min | 112.6 |
| Frequency ratio | 2.18× |

![Rhythmic motion recording](recordings/v1/imu_20261129_233446_rhythmic_motion.png)

**Conclusion:** Frequency analysis distinguished the two manually generated movement speeds. Actual motion frequencies were not independently measured; these are rocking cycles, not walking cadence.

[Analysis script](analyze_imu.py) · [Raw data](recordings/v1/imu_20261129_233446_rhythmic_motion.csv)

## Experiment 004 — Stationary Noise Characterization

**Objective:** Quantify stationary measurement variability and identify potential artifacts.

**Method:** Leave the sensor flat and undisturbed for one recording. Compute descriptive statistics for each axis and vector magnitude.

**Recording:** 1,316 samples; 31.53 s device-time span; 41.67 Hz median-interval sampling estimate.

| Axis | Mean | Standard deviation | Minimum | Maximum |
|---|---:|---:|---:|---:|
| ax (g) | 0.0117 | 0.0005 | 0.0088 | 0.0139 |
| ay (g) | −0.0137 | 0.0006 | −0.0168 | −0.0099 |
| az (g) | 1.0162 | 0.0004 | 1.0148 | 1.0177 |
| gx (°/s) | 0.2703 | 0.0302 | 0.2441 | 0.3052 |
| gy (°/s) | −0.1008 | 0.0291 | −0.1221 | −0.0610 |
| gz (°/s) | −0.0394 | 0.9621 | −15.6250 | 15.5640 |

Acceleration magnitude: mean 1.0164 g, standard deviation 0.0004 g.

Angular velocity magnitude: mean 0.3537°/s, standard deviation 0.9418°/s. Both the 95th and 99th percentiles were 0.3343°/s.

**Conclusion:** Acceleration was stable in this recording, but isolated Z-axis gyroscope spikes substantially increased variability. The cause remains unresolved. Raw artifacts were preserved rather than removed.

A single stationary recording is insufficient to establish validated noise thresholds or calibration accuracy.

[Analysis script](analyze_noise.py) · [Raw data](recordings/v1/imu_20261129_234220_stationary_baseline.csv) · [Visualization](recordings/v1/imu_20261129_234220_stationary_baseline.png)

## Experiment 005 — Frequency Estimation Repeatability

**Objective:** Assess consistency across three separate metronome-guided motion recordings.

**Method:** Rock the sensor manually at 60 BPM, reaching the opposite side on each beat, corresponding to a target of 0.5 complete cycles per second.

Use the same 8–24 s analysis interval and Z-axis FFT method for all three trials. The interval was selected after inspecting Trial 1 and retained for subsequent trials.

| Trial | Samples | Sampling estimate (Hz) | Dominant frequency (Hz) |
|---|---:|---:|---:|
| 1 | 1,317 | 41.6667 | 0.4998 |
| 2 | 1,316 | 41.6667 | 0.5005 |
| 3 | 1,315 | 41.6667 | 0.5005 |

- Total samples: 3,948.
- Mean estimated frequency: 0.5003 Hz.
- Sample standard deviation: 0.0004 Hz.
- Reported mean absolute difference from target: 0.0004 Hz.
- Mean absolute percentage difference: 0.08%.

**Interpretation:** All trials returned the dominant FFT bin near 0.5 Hz. The approximately 16-second analysis window has a frequency-bin spacing of approximately 0.0625 Hz.

Small numerical differences in the estimates reflect the frequency grid and do not establish sub-millihertz measurement precision or 99.92% sensor accuracy. The metronome is an intended timing reference, not an independent measurement of actual motion.

[Analysis script](analyze_repeatability.py) · [Results CSV](repeatability_results.csv)

[Trial 1](recordings/v1/imu_20261129_235001_repeatability_trial_1.csv) · [Trial 2](recordings/v1/imu_20261129_235312_repeatability_trial_2.csv) · [Trial 3](recordings/v1/imu_20261129_235537_repeatability_trial_3.csv)

## Experiment 006 — Intensity-Based Anomaly Detection (Detector V1)

**Objective:** Test whether a statistical detector fitted to reference rhythmic motion responds to a deliberate disruption in a separate recording.

**Method:** Use three repeatability recordings as the reference. Extract acceleration magnitude standard deviation and range, and angular velocity magnitude mean and standard deviation in one-second windows with 0.25-second steps.

Robustly scale features using reference medians and median absolute deviations. Define the score as the root mean square of scaled deviations and use the 99th percentile of reference scores as the threshold.

Evaluate the separate irregular-motion recording over approximately 5–26 s.

| Metric | Result |
|---|---:|
| Reference windows | 180 |
| Test windows | 80 |
| Threshold | 2.5123 |
| Flagged windows | 74 |
| Overall flagging rate | 92.5% |
| Peak score | 29.203 at 12.25 s |

The deliberate disruption was visible around 11.5–14 s. The detector produced a strong response but also flagged much of the surrounding ordinary movement.

![Initial intensity-based anomaly detection](recordings/v1/imu_20261130_000233_irregular_motion_detection.png)

**Conclusion:** Detector V1 responded to the disruption but showed poor specificity in this exploratory recording. Differences in swing amplitude and natural movement variation are plausible contributors, not confirmed causes.

The 92.5% figure is an overall flagging rate, not a false-positive rate.

[Detector](detect_irregular_motion.py) · [Raw data](recordings/v1/imu_20261130_000233_irregular_motion.csv) · [Scores](recordings/v1/imu_20261130_000233_irregular_motion_scores.csv)

## Experiment 007 — Rhythm-Based Anomaly Detection (Detector V2)

**Objective:** Explore whether rhythm-based features improve separation between ordinary movement and deliberate disruption despite variations in swing intensity.

**Method:** Preserve Detector V1 and develop Detector V2 using four-second windows with 0.25-second steps.

Resample three-axis gyroscope signals, remove offsets, and normalize by overall RMS intensity.

Extract:

- Dominant-frequency deviation from 0.5 Hz.
- Spectral entropy.
- Loss of autocorrelation at the expected two-second cycle.
- Off-rhythm spectral energy.

Use robust reference scaling with a minimum scale of 0.05 and the 99th-percentile reference threshold. Skip windows with RMS below 2°/s.

Evaluate both detectors on a fresh recording containing rhythmic motion, pauses, rapid irregular movement, and resumed rhythmic motion.

The approximate disruption interval was 15.5–19 s, inferred from the raw signal and experimental procedure.

| Metric | Detector V1 | Detector V2 |
|---|---:|---:|
| Reference windows | 180 | 147 |
| Test windows | 80 | 69 |
| Window duration | 1 s | 4 s |
| Threshold | 2.5123 | 2.5851 |
| Flagged windows | 36 | 30 |
| Overall flagging rate | 45.00% | 43.48% |
| Peak score | 10.160 | 21.6824 |

In a retrospective comparison of window centers in the ordinary-motion interval [8, 14) s, Detector V1 flagged 15 of 24 centers (62.5%), while Detector V2 flagged 0 of 24.

Detector V2 concentrated most flags between 14.5 and 21 s, with three additional early flags at 7–7.5 s. Both detectors responded to the deliberate disruption.

**Detector V1 on the fresh recording:**

![Intensity-based comparison](recordings/imu_20261130_001132_irregular_motion_v1_v2_detection.png)

**Detector V2 on the same recording:**

![Rhythm-based comparison](analysis/v2_detection.png)

**Conclusion:** Detector V2 showed cleaner separation in this particular recording. This is preliminary evidence supporting further investigation of rhythm-based features, not a validated reduction in false positives.

Different window lengths, overlapping windows, low-motion exclusion, retrospective interval selection, and lack of independent ground-truth labels limit direct comparison. Scores from different feature spaces are not directly comparable in magnitude.

[Fresh raw recording](recordings/imu_20261130_001132_irregular_motion_v2.csv) · [Rhythm-based detector](detect_irregular_motion_v2.py) · [V2 scores](analysis/v2_detection_scores.csv) · [V1 comparison scores](recordings/imu_20261130_001132_irregular_motion_v1_v2_scores.csv)

## Session 1 — Acquisition Issues and Findings

- A failed recording exhibited an apparent timestamp span exceeding 2,000 seconds despite a 30-second host recording target.
- Power cycling the Arduino before subsequent recordings appeared to mitigate the issue. Stale buffered data is a hypothesis, not a confirmed root cause.
- Device-time spans of approximately 31.5 seconds were reported for several 30-second host recordings.
- Isolated stationary gyroscope spikes remain unexplained.
- A 99th-percentile reference threshold does not guarantee a 1% false-positive rate on unseen data.
- The rhythm-based detector's longer windows blur event boundaries and may skip complete pauses.

The failed acquisition data is preserved in [recordings/debugging/](recordings/debugging/).

**Session outcome:** Established an independent wired six-axis acquisition pipeline, characterized stationary and rhythmic movement, investigated frequency repeatability, and developed two exploratory statistical anomaly detectors.

---

# Session 2 — Compact Wireless Hardware Development

**December 6, 2026**

## Hardware and Development Environment

The second hardware generation replaces the external IMU and breadboard architecture with a compact Seeed XIAO nRF52840 Sense.

- Nordic nRF52840 microcontroller.
- Onboard LSM6DS3 six-axis IMU.
- Bluetooth Low Energy.
- Seeed nRF52 non-mbed board package, version 1.1.13.
- Arduino C++ firmware using LSM6DS3 and Adafruit Bluefruit libraries.
- Python acquisition using PySerial and Bleak.
- NumPy, pandas, and Matplotlib for analysis.

![V2 hardware components](media/v2/01_initial_hardware_components.png)

### Preliminary Hardware Verification

Before controlled experimentation, the microcontroller and onboard IMU were tested through:

- Initial firmware compilation and upload.
- LED operation.
- USB serial communication.
- Three-axis accelerometer measurements.
- Three-axis gyroscope measurements.
- Qualitative response to manual movement.

<p align="center">
  <img src="media/v2/02_initial_firmware_test.png" width="30%" alt="Firmware verification">
  <img src="media/v2/03_v2_accelerometer_test.png" width="30%" alt="Accelerometer test">
  <img src="media/v2/04_v2_gyroscope_test.png" width="30%" alt="Gyroscope test">
</p>

Initial compilation encountered a Python executable compatibility issue in the Arduino board toolchain. A local Python executable wrapper and PATH adjustment enabled successful compilation and firmware upload.

VS Code IntelliSense diagnostics were also distinguished from actual Arduino compiler errors.

Two preliminary recordings were collected before establishing the controlled stationary protocol. These recordings are preserved separately and excluded from the calibration dataset.

[Preliminary recordings](recordings/preliminary_v2/)

## Experiment 008 — V2 Stationary Baseline Characterization

**Objective:** Characterize the onboard IMU under repeated stationary conditions and identify persistent measurement offsets.

**Method:**

1. Connect the XIAO through USB serial.
2. Place the device flat on the floor.
3. Collect approximately 30 seconds of stationary measurements.
4. Repeat for three trials while maintaining approximately the same orientation.
5. Preserve raw CSV data and visualize acceleration, angular velocity, and vector magnitudes.

The updated USB acquisition pipeline records:

```text
timestamp_ms, ax, ay, az, gx, gy, gz,
host_elapsed_s, sample_index
```

Host elapsed time and received sample indices were added to improve acquisition diagnostics. The host-generated sample index does not establish device-side sequence continuity.

| Metric | Result |
|---|---:|
| Controlled floor trials | 3 |
| Total samples | 4,039 |
| Acceleration magnitude | Approximately 1.03 g |
| Angular velocity magnitude | Approximately 4°/s |
| Persistent gyroscope offsets | Observed on all three axes |

![V2 stationary floor baseline](recordings/v2/imu_v2_20261206_143122_stationary_floor_trial_1.png)

A brief transient was visible in the second floor recording. Its cause was not established, and the original measurements were preserved.

**Conclusion:** The onboard IMU produced stable stationary acceleration measurements but exhibited persistent gyroscope offsets, motivating axis-specific bias correction.

The acceleration magnitude near 1.03 g does not independently establish accelerometer accuracy.

[Acquisition script](collect_imu_v2.py) · [Visualization script](visualize_imu_v2.py)

[Floor Trial 1](recordings/v2/imu_v2_20261206_143122_stationary_floor_trial_1.csv) · [Floor Trial 2](recordings/v2/imu_v2_20261206_143456_stationary_floor_trial_2.csv) · [Floor Trial 3](recordings/v2/imu_v2_20261206_143605_stationary_floor_trial_3.csv)

## Experiment 009 — Stationary Surface Comparison

**Objective:** Investigate whether stationary sensor behavior remains consistent when the device is placed on a desk rather than the floor.

**Method:** Collect two additional stationary recordings with the device resting on a desk in approximately the same orientation as the floor trials.

| Metric | Floor recordings | Desk recordings |
|---|---:|---:|
| Trials | 3 | 2 |
| Samples | 4,039 | 2,693 |
| Acceleration magnitude | ~1.03 g | ~1.03 g |
| Gyroscope magnitude | ~4°/s | ~4°/s |

![V2 stationary desk baseline](recordings/v2/imu_v2_20261206_143904_stationary_desk_trial_1.png)

**Results:** Both surfaces produced visually similar stationary measurement patterns. Persistent gyroscope offsets remained present across the recordings.

**Conclusion:** The observed gyroscope bias was not limited to a single stationary surface.

The desk recordings were retained as held-out evaluation data for the subsequent calibration experiment.

**Limitations:** Surface effects were evaluated descriptively. The experiment did not establish statistical equivalence or isolate vibration, orientation, or temperature effects.

[Desk Trial 1](recordings/v2/imu_v2_20261206_143904_stationary_desk_trial_1.csv) · [Desk Trial 2](recordings/v2/imu_v2_20261206_144045_stationary_desk_trial_2.csv)

## Experiment 010 — Gyroscope Bias Calibration

**Objective:** Estimate and correct persistent stationary gyroscope offsets using separate calibration and evaluation recordings.

**Method:** Pool the three stationary floor recordings and calculate the arithmetic mean of each gyroscope axis.

For each axis:

```text
bias = mean(stationary calibration measurements)

corrected measurement = raw measurement − bias
```

Apply the estimated offsets to both held-out desk recordings without recalculating them.

### Calibration Parameters

| Axis | Estimated bias (°/s) |
|---|---:|
| gx | +1.210555 |
| gy | −3.475633 |
| gz | +1.670763 |

Calibration dataset: 4,039 samples from three floor recordings.

Evaluation dataset: 2,693 samples from two desk recordings.

### Results

| Metric | Desk Trial 1 | Desk Trial 2 |
|---|---:|---:|
| Samples | 1,346 | 1,347 |
| Raw mean magnitude (°/s) | 4.051257 | 4.059462 |
| Corrected mean magnitude (°/s) | 0.105386 | 0.106286 |
| Raw magnitude standard deviation (°/s) | 0.073520 | 0.070607 |
| Corrected magnitude standard deviation (°/s) | 0.046636 | 0.047001 |
| Magnitude reduction | 97.40% | 97.38% |

**Overall results:**

- Mean raw angular velocity magnitude: 4.055360°/s.
- Mean corrected angular velocity magnitude: 0.105836°/s.
- Average reduction: **97.39%**.

Overall magnitudes and reduction percentages are averages across trials.

![Gyroscope bias calibration](analysis/v2/calibration/gyro_calibration_comparison.png)

**Conclusion:** Axis-specific bias correction substantially reduced stationary angular velocity magnitude across both held-out recordings.

**Limitations:** Calibration was performed offline using the same device and development session. The experiment does not establish overall sensor accuracy, dynamic accuracy, temperature stability, or long-term calibration reliability.

Accelerometer calibration was not performed.

[Calibration script](calibrate_imu_v2.py) · [Calibration parameters](analysis/v2/calibration/gyro_calibration.json) · [Numerical results](analysis/v2/calibration/calibration_results.csv) · [Corrected datasets](analysis/v2/calibration/)

## Experiment 011 — Calibration Validation After Power Cycle

**Objective:** Determine whether the previously calculated gyroscope offsets remain effective after restarting the microcontroller.

**Method:**

1. Disconnect the XIAO from USB power.
2. Reconnect the device and allow it to settle.
3. Collect a fresh stationary recording.
4. Load the original calibration parameters from Experiment 010.
5. Apply the offsets without recalculating them.

### Results

| Axis | Original bias (°/s) | New stationary mean (°/s) | Residual offset (°/s) |
|---|---:|---:|---:|
| gx | 1.210555 | 1.173098 | −0.037457 |
| gy | −3.475633 | −3.496776 | −0.021143 |
| gz | 1.670763 | 1.724881 | 0.054119 |

| Metric | Result |
|---|---:|
| Samples | 1,346 |
| Raw mean magnitude | 4.072861°/s |
| Corrected mean magnitude | 0.124833°/s |
| Reduction | **96.94%** |

![Power-cycle calibration validation](analysis/v2/validation/power_cycle_comparison.png)

A brief disturbance appeared within the first second of recording in both acceleration and angular velocity measurements. The cause remains unconfirmed, and the affected samples were preserved.

**Conclusion:** The original calibration parameters remained effective following one power cycle, achieving a reduction only 0.45 percentage points below the previous held-out evaluation.

**Limitations:** One power cycle provides preliminary evidence of short-term stability, not long-term calibration reliability.

[Raw recording](recordings/v2/imu_v2_20261206_213001_stationary_power_cycle_trial_1.csv) · [Validation script](validate_calibration_v2.py) · [Validation results](analysis/v2/validation/)

## Experiment 012 — Bluetooth Low Energy Communication

**Objective:** Establish wireless communication independently of IMU acquisition before integrating both systems.

### Device Discovery

Develop firmware advertising the device as `GaitTrace-V2` using the Nordic UART Service.

Use Python and Bleak to discover the device.

| Metric | Result |
|---|---|
| Advertised device name | GaitTrace-V2 |
| Discovery | Successful |
| Observed RSSI | −64 dBm |
| Service | Nordic UART Service |
| Connection | Successful |

Service UUID:

```text
6e400001-b5a3-f393-e0a9-e50e24dcca9e
```

Notification characteristic UUID:

```text
6e400003-b5a3-f393-e0a9-e50e24dcca9e
```

The initial Python scan failed because Bluetooth was disabled on the host computer. Enabling Bluetooth resolved the discovery issue.

### Wireless Counter Transmission

Transmit incrementing counter messages at approximately one-second intervals and receive them through Python notifications.

The initial firmware used separate writes for the message prefix and counter.

During the first test, messages 7 and 8 appeared on the same line. All intermediate counter values remained present.

The firmware was modified to construct each complete message, including its newline, before transmitting it through a single write.

| Metric | Initial test | Updated test |
|---|---:|---:|
| Reception period | 15 s | 15 s |
| First received counter | 1 | 2 |
| Last received counter | 14 | 16 |
| Messages received | 14 | 15 |
| Missing intermediate values | 0 | 0 |
| Observed formatting issues | 1 | 0 |

![Bluetooth communication test](media/v2/05_bluetooth_message_test.png)

The initial counter values may have been transmitted before Python completed notification subscription. This explanation is plausible but was not independently confirmed.

The integrated wireless IMU firmware subsequently addressed this startup behavior by waiting for notifications to be enabled before beginning a streaming session.

**Conclusion:** BLE advertising, discovery, connection, wireless notification reception, and disconnection were successfully demonstrated. The observed formatting issue did not recur after consolidating each message into one write.

**Limitations:** These short, low-frequency counter tests do not establish sustained high-frequency transmission reliability.

[Bluetooth firmware](firmware/gaittrace_v2_bluetooth_test/) · [Discovery script](scan_ble_v2.py) · [Communication test](test_ble_v2.py)

## Experiment 013 — Wireless Six-Axis IMU Acquisition

**Objective:** Integrate the onboard IMU with BLE communication, establish a wireless acquisition pipeline, evaluate transmission reliability, investigate sampling performance, and assess motion response and calibration.

### 013A — Integrated Wireless Firmware

Combine the previously verified IMU and BLE firmware.

The integrated firmware:

- Initializes the onboard six-axis IMU.
- Advertises the BLE UART service.
- Waits for an active connection and enabled notifications.
- Resets the sequence counter at the start of a streaming session.
- Targets a 20 ms sampling interval.
- Encodes each measurement as a fixed-size binary packet.
- Transmits measurements without requiring an active USB serial connection.

### Binary Packet Structure

| Field | Data type | Size |
|---|---|---:|
| Sequence number | Unsigned 32-bit integer | 4 bytes |
| Device timestamp | Unsigned 32-bit integer | 4 bytes |
| ax, ay, az | Three signed 16-bit integers | 6 bytes |
| gx, gy, gz | Three signed 16-bit integers | 6 bytes |
| Total | | 20 bytes |

Python decoding format:

```python
"<II6h"
```

Acceleration values are multiplied by 1,000 before encoding, providing an encoding resolution of 0.001 g.

Angular velocity values are multiplied by 10, providing an encoding resolution of 0.1°/s.

The 20-byte format was selected to fit the standard BLE notification payload without requiring a larger negotiated payload.

Encoding resolution does not represent sensor accuracy. Integer conversion introduces quantization, and values outside the representable range are clipped.

### 013B — Python Wireless Acquisition

Develop a Python collector using Bleak to discover the device, connect, subscribe to notifications, decode binary packets, and save timestamped CSV measurements.

Each decoded recording contains:

```text
timestamp_ms, ax, ay, az, gx, gy, gz,
host_elapsed_s, sample_index, device_sequence
```

The collector reports:

- Valid and invalid packet counts.
- First and last device sequence numbers.
- Missing intermediate sequence values.
- Duplicate and backward sequence values.
- Non-increasing timestamps.
- Host and device recording durations.
- Effective received sampling rate.
- Median and maximum device sample intervals.

The device-generated sequence number provides stronger acquisition diagnostics than the host-generated sample index used in earlier USB experiments.

### 013C–E — Stationary Wireless Acquisition and Visualization

**Method:** Leave the USB-powered XIAO stationary on a desk and collect approximately 30 seconds of motion measurements through Bluetooth.

The USB connection supplies power only; the recorded sensor measurements are received through BLE notifications.

### Initial Wireless Recording

| Metric | Result |
|---|---:|
| Valid samples | 491 |
| Invalid packets | 0 |
| First sequence | 0 |
| Last sequence | 490 |
| Missing intermediate sequences | 0 |
| Duplicate sequences | 0 |
| Backward sequences | 0 |
| Observed sequence loss | 0.000% |
| Device duration | 29.921 s |
| Host duration | 30.000 s |
| Effective received rate | 16.38 Hz |
| Median sample interval | 60 ms |
| Maximum sample interval | 91 ms |
| Non-increasing timestamps | 0 |

![Initial wireless stationary recording](recordings/v2/imu_v2_20261206_224310_ble_stationary_trial_1.png)

The acceleration magnitude remained near 1.03 g, and the persistent gyroscope offsets were visually consistent with earlier USB recordings.

**Conclusion:** The integrated firmware and Python collector successfully transmitted, decoded, and stored six-axis motion measurements wirelessly.

The effective acquisition rate was substantially below the intended 50 Hz target.

[Wireless firmware](firmware/gaittrace_v2_wireless_imu/) · [Python collector](collect_ble_imu_v2.py) · [Raw recording](recordings/v2/imu_v2_20261206_224310_ble_stationary_trial_1.csv)

### 013F — Wireless Sampling Rate Optimization

**Objective:** Investigate whether requesting a shorter BLE connection interval improves the effective acquisition rate.

**Method:** Modify the firmware to request a connection interval of 15–20 ms:

```cpp
Bluefruit.Periph.setConnInterval(12, 16);
```

The parameters are expressed in units of 1.25 ms.

Collect a second stationary recording using the modified firmware.

### Results

| Metric | Original configuration | Adjusted configuration |
|---|---:|---:|
| Valid samples | 491 | 490 |
| Invalid packets | 0 | 0 |
| First sequence | 0 | 0 |
| Last sequence | 490 | 489 |
| Missing intermediate sequences | 0 | 0 |
| Duplicate sequences | 0 | 0 |
| Backward sequences | 0 | 0 |
| Observed sequence loss | 0.000% | 0.000% |
| Device duration | 29.921 s | 29.920 s |
| Host duration | 30.000 s | 30.000 s |
| Effective received rate | 16.38 Hz | 16.34 Hz |
| Median sample interval | 60 ms | 60 ms |
| Maximum sample interval | 91 ms | 91 ms |
| Non-increasing timestamps | 0 | 0 |

![Second wireless stationary recording](recordings/v2/imu_v2_20261206_225228_ble_stationary_trial_2.png)

### Second Trial Sensor Statistics

| Axis | Mean | Standard deviation | Minimum | Maximum |
|---|---:|---:|---:|---:|
| ax (g) | −0.020210 | 0.001060 | −0.024 | −0.017 |
| ay (g) | −0.003014 | 0.001277 | −0.007 | 0.001 |
| az (g) | 1.030149 | 0.001463 | 1.024 | 1.043 |
| gx (°/s) | 1.232653 | 0.070892 | 0.8 | 1.5 |
| gy (°/s) | −3.488163 | 0.100014 | −3.9 | −3.2 |
| gz (°/s) | 1.727143 | 0.076863 | 1.5 | 1.9 |

Acceleration magnitude: mean 1.030353 g, standard deviation 0.001462 g.

Angular velocity magnitude: mean 4.084186°/s, standard deviation 0.100398°/s.

**Conclusion:** The connection interval request did not produce a meaningful improvement in acquisition frequency.

The absence of intermediate sequence gaps, combined with a median device timestamp interval of 60 ms, suggests that measurements are being generated more slowly than intended rather than simply being lost during transmission.

Potential contributors include sensor-read duration, blocking BLE writes, negotiated connection timing, and firmware execution behavior.

The actual negotiated BLE connection interval was not measured, and the underlying bottleneck remains unresolved.

Further optimization was deferred to the next development session.

[Trial 1](recordings/v2/imu_v2_20261206_224310_ble_stationary_trial_1.csv) · [Trial 2](recordings/v2/imu_v2_20261206_225228_ble_stationary_trial_2.csv)

### 013G — Wireless Controlled Motion Testing

**Objective:** Verify that the wireless sensing system captures distinguishable stationary, slow rotational, and faster rotational motion.

**Method:** Collect two approximately 30-second recordings while manually rotating the USB-powered device.

Intended protocol:

| Interval | Intended motion |
|---|---|
| 0–5 s | Stationary |
| 5–15 s | Slow rotation |
| 15–20 s | Stationary |
| 20–25 s | Faster rotation |
| 25–30 s | Stationary |

The timing was manually controlled and deviated from the intended intervals. Both recordings were preserved.

**Trial 1:**

![Wireless controlled motion trial 1](recordings/v2/imu_v2_20261206_225743_ble_controlled_motion_trial_1.png)

The first trial captured distinct movement phases, although transitions occurred later than intended.

**Trial 2:**

![Wireless controlled motion trial 2](recordings/v2/imu_v2_20261206_230420_ble_controlled_motion_trial_2.png)

The second trial followed the intended timing more closely.

| Approximate observed interval | Motion |
|---|---|
| 0–4.5 s | Stationary |
| 4.5–16 s | Slow rotation |
| 16–19 s | Stationary |
| 19–24 s | Faster rotation |
| 24–30 s | Stationary |

These intervals were estimated retrospectively from the recorded signals.

### Trial 2 Quantitative Results

| Metric | Result |
|---|---:|
| Samples | 489 |
| Mean acceleration magnitude | 1.025449 g |
| Acceleration magnitude standard deviation | 0.056980 g |
| Minimum acceleration magnitude | 0.539647 g |
| Maximum acceleration magnitude | 1.411084 g |
| Mean angular velocity magnitude | 61.636765°/s |
| Angular velocity magnitude standard deviation | 101.762246°/s |
| Maximum angular velocity magnitude | 717.439991°/s |

The faster rotational phase produced substantially larger angular velocity peaks than the slow rotational phase. Both recordings showed a return toward the stationary baseline.

An incorrect stationary-baseline graph title was identified and corrected by regenerating the visualizations from the original CSV recordings. No raw measurements were altered.

**Conclusion:** The wireless sensing system captured distinguishable stationary and rotational motion phases.

**Limitations:** Movement was manually generated, without an independent motion reference or synchronized ground-truth labels. These recordings are not human gait data. Full transmission integrity summaries for the motion trials have not been established in this log.

[Motion Trial 1](recordings/v2/imu_v2_20261206_225743_ble_controlled_motion_trial_1.csv) · [Motion Trial 2](recordings/v2/imu_v2_20261206_230420_ble_controlled_motion_trial_2.csv)

### 013H — Wireless Gyroscope Calibration Evaluation

**Objective:** Determine whether the original USB-derived gyroscope offsets remain effective on measurements acquired through binary Bluetooth transmission.

**Method:** Load the original calibration parameters from Experiment 010 and apply them to both stationary wireless recordings.

No additional sensor measurements were collected, and no calibration parameters were recalculated.

This analysis was performed offline with the microcontroller disconnected from power.

### Results

| Metric | Wireless Trial 1 | Wireless Trial 2 |
|---|---:|---:|
| Samples | 491 | 490 |
| Raw mean magnitude (°/s) | 4.091870 | 4.084186 |
| Corrected mean magnitude (°/s) | 0.150303 | 0.148206 |
| Reduction | 96.33% | 96.37% |

**Overall results:**

- Total evaluation samples: 981.
- Mean raw angular velocity magnitude: 4.088028°/s.
- Mean corrected angular velocity magnitude: 0.149254°/s.
- Average reduction: **96.35%**.

Overall magnitudes and reduction percentages are averages across trials.

![Wireless gyroscope calibration](analysis/v2/wireless_calibration/wireless_calibration_comparison.png)

**Conclusion:** The original calibration parameters remained effective on both wireless stationary recordings despite the change in communication method and binary encoding resolution.

The corrected magnitude was slightly higher than in the USB evaluations. Potential contributors include quantization, sensor bias variation, and differences in acquisition conditions. Their individual effects were not isolated.

**Limitations:** This experiment establishes preliminary stationary bias correction across acquisition methods, not dynamic measurement accuracy or long-term calibration stability.

[Wireless calibration script](validate_ble_calibration_v2.py) · [Numerical results](analysis/v2/wireless_calibration/wireless_calibration_results.csv) · [Corrected datasets](analysis/v2/wireless_calibration/)

---

# Consolidated Experimental Findings

## Gyroscope Calibration Summary

The same calibration parameters estimated from 4,039 stationary floor samples were applied across three subsequent evaluations.

| Evaluation | Samples | Raw magnitude (°/s) | Corrected magnitude (°/s) | Reduction |
|---|---:|---:|---:|---:|
| Held-out USB desk recordings | 2,693 | 4.055360 | 0.105836 | 97.39% |
| USB after power cycle | 1,346 | 4.072861 | 0.124833 | 96.94% |
| Wireless stationary recordings | 981 | 4.088028 | 0.149254 | 96.35% |

Total evaluation samples: 5,020.

All three evaluations achieved greater than 96% reduction in mean stationary angular velocity magnitude without recalculating the calibration parameters.

These results quantify stationary bias correction, not overall sensor accuracy.

## Acquisition Reliability Summary

| Metric | V1 USB | V2 BLE |
|---|---|---|
| Six-axis acquisition | Demonstrated | Demonstrated |
| Observed acquisition rate | ~41.67 Hz | 16.34–16.38 Hz |
| Device timestamps | Yes | Yes |
| Device sequence numbers | No | Yes |
| Host elapsed time | Not in original CSV schema | Yes |
| Invalid packets in stationary BLE trials | Not applicable | 0 |
| Missing intermediate BLE sequences | Not measurable | 0 observed |
| Battery-powered operation | Not tested | Not tested |

The V1 sampling estimate is based on median device intervals, while the reported BLE rate is calculated from received sample count and device-time span. These estimates are not identical measurement methods.

The absence of observed sequence gaps does not establish that no measurements were lost before the first received packet or after the last received packet.

## Engineering Decisions and Troubleshooting

| Issue | Response | Outcome |
|---|---|---|
| Arduino toolchain Python executable issue | Configure a local Python wrapper and PATH | Firmware compiled and uploaded |
| Persistent stationary gyroscope bias | Estimate and subtract axis-specific offsets | 97.39% reduction on held-out USB recordings |
| Calibration stability after restart | Apply unchanged offsets after power cycle | 96.94% reduction |
| Bluetooth disabled on host | Enable Bluetooth and repeat discovery | Successful device discovery |
| Joined counter messages | Consolidate each message into a single write | Formatting issue did not recur |
| Counter transmission before notification subscription | Wait for enabled notifications in integrated firmware | Stationary wireless recordings began at sequence 0 |
| Text transmission overhead and framing concerns | Implement fixed-size binary packets | Successful six-axis wireless decoding |
| Wireless rate below 50 Hz target | Request shorter BLE connection interval | No meaningful improvement |
| Incorrect motion graph title | Regenerate graph from existing CSV | Corrected visualization without modifying raw data |
| Calibration transfer to wireless measurements | Apply existing USB-derived offsets | 96.35% reduction |

## Current Limitations

- Wireless acquisition remains approximately 16.3 Hz rather than the intended 50 Hz.
- The wireless sampling bottleneck has not been isolated.
- Earlier V1 timestamp discontinuities and isolated gyroscope outliers remain unexplained.
- V2 calibration has been evaluated only under stationary conditions.
- Long-term calibration stability and temperature dependence remain untested.
- Accelerometer calibration has not been performed.
- Binary encoding introduces measurement quantization.
- Manual movement varies in amplitude, orientation, and timing.
- No independently synchronized motion reference or ground-truth gait labels were used.
- Battery-powered operation and ankle-mounted sensing have not yet been demonstrated.
- No independent human walking recordings have been collected.
- The physical sensing pipeline has not been integrated with the original personalized and population-based ML models.
- Clinical accuracy and neurological gait anomaly detection have not been established.

---

# Reproduction

## Python Environment

From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt
pip install pyserial bleak numpy pandas matplotlib scipy
```

## Hardware V1 — Wired Acquisition

Install the Arduino Nano ESP32 board package and Arduino Modulino library.

Select GPIO-based pin numbering and upload the appropriate [V1 IMU firmware](firmware/gaittrace_imu_v1/).

Configure the serial port in `collect_imu.py` and close Arduino IDE's serial monitor or plotter before acquisition.

```bash
python hardware/collect_imu.py
python hardware/visualize_imu.py
```

V1 analysis scripts:

```bash
python hardware/analyze_imu.py
python hardware/analyze_noise.py
python hardware/analyze_repeatability.py
python hardware/detect_irregular_motion.py
python hardware/detect_irregular_motion_v2.py
```

**Reproduction note:** Following the reorganization of recordings into hardware-specific directories, some legacy scripts still require path corrections. The original V1 recordings are now located in `hardware/recordings/v1/`, while the fresh irregular-motion comparison recording remains directly under `hardware/recordings/`.

The frequency analysis script should be pointed explicitly at the rhythmic-motion recording to reproduce Experiment 003.

To reproduce the intensity-based detector comparison in Experiment 007, select the fresh irregular-motion recording rather than the original Experiment 006 recording.

## Hardware V2 — Bluetooth Communication

Install the Seeed nRF52 non-mbed board package in Arduino IDE and select the XIAO nRF52840 Sense.

Upload the [Bluetooth test firmware](firmware/gaittrace_v2_bluetooth_test/).

Enable Bluetooth on the host computer and grant the necessary permissions.

```bash
python hardware/scan_ble_v2.py
python hardware/test_ble_v2.py
```

## Hardware V2 — Wireless IMU Acquisition

Upload the [integrated wireless IMU firmware](firmware/gaittrace_v2_wireless_imu/).

```bash
python hardware/collect_ble_imu_v2.py
```

The acquisition script saves timestamped recordings under `hardware/recordings/v2/`.

The recording filename suffix currently identifies the experimental condition and trial. Update it appropriately before collecting a new experimental recording.

The visualization script currently requires selecting the intended recording and graph title in the source code.

```bash
python hardware/visualize_imu_v2.py
```

Future improvements will introduce explicit command-line recording selection, experiment labels, and automatic graph titles.

## Offline Calibration Reproduction

These scripts operate on existing recordings and do not require connected hardware.

```bash
python hardware/calibrate_imu_v2.py
python hardware/validate_calibration_v2.py
python hardware/validate_ble_calibration_v2.py
```

The scripts generate calibration parameters, corrected datasets, numerical evaluation results, and comparison graphs under:

```text
hardware/analysis/v2/
├── calibration/
├── validation/
└── wireless_calibration/
```

Original raw measurements are preserved.

---

# Next Development Priorities

## Acquisition and Firmware

- [ ] Instrument sensor-read duration and BLE write duration.
- [ ] Measure the negotiated BLE connection interval.
- [ ] Improve wireless acquisition toward the intended 50 Hz target.
- [ ] Evaluate sustained transmission reliability and timing.
- [ ] Improve experiment configuration and recording selection.
- [ ] Evaluate calibration stability across additional sessions and conditions.

## Physical Wearable Development

- [ ] Integrate a compatible rechargeable battery.
- [ ] Develop a protective enclosure.
- [ ] Implement secure ankle-mounted attachment.
- [ ] Validate battery-powered wireless operation.
- [ ] Evaluate mounting stability and movement artifacts.
- [ ] Collect initial human walking recordings under appropriate safety and consent procedures.

## Signal Processing and Machine Learning

- [ ] Investigate gait-related temporal and frequency features.
- [ ] Evaluate repeatability across independent walking trials.
- [ ] Adapt feature extraction to ankle-mounted sensor measurements.
- [ ] Investigate integration with the original personalized and hybrid anomaly detection models.
- [ ] Evaluate generalization and false-alarm behavior using held-out recordings.

---

# Development Summary

## November 29, 2026

Established a working wired six-axis IMU acquisition pipeline and completed seven exploratory hardware experiments.

The prototype captured stationary, rotational, and repetitive motion; supported FFT-based frequency estimation; exposed acquisition and sensor reliability issues; and enabled comparison of two statistical anomaly detection approaches.

## December 6, 2026

Transitioned from a breadboard-based sensing architecture to a compact microcontroller with an onboard IMU and Bluetooth Low Energy.

Completed repeated stationary characterization, axis-specific gyroscope bias correction, held-out evaluation, power-cycle validation, wireless communication, binary IMU acquisition, sequence continuity analysis, controlled wireless motion testing, and wireless calibration evaluation.

The original calibration parameters achieved greater than 96% reduction in stationary angular velocity magnitude across all three evaluation conditions.

Wireless acquisition was successfully demonstrated at approximately 16.3 Hz, with no observed intermediate sequence gaps across two stationary recordings. The intended 50 Hz acquisition target remains an unresolved engineering objective.

These experiments establish a foundation for battery-powered wearable development and future personalized gait research. They do not establish medical gait anomaly detection capability.