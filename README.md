
# GaitTrace

### Personalized AI-Powered Wearable Gait Monitoring

[**Interactive Research Demo**](https://addiekochanik-main.github.io/gaittrace/) · [**Hardware Experiments**](hardware/EXPERIMENTS.md) · [**Embedded Firmware**](hardware/firmware/) · [**Hardware Development Gallery**](hardware/media/v2/wearable/)

GaitTrace is an independent machine learning and embedded systems research project developing a wearable system designed to learn an individual's walking patterns and investigate meaningful changes in movement over time.

Inspired by my mom's experience with multiple sclerosis (MS), I started GaitTrace to investigate how personalized movement monitoring could help identify subtle changes in gait.

The project combines embedded systems, wireless communication, sensor calibration, signal processing, wearable hardware design, and personalized machine learning.

---

## Current Prototype

<p align="center">
  <img src="hardware/media/v2/wearable/16_ankle_mounted.jpg" width="55%" alt="Completed GaitTrace V2 ankle-mounted wearable prototype">
</p>

<p align="center">
  <em>GaitTrace V2 — self-contained, battery-powered, ankle-mounted research prototype.</em>
</p>

GaitTrace has evolved from a machine learning research project into a wired physical motion-sensing prototype and, most recently, a compact battery-powered wearable capable of transmitting six-axis inertial measurements wirelessly over Bluetooth Low Energy.

The current prototype integrates:

- Seeed Studio XIAO nRF52840 Sense microcontroller with an onboard six-axis IMU.
- Rechargeable 3.7 V, 150 mAh lithium-polymer battery.
- Custom-soldered detachable battery harness.
- Bluetooth Low Energy motion data transmission.
- Protective ABS enclosure with a custom internal mounting platform.
- Electrical insulation and cable strain relief.
- Removable, adjustable ankle strap.
- Python-based acquisition, visualization, and signal processing pipeline.

### Key Results

| Achievement | Result |
|---|---:|
| V1 wired acquisition rate | ~41.67 Hz |
| V2 USB-powered wireless acquisition rate | 16.34–16.38 Hz |
| V2 battery-powered wireless acquisition rate | 16.39–16.69 Hz |
| Battery-powered validation samples | 991 |
| Missing intermediate sequences across battery-powered trials | 0 |
| Held-out stationary gyroscope bias correction | 97.39% reduction |
| Calibration validation after power cycle | 96.94% reduction |
| USB-powered wireless calibration validation | 96.35% reduction |
| Battery-powered stationary calibration validation | 94.56% reduction |
| Slow vs. fast rhythmic motion frequency | 2.18× difference |
| Hybrid ML model AUROC at 20% simulated perturbation | 0.889 |
| Hybrid ML model AUROC at 50% simulated perturbation | 0.987 |

The current focus is validating the assembled wearable, collecting independent human walking data, and integrating the physical sensing pipeline with personalized anomaly detection models.

GaitTrace remains an exploratory research prototype and is not a clinically validated medical device.

---

## Hardware V2 — Battery-Powered Wearable

**December 14, 2026 | SideQuest Sunday Milestone**

The latest development milestone transforms GaitTrace from a USB-powered wireless motion sensor into a self-contained wearable prototype.

This required electrical integration, soldering, battery harness fabrication, mechanical design, component mounting, electrical verification, and wireless testing after assembly.

<p align="center">
  <img src="hardware/media/v2/wearable/14_powered_wearable.jpg" width="90%" alt="Battery-powered GaitTrace wearable with enclosure open">
</p>

<p align="center">
  <em>Completed wearable assembly operating on battery power, with the enclosure open to reveal the internal electronics.</em>
</p>

### Battery Integration & Electrical Assembly

To eliminate dependence on USB power, I integrated an EEMB LP401730 lithium-polymer battery with the XIAO nRF52840 Sense.

| Component | Specification |
|---|---|
| Microcontroller | Seeed Studio XIAO nRF52840 Sense |
| Battery | EEMB LP401730 LiPo |
| Nominal battery voltage | 3.7 V |
| Measured battery voltage before integration | Approximately 3.8 V |
| Battery capacity | 150 mAh |
| Battery connector | Molex PicoBlade |
| Harness | Modified two-conductor 28 AWG extension cable |
| Electrical insulation | Polyimide tape |

<p align="center">
  <img src="hardware/media/v2/wearable/03_soldering_practice.jpg" width="43%" alt="Soldering practice on a dedicated PCB">
  <img src="hardware/media/v2/wearable/04_battery_components.jpg" width="43%" alt="XIAO microcontroller, battery and detachable connector">
</p>

<p align="center">
  <em>Left: Practicing wire attachment and soldering on a dedicated PCB. Right: Components selected for battery integration.</em>
</p>

Before modifying the microcontroller, I practiced soldering on a separate PCB to develop the precision required for the XIAO's small battery pads.

I modified a Molex PicoBlade extension cable to create a detachable battery harness, preserving the original battery connector and allowing the battery to be disconnected without desoldering the microcontroller.

The electrical assembly process included:

- Identifying the XIAO's positive and negative battery pads.
- Checking continuity and verifying the negative battery connection.
- Checking for low-resistance shorts before soldering.
- Preparing and stripping the connector wires.
- Mapping connector contacts using multimeter continuity measurements.
- Marking the positive conductor.
- Measuring battery voltage and verifying polarity.
- Tinning the wire ends and battery pads.
- Soldering the harness directly onto the microcontroller.
- Performing post-soldering continuity and short-circuit checks.

<p align="center">
  <img src="hardware/media/v2/wearable/07_harness_preparation.jpg" width="45%" alt="Modified Molex extension cable">
  <img src="hardware/media/v2/wearable/08_polarity_identification.jpg" width="45%" alt="Battery harness polarity identification">
</p>

<p align="center">
  <em>Preparing the detachable battery harness and identifying conductor polarity before soldering.</em>
</p>

<p align="center">
  <img src="hardware/media/v2/wearable/09_tinned_battery_pads.jpg" width="43%" alt="Tinned battery connection pads">
  <img src="hardware/media/v2/wearable/10_soldered_harness.jpg" width="43%" alt="Detachable battery harness soldered to the XIAO">
</p>

<p align="center">
  <em>Left: Preparing the microcontroller's battery pads. Right: Custom-soldered detachable battery harness.</em>
</p>

The completed harness passed the continuity checks, and no low-resistance short was detected between the battery connections.

The microcontroller subsequently powered on using the LiPo battery alone, without a USB connection.

<p align="center">
  <img src="hardware/media/v2/wearable/11_battery_powered_boot.jpg" width="45%" alt="First battery-powered XIAO boot with illuminated blue LED">
</p>

<p align="center">
  <em>First successful battery-powered operation of GaitTrace V2.</em>
</p>

### Mechanical Design & Enclosure

After establishing battery-powered operation, I designed an internal mounting arrangement using an off-the-shelf ABS electronics enclosure.

The enclosure needed to accommodate the battery, microcontroller, detachable connector, and wiring while minimizing independent component movement and protecting the soldered connections.

<p align="center">
  <img src="hardware/media/v2/wearable/12_enclosure_materials.jpg" width="75%" alt="Materials used to construct the wearable enclosure">
</p>

<p align="center">
  <em>Mechanical assembly materials, including ABS plastic, EVA foam, polyimide tape, adhesive, and the ankle attachment system.</em>
</p>

The enclosure's molded mounting posts initially prevented the battery and microcontroller from resting flat. I fabricated a raised ABS mounting platform to create a more uniform internal surface.

Additional mechanical design decisions included:

- Elevated EVA foam supports beneath the microcontroller to provide clearance for the soldered battery connections.
- Polyimide tape covering the battery solder joints.
- Foam cushioning beneath the battery.
- Separate mounting positions for the battery and microcontroller.
- Cable routing and strain relief to reduce mechanical loading on the solder joints.
- An accessible detachable battery connector.
- A removable hook-and-loop attachment between the enclosure and ankle strap.

<p align="center">
  <img src="hardware/media/v2/wearable/15_internal_assembly.jpg" width="85%" alt="Completed internal assembly of GaitTrace V2">
</p>

<p align="center">
  <em>Internal assembly showing the mounted battery, XIAO microcontroller, insulating platform, and detachable power connection.</em>
</p>

The final design packages the sensing electronics and battery into a single compact enclosure without requiring an external power cable.

### Ankle-Mounted Assembly

The enclosure was attached to an adjustable ankle strap using a removable hook-and-loop mounting system.

This configuration is intended to allow consistent placement on the lower leg during future gait experiments while keeping the electronics accessible for maintenance.

<p align="center">
  <img src="hardware/media/v2/wearable/13_strap_integration.jpg" width="90%" alt="GaitTrace enclosure integrated with an adjustable ankle strap">
</p>

<p align="center">
  <em>Wearable enclosure integrated with the removable ankle attachment system.</em>
</p>

An initial unpowered fit check demonstrated that the device could be mounted comfortably on the ankle. Its weight felt unobtrusive during this preliminary assessment, although the effect of the device on natural walking has not been quantitatively evaluated.

### Initial Battery-Powered Validation

Two short engineering validation recordings were collected to establish whether wireless sensing remained functional after battery integration and mechanical assembly.

| Metric | Battery-Powered Stationary | Enclosed Controlled Motion |
|---|---:|---:|
| Recorded samples | 500 | 491 |
| Recorded duration | 29.890 s | 29.889 s |
| Effective received rate | 16.69 Hz | 16.39 Hz |
| Missing intermediate sequences | 0 | 0 |
| Duplicate sequences | 0 | 0 |
| Backward sequences | 0 | 0 |
| Maximum sample interval | 90 ms | 91 ms |
| Mean acceleration magnitude | 1.0181 g | 1.0329 g |
| Peak acceleration magnitude | 1.0269 g | 6.3842 g |
| Peak angular velocity magnitude | 4.2450°/s | 622.3903°/s |

The stationary recording demonstrated stable inertial measurements while operating exclusively on battery power.

The enclosed controlled-motion recording captured manually generated movement followed by an abrupt placement of the device and a return to stationary conditions.

The large acceleration and angular velocity transient during the second recording is consistent with the observed abrupt placement of the enclosure.

<p align="center">
  <img src="hardware/recordings/v2/imu_v2_20261213_232910_ble_battery_stationary_trial_1.png" width="90%" alt="Battery-powered stationary IMU validation">
</p>

<p align="center">
  <em>Initial battery-powered stationary recording.</em>
</p>

<p align="center">
  <img src="hardware/recordings/v2/imu_v2_20261214_010832_ble_battery_enclosed_slow_motion_trial_1.png" width="90%" alt="Battery-powered enclosed controlled motion validation">
</p>

<p align="center">
  <em>Controlled motion recorded wirelessly after integrating the electronics into the wearable enclosure.</em>
</p>

The two recordings contain a combined 991 valid recorded samples with no observed intermediate sequence gaps.

Wireless acquisition rates remained comparable to the earlier USB-powered baseline.

Applying the previously calculated gyroscope calibration offsets to the new battery-powered stationary recording reduced mean angular velocity magnitude from 3.9833°/s to 0.2166°/s, a reduction of approximately **94.56%** without recalculating the offsets.

These preliminary tests demonstrate untethered sensing and wireless acquisition after hardware integration. They do not establish gait detection accuracy, long-term mechanical reliability, battery runtime, or charging safety.

Actual human walking experiments remain the next major development phase.

[**Complete Wearable Development Gallery**](hardware/media/v2/wearable/) · [**V2 Raw Recordings**](hardware/recordings/v2/) · [**Wireless Acquisition Script**](hardware/collect_ble_imu_v2.py)

---

## Hardware V2 — Wireless Sensing & Calibration

V2 replaces the breadboard-based architecture with a compact Seeed Studio XIAO nRF52840 Sense featuring an onboard six-axis IMU and Bluetooth Low Energy.

### Hardware & Firmware

- Seeed Studio XIAO nRF52840 Sense.
- Onboard LSM6DS3 six-axis IMU.
- Bluetooth Low Energy using Nordic UART Service.
- Arduino C++ firmware.
- Python wireless acquisition using Bleak.

<p align="center">
  <img src="hardware/media/v2/01_initial_hardware.png" width="30%" alt="Initial V2 hardware">
  <img src="hardware/media/v2/02_initial_firmware_test.png" width="30%" alt="Initial firmware testing">
  <img src="hardware/media/v2/03_v2_accelerometer_test.png" width="30%" alt="Accelerometer testing">
</p>

<p align="center">
  <em>Initial V2 hardware development and embedded sensor testing.</em>
</p>

### Sensor Characterization & Calibration

Five controlled stationary recordings were collected to characterize the onboard IMU. The accelerometer consistently measured approximately 1.03 g, while the gyroscope exhibited persistent stationary offsets.

Using 4,039 samples from three floor recordings, I calculated axis-specific gyroscope offsets and evaluated their effectiveness on separate recordings.

The original calibration parameters were subsequently evaluated after restarting the device, transitioning to wireless acquisition, and integrating battery power, without recalculating the offsets.

| Evaluation | Samples | Before | After | Reduction |
|---|---:|---:|---:|---:|
| Held-out USB recordings | 2,693 | 4.0554°/s | 0.1058°/s | **97.39%** |
| After power cycle | 1,346 | 4.0729°/s | 0.1248°/s | **96.94%** |
| USB-powered wireless recordings | 981 | 4.0880°/s | 0.1493°/s | **96.35%** |
| Battery-powered stationary recording | 500 | 3.9833°/s | 0.2166°/s | **94.56%** |

The same calibration parameters substantially reduced stationary angular velocity magnitude across all four evaluations.

These results demonstrate stationary gyroscope bias correction, not overall sensor accuracy or validated dynamic rotational accuracy.

<p align="center">
  <img src="hardware/media/v2/04_v2_gyroscope_test.png" width="65%" alt="Initial gyroscope characterization">
</p>

[Calibration results](hardware/analysis/v2/calibration/) · [Power-cycle validation](hardware/analysis/v2/validation/) · [Wireless validation](hardware/analysis/v2/wireless_calibration/)

### Bluetooth & Wireless Data Acquisition

I established BLE advertising, device discovery, wireless connections, and counter-message transmission before integrating the onboard IMU.

An initial message formatting issue was addressed by consolidating each message into a single firmware write.

<p align="center">
  <img src="hardware/media/v2/05_bluetooth_message_test.png" width="65%" alt="Bluetooth communication test">
</p>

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
       ↓
Future Personalized Anomaly Detection
```

Firmware-generated sequence numbers enable detection of missing intermediate samples, duplicate sequences, and ordering problems.

Two initial stationary wireless recordings produced the following results:

| Metric | Trial 1 | Trial 2 |
|---|---:|---:|
| Valid samples | 491 | 490 |
| Effective received rate | 16.38 Hz | 16.34 Hz |
| Median sample interval | 60 ms | 60 ms |
| Invalid packets | 0 | 0 |
| Missing intermediate sequences | 0 | 0 |
| Duplicate or backward sequences | 0 | 0 |

Wireless acquisition was successful, although the measured rate remains below the intended 50 Hz target.

Requesting a shorter BLE connection interval did not improve performance, and the underlying bottleneck remains under investigation.

The device was USB-powered during these initial tests, with sensor data transmitted exclusively through Bluetooth. Subsequent battery integration eliminated the USB power connection.

### Wireless Controlled Motion Testing

Two initial controlled motion experiments evaluated the wireless prototype's response to stationary periods, slow rotation, and faster rotation.

The second trial captured 489 samples, with a maximum angular velocity magnitude of 717.44°/s and maximum acceleration magnitude of 1.411 g.

Both recordings demonstrated distinguishable motion phases and a return to stationary conditions.

[Wireless firmware](hardware/firmware/gaittrace_v2_wireless_imu/) · [Acquisition script](hardware/collect_ble_imu_v2.py) · [V2 recordings](hardware/recordings/v2/)

---

## Hardware V1 — Physical Motion-Sensing Prototype

To move beyond publicly available datasets, I assembled an independent physical sensing prototype using an Arduino Nano ESP32, Arduino Modulino Movement IMU, solderless breadboard, and I2C connections.

<p align="center">
  <img src="hardware/media/v1/01_hardware_components.png" width="30%" alt="Hardware components">
  <img src="hardware/media/v1/03_breadboard_setup.png" width="30%" alt="Breadboard assembly">
  <img src="hardware/media/v1/04_imu_connection.png" width="30%" alt="IMU integration">
</p>

<p align="center">
  <em>Hardware selection, breadboard assembly, and IMU integration.</em>
</p>

I developed embedded firmware and a Python acquisition pipeline to record, visualize, and analyze timestamped six-axis motion measurements over USB serial.

<p align="center">
  <img src="hardware/media/v1/05_assembled_prototype.png" width="65%" alt="Completed GaitTrace V1 wired hardware prototype">
</p>

<p align="center">
  <em>Completed V1 wired motion-sensing prototype.</em>
</p>

### Initial Hardware Experiments

| Experiment | Result |
|---|---|
| Initial acquisition | Successfully recorded 1,319 IMU samples. |
| Controlled motion | Captured stationary, rotational, and repetitive movement. |
| Frequency estimation | Distinguished 0.86 Hz and 1.88 Hz motion frequencies. |
| Stationary noise | Identified isolated gyroscope outliers reaching approximately ±15.6°/s. |
| Repeatability | Three trials produced dominant frequencies near the intended 0.5 Hz target. |
| Intensity-based anomaly detection | Detected deliberate disruptions but frequently flagged ordinary movement. |
| Rhythm-based anomaly detection | Concentrated anomaly flags more closely around deliberate disruptions. |

### Frequency Analysis & Repeatability

Using a Fast Fourier Transform (FFT), the prototype distinguished slow and fast rhythmic movement, measuring a **2.18× difference in dominant frequency**.

Three subsequent metronome-guided trials produced a mean estimated frequency of 0.5003 Hz against an intended target of 0.5 Hz.

These results demonstrate preliminary repeatability at the available FFT resolution, rather than independently validated measurement accuracy.

### Physical Motion Anomaly Detection

I developed two statistical detectors using independently collected sensor recordings.

The initial detector relied on movement intensity and variability. Its sensitivity to ordinary movement changes motivated a second detector focused on rhythmic consistency using dominant frequency deviation, autocorrelation, spectral entropy, and off-rhythm spectral energy.

| Metric | Intensity-based | Rhythm-based |
|---|---:|---:|
| Overall flagging rate | 45.00% | 43.48% |
| Flags during selected ordinary-motion interval | 15/24 | 0/24 |

Both detectors responded to the deliberate disruption, while the rhythm-based approach showed cleaner separation in this particular recording.

These experiments remain exploratory. Different window lengths and the absence of independently verified movement labels limit direct performance comparisons.

[V1 recordings](hardware/recordings/v1/) · [Full experimental methods and results](hardware/EXPERIMENTS.md)

---

## Foundational Machine Learning Research

Before developing the physical hardware, I investigated personalized, population-based, and hybrid gait anomaly detection using walking recordings from 21 participants in the [UCI Human Activity Recognition dataset](https://archive.ics.uci.edu/dataset/240/human+activity+recognition+using+smartphones).

Three Isolation Forest approaches were evaluated:

- **Personalized:** Trained on individual walking patterns.
- **Population:** Trained on other participants' walking patterns.
- **Hybrid:** Combines normalized personalized and population anomaly scores with equal weighting.

| Simulated acceleration change | Personalized | Population | Hybrid |
|---|---:|---:|---:|
| 5% | 0.610 | 0.582 | **0.619** |
| 10% | 0.702 | 0.672 | **0.733** |
| 20% | 0.806 | 0.847 | **0.889** |
| 30% | 0.859 | 0.934 | **0.952** |
| 40% | 0.878 | 0.966 | **0.978** |
| 50% | 0.886 | 0.975 | **0.987** |

*Mean AUROC across 21 participants using artificially modified walking recordings.*

The hybrid model achieved the highest mean AUROC across all six tested levels of simulated acceleration change.

Additional investigations examined:

- Sensor ablation.
- Sensor drift.
- False-alarm generalization.
- Participant identification.
- Data leakage caused by overlapping windows.

This research provides the foundation for future integration with independently collected wearable data.

The simulated signal changes used in these experiments are not equivalent to naturally occurring neurological gait abnormalities.

[**Interactive Research Demo**](https://addiekochanik-main.github.io/gaittrace/) · [**ML Experiments**](src/) · [**Research Results**](results/)

---

## Prototype Evolution

<table>
  <tr>
    <td align="center" width="33%">
      <img src="hardware/media/v1/05_assembled_prototype.png" width="100%" alt="V1 wired prototype">
      <br>
      <strong>V1</strong>
      <br>
      Wired motion sensing
    </td>
    <td align="center" width="33%">
      <img src="hardware/media/v2/01_initial_hardware.png" width="100%" alt="V2 initial wireless hardware">
      <br>
      <strong>V2</strong>
      <br>
      Compact wireless sensing
    </td>
    <td align="center" width="33%">
      <img src="hardware/media/v2/wearable/16_ankle_mounted.jpg" width="100%" alt="V2 ankle-mounted wearable">
      <br>
      <strong>V2 Wearable</strong>
      <br>
      Untethered ankle-mounted prototype
    </td>
  </tr>
</table>

GaitTrace has progressed from software-based anomaly detection research to independent sensor data collection, embedded firmware development, wireless communication, electrical integration, and wearable hardware assembly.

The next phase focuses on connecting these previously separate research and engineering components into a unified personalized gait-monitoring system.

---

## Engineering Challenges & Limitations

GaitTrace is an exploratory research prototype, not a medical device.

- Wireless acquisition remains below the intended 50 Hz target.
- Earlier V1 recordings exhibited timestamp discontinuities and isolated gyroscope outliers.
- Gyroscope calibration has only been evaluated under stationary conditions.
- Long-term calibration stability and accelerometer calibration remain untested.
- Battery-powered operation has been demonstrated in short bench tests, but operating duration and charging safety remain unvalidated.
- Mechanical durability and attachment reliability during extended movement remain untested.
- The ankle-mounted assembly has undergone an initial fit check, but powered walking experiments have not yet been conducted.
- Physical experiments use manually generated motion rather than actual human gait.
- The original ML research uses simulated signal changes rather than real neurological gait abnormalities.
- The physical sensing pipeline and personalized ML models are not yet integrated.
- No clinical sensitivity, specificity, or diagnostic performance has been established.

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
- [x] Custom detachable battery harness
- [x] Battery-powered wireless IMU acquisition
- [x] Protective enclosure and internal component mounting
- [x] Removable ankle-mounted wearable assembly
- [x] Initial enclosed controlled-motion validation
- [ ] Battery protection, charging, and runtime validation
- [ ] Mechanical reliability and powered-wear validation
- [ ] Wireless sampling rate optimization
- [ ] Independent human walking data collection
- [ ] Gait signal characterization and walking repeatability
- [ ] Controlled gait variation experiments
- [ ] Integration with personalized ML models
- [ ] Longitudinal gait monitoring and false-alarm evaluation

---

## Tech Stack

**Embedded Systems:** Arduino C++, Nano ESP32, XIAO nRF52840 Sense, LSM6DS3, Modulino Movement, I2C, Adafruit Bluefruit

**Communication:** USB Serial, Bluetooth Low Energy, Nordic UART Service, PySerial, Bleak

**Machine Learning & Signal Processing:** Python, NumPy, pandas, scikit-learn, FFT, Isolation Forest

**Wearable Hardware:** LiPo battery integration, soldering, multimeter verification, ABS enclosure fabrication, EVA foam mounting, electrical insulation, cable strain relief

**Visualization & Deployment:** Matplotlib, Plotly, Streamlit, GitHub Pages

## Repository Structure

```text
gaittrace/
├── hardware/
│   ├── firmware/       # Embedded Arduino sketches
│   ├── recordings/
│   │   ├── v1/          # Wired prototype recordings
│   │   └── v2/          # Wireless and battery-powered recordings
│   ├── analysis/       # Detection and calibration results
│   ├── media/
│   │   ├── v1/          # Original hardware photographs
│   │   └── v2/
│   │       └── wearable/ # Wearable development gallery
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

Discover the wireless prototype:

```bash
python hardware/scan_ble_v2.py
```

Collect a 30-second wireless IMU recording:

```bash
python hardware/collect_ble_imu_v2.py
```

The acquisition script records timestamped six-axis motion measurements, tracks device-generated sequence numbers, evaluates received sampling rate, and saves raw data as CSV files.

### Visualize IMU Recordings

The V2 visualization script accepts a CSV recording path and an optional descriptive title.

```bash
python hardware/visualize_imu_v2.py path/to/recording.csv --title "Experiment Name"
```

The script generates:

- Three-axis acceleration.
- Three-axis angular velocity.
- Acceleration magnitude.
- Angular velocity magnitude.
- Descriptive statistics for each recorded axis and magnitude.

Graphs are automatically saved alongside their corresponding CSV recordings.

### Reproduce Calibration Experiments

These scripts analyze existing recordings without requiring connected hardware.

```bash
python hardware/calibrate_imu_v2.py
python hardware/validate_calibration_v2.py
python hardware/validate_ble_calibration_v2.py
```

Additional experimental protocols, V1 hardware instructions, and reproduction details are available in [EXPERIMENTS.md](hardware/EXPERIMENTS.md).

## Dataset Acknowledgment

Anguita, D., Ghio, A., Oneto, L., Parra, X., and Reyes-Ortiz, J. L. **A Public Domain Dataset for Human Activity Recognition Using Smartphones.** ESANN, 2013.

## About

Built independently during **Horowitz Andreessen Academy SideQuest Sundays**.

GaitTrace combines machine learning research and physical hardware development to investigate personalized, continuous movement monitoring.

The long-term goal is to explore whether individualized wearable sensing can identify subtle changes in walking patterns that might otherwise go unnoticed.
