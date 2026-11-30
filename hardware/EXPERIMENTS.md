# GaitTrace | Hardware Experimental Log
 
**Prototype:** Breadboard-based IMU acquisition system  
**Status:** Exploratory bench testing; not clinical or human gait validation

## 1. Objective

Extend GaitTrace beyond public-dataset-based machine learning research by developing a physical motion-sensing prototype, collecting independent IMU measurements, and evaluating preliminary signal-processing and anomaly-detection methods.

## 2. Hardware and acquisition pipeline

- Arduino Nano ESP32 and Arduino Modulino Movement six-axis IMU.
- Solderless breadboard and Qwiic breakout cable; 3.3 V, GND, SDA (A4), SCL (A5).
- Arduino C++ firmware using the Arduino_Modulino library and GPIO pin numbering.
- USB serial acquisition with Python and PySerial; serial configuration of 115200 baud.
- Timestamped CSV storage, NumPy/Pandas analysis, and Matplotlib visualization.
- Firmware loop delay of 20 ms; observed median-interval sampling estimate approximately 41.67 Hz in analyzed trials, rather than the nominal 50 Hz target.

Each raw sample contains `timestamp_ms, ax, ay, az, gx, gy, gz`. Acceleration is expressed in g and angular velocity in degrees per second. Device timestamps are converted to elapsed seconds for analysis.

**Pipeline:** Physical motion → IMU → ESP32 firmware → USB → Python acquisition → CSV → visualization and statistical analysis.

## 3. Experiments

### Experiment 001 — Initial acquisition test

**Objective:** Verify end-to-end communication and persistent recording.

**Method:** Record approximately 30 seconds of bench-top sensor data, including incidental movement, and visualize all six channels.

**Results:** 1,319 samples saved. Stationary acceleration was approximately 1 g along the Z-axis, with visible responses to movement. The plotted device-time span was approximately 31.5 seconds.

**Conclusion:** The hardware-to-Python acquisition pipeline produced usable initial recordings. This was an informal test, not a controlled stationary baseline.

[Raw data](recordings/imu_20261129_230803_initial_test.csv) · [Visualization](recordings/imu_20261129_230803_initial_test.png)

### Experiment 002 — Controlled motion response

**Objective:** Assess response to stationary conditions, orientation changes, and repetitive translation.

**Method:** Alternate between resting flat, lifting and tilting, resting again, sliding back and forth on the table, and returning to rest.

**Results:** Approximate phases observed in the graph were 0–4 s (rest), 4–10.5 s (tilting), 10.5–15 s (rest), 15–24.5 s (repetitive sliding), and 24.5–31.5 s (rest). Acceleration shifted between axes during tilting and exhibited repetitive peaks during sliding. Angular velocity increased during rotation and returned near baseline during rest.

**Conclusion:** The prototype captured distinct physical motion patterns. These observations are qualitative, not classification accuracy measurements.

[Raw data](recordings/imu_20261129_232208_controlled_motion.csv) · [Visualization](recordings/imu_20261129_232208_controlled_motion.png)

### Experiment 003 — Rhythmic motion frequency estimation

**Objective:** Determine whether dominant-frequency analysis distinguishes slower from faster repetitive movement.

**Method:** Manually rock the sensor at two speeds with stationary periods before and after. Resample the Z-axis gyroscope signal onto a uniform time grid, remove its mean, apply a Hann window, and estimate the dominant FFT frequency in the 0.2–5 Hz band. Analyze 7–14 s and 16–24 s, selected after inspecting the recording.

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

**Conclusion:** Frequency analysis distinguished the two manually generated movement speeds. Actual motion frequencies were not independently measured; these are rocking cycles, not walking cadence.

[Analysis script](analyze_imu.py) · [Raw data](recordings/imu_20261129_233446_rhythmic_motion.csv) · [Visualization](recordings/imu_20261129_233446_rhythmic_motion.png)

### Experiment 004 — Stationary noise characterization

**Objective:** Quantify stationary measurement variability and identify potential artifacts.

**Method:** Leave the sensor flat and undisturbed for one recording. Compute descriptive statistics for each axis and vector magnitude.

**Recording:** 1,316 samples; 31.53 s device-time span; 41.67 Hz median-interval sampling estimate.

| Axis | Mean | Standard deviation | Minimum | Maximum |
|---|---:|---:|---:|---:|
| ax (g) | 0.0117 | 0.0005 | 0.0088 | 0.0139 |
| ay (g) | -0.0137 | 0.0006 | -0.0168 | -0.0099 |
| az (g) | 1.0162 | 0.0004 | 1.0148 | 1.0177 |
| gx (°/s) | 0.2703 | 0.0302 | 0.2441 | 0.3052 |
| gy (°/s) | -0.1008 | 0.0291 | -0.1221 | -0.0610 |
| gz (°/s) | -0.0394 | 0.9621 | -15.6250 | 15.5640 |

Acceleration magnitude: mean 1.0164 g, standard deviation 0.0004 g. Angular velocity magnitude: mean 0.3537°/s, standard deviation 0.9418°/s; both the 95th and 99th percentiles were 0.3343°/s.

**Conclusion:** Acceleration was stable in this recording, but isolated Z-axis gyroscope spikes substantially increased variability. The cause is unresolved. Raw artifacts were preserved rather than removed. A single stationary recording is insufficient to establish validated noise thresholds or calibration accuracy.

[Analysis script](analyze_noise.py) · [Raw data](recordings/imu_20261129_234220_stationary_baseline.csv) · [Visualization](recordings/imu_20261129_234220_stationary_baseline.png)

### Experiment 005 — Frequency estimation repeatability

**Objective:** Assess consistency across three separate metronome-guided motion recordings.

**Method:** Rock the sensor manually at 60 BPM, reaching the opposite side on each beat (target: 0.5 complete cycles/s). Use the same 8–24 s analysis interval and Z-axis FFT method for all three trials. The interval was selected after inspecting trial 1 and retained for subsequent trials.

| Trial | Samples | Sampling estimate (Hz) | Dominant frequency (Hz) |
|---|---:|---:|---:|
| 1 | 1,317 | 41.6667 | 0.4998 |
| 2 | 1,316 | 41.6667 | 0.5005 |
| 3 | 1,315 | 41.6667 | 0.5005 |

Total samples: 3,948. Mean estimated frequency: 0.5003 Hz; sample standard deviation: 0.0004 Hz. Reported mean absolute difference from target: 0.0004 Hz; mean absolute percentage difference: 0.08%.

**Interpretation:** All trials returned the dominant FFT bin near 0.5 Hz. The approximately 16-second analysis window has a frequency-bin spacing of approximately 0.0625 Hz. Small numerical differences in the estimates reflect the frequency grid and do not establish sub-millihertz measurement precision or 99.92% sensor accuracy. The metronome is an intended timing reference, not an independent measurement of actual motion.

[Analysis script](analyze_repeatability.py) · [Results CSV](repeatability_results.csv)

[Trial 1](recordings/imu_20261129_235001_repeatability_trial_1.csv) · [Trial 2](recordings/imu_20261129_235312_repeatability_trial_2.csv) · [Trial 3](recordings/imu_20261129_235537_repeatability_trial_3.csv)

### Experiment 006 — Intensity-based anomaly detection (V1)

**Objective:** Test whether a statistical detector fitted to reference rhythmic motion responds to a deliberate disruption in a separate recording.

**Method:** Use three repeatability recordings as the reference. Extract acceleration magnitude standard deviation and range, and angular velocity magnitude mean and standard deviation in one-second windows with 0.25-second steps. Robustly scale features using reference medians and median absolute deviations. Define the score as the root mean square of scaled deviations; use the 99th percentile of reference scores as the threshold. Evaluate the separate irregular-motion recording over approximately 5–26 s.

| Metric | Result |
|---|---:|
| Reference windows | 180 |
| Test windows | 80 |
| Threshold | 2.5123 |
| Flagged windows | 74 |
| Overall flagging rate | 92.5% |
| Peak score | 29.203 at 12.25 s |

The deliberate disruption was visible around 11.5–14 s. The detector produced a strong response but also flagged much of the surrounding ordinary movement.

**Conclusion:** V1 responded to the disruption but showed poor specificity in this exploratory recording. Differences in swing amplitude and natural movement variation are plausible contributors, not confirmed causes. The 92.5% figure is an overall flagging rate, not a false-positive rate.

[Detector](detect_irregular_motion.py) · [Raw data](recordings/imu_20261130_000233_irregular_motion.csv) · [Scores](recordings/imu_20261130_000233_irregular_motion_scores.csv)

![V1 initial anomaly detection](recordings/imu_20261130_000233_irregular_motion_detection.png)

### Experiment 007 — Rhythm-based anomaly detection (V2)

**Objective:** Explore whether rhythm-based features improve separation between ordinary movement and deliberate disruption despite variations in swing intensity.

**Method:** Preserve V1 and develop V2 using four-second windows with 0.25-second steps. Resample three-axis gyroscope signals, remove offsets, and normalize by overall RMS intensity. Extract dominant-frequency deviation from 0.5 Hz, spectral entropy, loss of autocorrelation at the expected two-second cycle, and off-rhythm spectral energy. Use robust reference scaling with a minimum scale of 0.05 and the 99th-percentile reference threshold. Skip windows with RMS below 2°/s. Evaluate both detectors on a fresh recording containing rhythmic motion, pauses, rapid irregular movement, and resumed rhythmic motion.

The approximate disruption interval was 15.5–19 s, inferred from the raw signal and experimental procedure.

| Metric | V1 | V2 |
|---|---:|---:|
| Reference windows | 180 | 147 |
| Test windows | 80 | 69 |
| Window duration | 1 s | 4 s |
| Threshold | 2.5123 | 2.5851 |
| Flagged windows | 36 | 30 |
| Overall flagging rate | 45.00% | 43.48% |
| Peak score | 10.160 | 21.6824 |

In a retrospective comparison of window centers in the ordinary-motion interval [8, 14) s, V1 flagged 15 of 24 centers (62.5%), while V2 flagged 0 of 24. V2 concentrated most flags between 14.5 and 21 s, with three additional early flags at 7–7.5 s. Both detectors responded to the deliberate disruption.

**Conclusion:** V2 showed cleaner separation in this particular recording. This is preliminary evidence supporting further investigation of rhythm-based features, not a validated reduction in false positives. Different window lengths, overlapping windows, low-motion exclusion, retrospective interval selection, and lack of independent ground-truth labels limit direct comparison. Scores from different feature spaces are not directly comparable in magnitude.

[Fresh raw recording](recordings/imu_20261130_001132_irregular_motion_v2.csv) · [V2 detector](detect_irregular_motion_v2.py) · [V2 scores](analysis/v2_detection_scores.csv) · [V1 comparison scores](recordings/imu_20261130_001132_irregular_motion_v2_v1_scores.csv)

**V1 on the fresh recording:**

![V1 comparison](recordings/imu_20261130_001132_irregular_motion_v2_v1_detection.png)

**V2 on the same recording:**

![V2 comparison](analysis/v2_detection.png)

## 4. Acquisition reliability and limitations

- A failed recording exhibited an apparent timestamp span exceeding 2,000 seconds despite a 30-second host recording target. Power cycling the Arduino before subsequent recordings appeared to mitigate the issue. Stale buffered data is a hypothesis, not a confirmed root cause. The failed recording is preserved in [debugging/](recordings/debugging/).
- Device-time spans of approximately 31.5 seconds were reported for several 30-second host recordings. Host/device timing and buffering require investigation; median-interval sampling estimates do not establish end-to-end timing accuracy.
- Stationary gyroscope spikes remain unexplained. Sensor bias, calibration, and data-read integrity require further testing.
- The prototype is wired and bench-tested. No ankle-mounted human gait data, wireless acquisition, clinical validation, or integration of these recordings with the existing ML models was demonstrated in this session.
- Manual movement varies in amplitude, orientation, and timing. There are no independently synchronized ground-truth motion labels. The detectors are exploratory statistical methods, not clinically validated classifiers.
- Reference thresholds were fitted and evaluated descriptively on overlapping reference windows. A 99th-percentile threshold does not guarantee a 1% false-positive rate on unseen data.
- V2 uses longer windows, which blur event boundaries, and may skip complete pauses. Further held-out normal and abnormal trials are needed.

## 5. Reproduction

From the repository root, install the Python dependencies (`python3 -m pip install pyserial numpy pandas matplotlib`). Upload the firmware in `hardware/firmware/`, configure the appropriate serial port in `collect_imu.py`, and close Arduino IDE's serial monitor/plotter before acquisition.

```bash
python3 hardware/collect_imu.py
python3 hardware/visualize_imu.py
python3 hardware/analyze_noise.py
python3 hardware/analyze_repeatability.py
python3 hardware/detect_irregular_motion.py
python3 hardware/detect_irregular_motion_v2.py
```

The visualization script selects the newest top-level CSV by modification time; `analyze_imu.py` also selects the newest CSV and should be pointed explicitly at the rhythmic-motion recording to reproduce Experiment 003. The noise, repeatability, and detection scripts select recordings by descriptive suffix. To reproduce the V1 comparison, temporarily select `*_irregular_motion_v2.csv` in the V1 script, then restore its original pattern. Its generated comparison outputs were renamed to identify V1 explicitly. Future work should add explicit input paths and detector-specific output directories to avoid accidental selection or overwriting of results.

## 6. Next steps

1. Fix timestamp discontinuities and add acquisition integrity checks, sequence numbers, and explicit recording boundaries.
2. Investigate stationary gyroscope spikes and characterize noise across repeated orientations and sessions.
3. Improve reproducibility with explicit experiment identifiers, configuration parameters, and independently timed motion labels.
4. Evaluate V1 and V2 on additional held-out recordings, including ordinary amplitude variation and deliberately disrupted rhythms; use comparable evaluation intervals and event-level metrics.
5. Develop secure portable mounting, battery power, and wireless acquisition before collecting actual walking data.
6. Investigate integration with the existing GaitTrace feature extraction and personalized gait anomaly research, accounting for sensor placement, sampling rate, and domain shift.

## 7. Session summary

This session established a working physical IMU acquisition pipeline and seven exploratory experiments. The prototype captured stationary, rotational, and repetitive motion; supported FFT-based frequency estimation; exposed acquisition and sensor reliability issues; and enabled comparison of two statistical motion anomaly detectors on independently collected bench-test data. These results establish a foundation for future wearable gait research, not evidence of detecting medical gait abnormalities.
