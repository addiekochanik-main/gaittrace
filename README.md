# GaitTrace

### Personalized AI-Powered Wearable Gait Monitoring

[**Interactive Research Demo**](https://addiekochanik-main.github.io/gaittrace/) · [**Hardware Experiments**](hardware/EXPERIMENTS.md) · [**Embedded Firmware**](hardware/firmware/)

GaitTrace is an independent machine learning and embedded systems research project developing a wearable device that learns an individual's walking patterns and identifies meaningful changes in their movement over time.

Inspired by my mom's experience with multiple sclerosis (MS), I started GaitTrace to investigate how personalized movement monitoring could help identify changes in gait.

The project combines embedded systems, wireless communication, sensor calibration, signal processing, and personalized machine learning.

## Current Prototype

GaitTrace has evolved from a software-based research project into a wired motion-sensing prototype and, most recently, a compact wireless six-axis IMU system.

\<p align="center">
&#x20; \<img src="hardware/media/v1/05_assembled_prototype.png" width="45%" alt="GaitTrace V1 wired prototype">
&#x20; \<img src="hardware/media/v2/01_initial_hardware_components.png" width="45%" alt="GaitTrace V2 hardware">
\</p>

\<p align="center">
&#x20; \<em>V1 breadboard prototype → V2 compact wireless hardware\</em>
\</p>

### Key Results

| Achievement                                                  |           Result |
| ------------------------------------------------------------ | ---------------: |
| V1 wired acquisition rate                                    |       \~41.67 Hz |
| V2 wireless acquisition rate                                 |   16.34–16.38 Hz |
| Observed sequence loss across two stationary wireless trials |            0.00% |
| Gyroscope bias correction on held-out recordings             | 97.39% reduction |
| Calibration validation after power cycle                     | 96.94% reduction |
| Wireless calibration validation                              | 96.35% reduction |
| Slow vs. fast rhythmic motion frequency                      | 2.18× difference |

The current focus is developing a battery-powered, ankle-mounted wearable and collecting independent human walking data.

---

## Hardware V2 — Wireless Wearable Development

**December 6, 2026 | SideQuest Sunday Milestone**

V2 replaces the breadboard-based architecture with a compact Seeed Studio XIAO nRF52840 Sense featuring an onboard six-axis IMU and Bluetooth Low Energy.

### Hardware & Firmware

- Seeed Studio XIAO nRF52840 Sense
- Onboard LSM6DS3 six-axis IMU
- Bluetooth Low Energy using Nordic UART Service
- Arduino C++ firmware
- Python wireless acquisition using Bleak
- Planned rechargeable battery, protective enclosure, and ankle attachment

\<p align="center">
&#x20; \<img src="hardware/media/v2/02_initial_firmware_test.png" width="30%" alt="Initial firmware testing">
&#x20; \<img src="hardware/media/v2/03_v2_accelerometer_test.png" width="30%" alt="Accelerometer testing">
&#x20; \<img src="hardware/media/v2/04_v2_gyroscope_test.png" width="30%" alt="Gyroscope testing">
\</p>

### Sensor Characterization & Calibration

Five controlled stationary recordings were collected to characterize the onboard IMU. The accelerometer consistently measured approximately 1.03 g, while the gyroscope exhibited persistent stationary offsets.

Using 4,039 samples from three floor recordings, I calculated axis-specific gyroscope offsets and evaluated their effectiveness on separate recordings.



The original calibration parameters were subsequently evaluated after restarting the device and transitioning to wireless acquisition, without recalculating the offsets.

| Evaluation              | Samples |    Before |     After |  Reduction |
| ----------------------- | ------: | --------: | --------: | ---------: |
| Held-out USB recordings |   2,693 | 4.0554°/s | 0.1058°/s | **97.39%** |
| After power cycle       |   1,346 | 4.0729°/s | 0.1248°/s | **96.94%** |
| Wireless recordings     |     981 | 4.0880°/s | 0.1493°/s | **96.35%** |



All three evaluations achieved greater than 96% reduction in stationary angular velocity magnitude using the same calibration parameters.

These results demonstrate stationary bias correction, not overall sensor accuracy.

[Calibration results](hardware/analysis/v2/calibration/) · [Power-cycle validation](hardware/analysis/v2/validation/) · [Wireless validation](hardware/analysis/v2/wireless_calibration/)

### Bluetooth & Wireless Data Acquisition

I established BLE advertising, device discovery, wireless connections, and counter-message transmission before integrating the onboard IMU.

An initial message formatting issue was addressed by consolidating each message into a single firmware write.

\<p align="center">   \<img src="hardware/media/v2/05_bluetooth_message_test.png" width="65%" alt="Bluetooth communication test"> \</p>

The integrated firmware transmits fixed-size, 20-byte binary packets containing:

- Device-generated sequence number and timestamp.
- Three-axis acceleration at 0.001 g encoding resolution.
- Three-axis angular velocity at 0.1°/s encoding resolution.

```text
Physical Movement
       ↓
Six-Axis IMU → nRF52840 Firmware
       ↓
20-Byte Binary Packets → Bluetooth LE
       ↓
Python Acquisition → CSV Recordings
       ↓
Calibration & Signal Processing
```

Firmware-generated sequence numbers enable detection of missing intermediate samples, duplicate sequences, and ordering problems.

Two stationary wireless recordings produced the following results:

| Metric                          |  Trial 1 |  Trial 2 |
| ------------------------------- | -------: | -------: |
| Valid samples                   |      491 |      490 |
| Effective received rate         | 16.38 Hz | 16.34 Hz |
| Median sample interval          |    60 ms |    60 ms |
| Invalid packets                 |        0 |        0 |
| Missing intermediate sequences  |        0 |        0 |
| Duplicate or backward sequences |        0 |        0 |

Wireless acquisition was successful, although the measured rate remains below the intended 50 Hz target. Requesting a shorter BLE connection interval did not improve performance, and the underlying bottleneck remains under investigation.

The device was USB-powered during testing, with sensor data transmitted exclusively through Bluetooth.

### Wireless Controlled Motion Testing

Two controlled motion experiments evaluated the wireless prototype's response to stationary periods, slow rotation, and faster rotation.



The second trial captured 489 samples, with a maximum angular velocity magnitude of 717.44°/s and maximum acceleration magnitude of 1.411 g.

Both recordings demonstrated distinguishable motion phases and a return to stationary conditions.

[Wireless firmware](hardware/firmware/gaittrace_v2_wireless_imu/) · [Acquisition script](hardware/collect_ble_imu_v2.py) · [V2 recordings](hardware/recordings/v2/)

---

## Hardware V1 — Physical Motion-Sensing Prototype

**November 29, 2026 | SideQuest Sunday Milestone**

To move beyond publicly available datasets, I assembled an independent physical sensing prototype using an Arduino Nano ESP32, Arduino Modulino Movement IMU, solderless breadboard, and I2C connections.

\<p align="center">   \<img src="hardware/media/v1/01_hardware_components.png" width="30%" alt="Hardware components">   \<img src="hardware/media/v1/03_breadboard_setup.png" width="30%" alt="Breadboard assembly">   \<img src="hardware/media/v1/04_imu_connection.png" width="30%" alt="IMU integration"> \</p>

I developed embedded firmware and a Python acquisition pipeline to record, visualize, and analyze timestamped six-axis motion measurements over USB serial.

### Initial Hardware Experiments

| Experiment                        | Result                                                                      |
| --------------------------------- | --------------------------------------------------------------------------- |
| Initial acquisition               | Successfully recorded 1,319 IMU samples.                                    |
| Controlled motion                 | Captured stationary, rotational, and repetitive movement.                   |
| Frequency estimation              | Distinguished 0.86 Hz and 1.88 Hz motion frequencies.                       |
| Stationary noise                  | Identified isolated gyroscope outliers reaching approximately ±15.6°/s.     |
| Repeatability                     | Three trials produced dominant frequencies near the intended 0.5 Hz target. |
| Intensity-based anomaly detection | Detected deliberate disruptions but frequently flagged ordinary movement.   |
| Rhythm-based anomaly detection    | Concentrated anomaly flags more closely around deliberate disruptions.      |

### Frequency Analysis & Repeatability

Using a Fast Fourier Transform (FFT), the prototype distinguished slow and fast rhythmic movement, measuring a **2.18× difference in dominant frequency**.



Three subsequent metronome-guided trials produced a mean estimated frequency of 0.5003 Hz against an intended target of 0.5 Hz.

These results demonstrate preliminary repeatability at the available FFT resolution, rather than independently validated measurement accuracy.

### Physical Motion Anomaly Detection

I developed two statistical detectors using independently collected sensor recordings.

The initial detector relied on movement intensity and variability. Its sensitivity to ordinary movement changes motivated a second detector focused on rhythmic consistency using dominant frequency deviation, autocorrelation, spectral entropy, and off-rhythm spectral energy.



| Metric                                         | Intensity-based | Rhythm-based |
| ---------------------------------------------- | --------------: | -----------: |
| Overall flagging rate                          |          45.00% |       43.48% |
| Flags during selected ordinary-motion interval |           15/24 |         0/24 |

Both detectors responded to the deliberate disruption, while the rhythm-based approach showed cleaner separation in this particular recording.

These experiments remain exploratory. Different window lengths and the absence of independently verified movement labels limit direct performance comparisons.

[V1 recordings](hardware/recordings/v1/) · [Full experimental methods and results](hardware/EXPERIMENTS.md)

---

## Foundational Machine Learning Research

Before developing the physical hardware, I investigated personalized, population-based, and hybrid gait anomaly detection using walking recordings from 21 participants in the [UCI Human Activity Recognition dataset](https://archive.ics.uci.edu/dataset/240/human+activity+recognition+using+smartphones).

Three Isolation Forest approaches were evaluated:

- **Personalized:** Trained on individual walking patterns.
- **Population:** Trained on other participants' walking patterns.
- **Hybrid:** Combines normalized personalized and population anomaly scores.



| Simulated acceleration change | Personalized | Population |    Hybrid |
| ----------------------------- | -----------: | ---------: | --------: |
| 5%                            |        0.610 |      0.582 | **0.619** |
| 10%                           |        0.702 |      0.672 | **0.733** |
| 20%                           |        0.806 |      0.847 | **0.889** |
| 30%                           |        0.859 |      0.934 | **0.952** |
| 40%                           |        0.878 |      0.966 | **0.978** |
| 50%                           |        0.886 |      0.975 | **0.987** |

*Mean AUROC across 21 participants using artificially modified walking recordings.*

The hybrid model achieved the highest mean AUROC across all six tested levels of simulated acceleration change.

Additional investigations examined sensor ablation, sensor drift, false-alarm generalization, participant identification, and data leakage caused by overlapping windows.

This research provides the foundation for future integration with independently collected wearable data.

[**Interactive Research Demo**](https://addiekochanik-main.github.io/gaittrace/) · [**ML Experiments**](src/) · [**Research Results**](results/)

---

## Engineering Challenges & Limitations

GaitTrace is an exploratory research prototype, not a medical device.

- Wireless acquisition remains below the intended 50 Hz target.
- Earlier V1 recordings exhibited timestamp discontinuities and isolated gyroscope outliers.
- Gyroscope calibration has only been evaluated under stationary conditions.
- Long-term calibration stability and accelerometer calibration remain untested.
- Battery-powered operation and ankle-mounted sensing have not yet been validated.
- Physical experiments use manually generated motion, not actual human gait.
- The original ML research uses simulated signal changes rather than real neurological gait abnormalities.
- The physical sensing pipeline and personalized ML models are not yet integrated.

Raw measurements, experimental artifacts, and unsuccessful optimization attempts are preserved for reproducibility.

## Development Roadmap

- [x] Personalized, population-based, and hybrid ML research
- [x] Interactive research demonstration
- [x] Wired IMU prototype and independent data acquisition
- [x] Frequency analysis, repeatability, and statistical anomaly detection
- [x] Compact V2 hardware and onboard IMU integration
- [x] Gyroscope calibration and power-cycle validation
- [x] Bluetooth communication and binary wireless acquisition
- [x] Firmware-generated sequence tracking
- [x] Wireless motion testing and calibration validation
- [ ] Wireless sampling rate optimization
- [ ] Battery-powered ankle-mounted wearable
- [ ] Independent human walking data collection
- [ ] Integration with personalized ML models
- [ ] Longitudinal gait monitoring and false-alarm evaluation

---

## Tech Stack

**Embedded Systems:** Arduino C++, Nano ESP32, XIAO nRF52840 Sense, LSM6DS3, Modulino Movement, I2C, Adafruit Bluefruit

**Communication:** USB Serial, Bluetooth Low Energy, Nordic UART Service, PySerial, Bleak

**Machine Learning & Signal Processing:** Python, NumPy, pandas, scikit-learn, FFT, Isolation Forest

**Visualization & Deployment:** Matplotlib, Plotly, Streamlit, GitHub Pages

## Repository Structure

```text
gaittrace/
├── hardware/
│   ├── firmware/       # Embedded Arduino sketches
│   ├── recordings/     # V1 and V2 raw sensor datasets
│   ├── analysis/       # Detection and calibration results
│   ├── media/          # Hardware development photos
│   ├── EXPERIMENTS.md  # Detailed experimental log
│   └── *.py            # Acquisition and analysis scripts
├── src/                # Machine learning experiments
├── results/            # ML results and visualizations
├── index.html          # Interactive research demo
└── README.md
```

## Run Locally

```bash
git clone https://github.com/addiekochanik-main/gaittrace.git
cd gaittrace
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install pyserial bleak
```

### Wireless Hardware

Install the Seeed nRF52 non-mbed board package in Arduino IDE, select the XIAO nRF52840 Sense, and upload the [wireless IMU firmware](hardware/firmware/gaittrace_v2_wireless_imu/).

```bash
python hardware/scan_ble_v2.py
python hardware/collect_ble_imu_v2.py
```

### Reproduce Calibration Experiments

These scripts analyze existing recordings without requiring connected hardware.

```bash
python hardware/calibrate_imu_v2.py
python hardware/validate_calibration_v2.py
python hardware/validate_ble_calibration_v2.py
```

Additional experimental protocols, V1 hardware instructions, and reproduction details are available in [EXPERIMENTS.md](hardware/EXPERIMENTS.md).

## Dataset Acknowledgment

Anguita, D., Ghio, A., Oneto, L., Parra, X., and Reyes-Ortiz, J. L. *A Public Domain Dataset for Human Activity Recognition Using Smartphones.* ESANN, 2013.

## About

Built independently during **Horowitz Andreessen Academy SideQuest Sundays**.

GaitTrace combines machine learning research and physical hardware development to investigate personalized, continuous movement monitoring.
