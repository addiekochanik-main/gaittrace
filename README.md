
# GaitTrace
### Personalized AI-Powered Gait Monitoring

**[Interactive Website](https://addiekochanik-main.github.io/gaittrace/)** · **[Hardware Experiments](hardware/EXPERIMENTS.md)**

GaitTrace is an independent machine learning and embedded systems research project working toward a wearable device that learns an individual's walking patterns and identifies meaningful changes in their movement over time.

Inspired by my mom's experience with multiple sclerosis (MS), I started GaitTrace to investigate how personalized movement monitoring could help identify changes in gait.

The project combines machine learning, embedded firmware, physical sensor data acquisition, and signal processing.

## Current Prototype

<p align="center">
  <img src="hardware/media/05_assembled_prototype.png" width="500" alt="GaitTrace physical prototype">
</p>

GaitTrace currently has a working wired motion-sensing prototype that captures six-axis IMU data at approximately 41.67 Hz, streams measurements to a computer, and performs statistical motion analysis.

The next major milestone is transitioning this prototype into a wireless, ankle-mounted wearable and integrating its data with the existing machine learning pipeline.

## Phase 1 — Machine Learning Research

The initial research investigated whether gait anomalies are better identified using personalized models, population-based models, or a combination of both.

Using the [UCI Human Activity Recognition dataset](https://archive.ics.uci.edu/dataset/240/human+activity+recognition+using+smartphones), I evaluated walking recordings from 21 participants.

Three approaches were developed:

- **Personalized:** Isolation Forest trained on an individual's walking patterns.
- **Population:** Isolation Forest trained on other participants' walking patterns.
- **Hybrid:** Combines personalized and population anomaly scores using normalized 50/50 weighting.

### Results

![Hybrid model comparison](results/adaptive_comparison.png)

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

### Additional Research Findings

- Personalized models were not consistently better than population-based models.
- Accelerometer and gyroscope contributions varied depending on the type of movement change.
- Gradual sensor drift was difficult to distinguish from normal movement.
- False-alarm thresholds did not consistently generalize to held-out recordings.
- Overlapping data windows inflated apparent participant-identification accuracy.

<p align="center">
  <img src="results/participant_comparison.png" width="48%" alt="Participant model comparison">
  <img src="results/sensor_sabotage.png" width="48%" alt="Sensor fault analysis">
</p>

![Window overlap investigation](results/fingerprint_leakage.png)

## Phase 2 — Physical Hardware & Motion Analysis

To move beyond publicly available datasets, I assembled a physical sensing prototype and developed an independent data acquisition and analysis pipeline.

### Hardware

- Arduino Nano ESP32
- Arduino Modulino Movement IMU
- Breadboard and I2C connections
- USB-C power and serial communication


<p align="center">
  <img src="hardware/media/01_hardware_components.png" height="180" alt="Hardware components">
  <img src="hardware/media/02_microcontroller_test.png" height="180" alt="Microcontroller testing">
  <img src="hardware/media/03_breadboard_setup.png" height="180" alt="Breadboard setup">
</p>

<p align="center">
  <img src="hardware/media/04_imu_connection.png" height="220" alt="IMU connection">
  <img src="hardware/media/05_assembled_prototype.png" height="220" alt="Assembled prototype">
</p>

<p align="center">
  <em>Hardware development from initial components to assembled prototype.</em>
</p>


### Data Acquisition Pipeline

```text
Physical Movement
    ↓
Six-Axis IMU
    ↓
Arduino ESP32 Firmware
    ↓
USB Serial Communication
    ↓
Python Data Acquisition
    ↓
Signal Processing & Anomaly Detection
```

The embedded firmware collects timestamped three-axis acceleration and three-axis angular velocity measurements. Python scripts record the measurements, export CSV datasets, visualize signals, and perform statistical analysis.

### Hardware Experiments

| Experiment | Result |
|---|---|
| Initial hardware test | Successfully recorded 1,319 IMU samples. |
| Controlled motion | Captured stationary, rotational, and repetitive movement. |
| Frequency estimation | Distinguished 0.86 Hz and 1.88 Hz movement frequencies. |
| Stationary noise | Identified isolated gyroscope outliers reaching approximately ±15.6°/s. |
| Repeatability | Three trials produced dominant frequency estimates near the intended 0.5 Hz target. |
| Anomaly detection V1 | Detected deliberate disruptions but frequently flagged ordinary movement. |
| Anomaly detection V2 | Concentrated anomaly flags more closely around deliberate rhythm disruptions. |

### Movement Frequency Analysis

Using a Fast Fourier Transform (FFT), the prototype distinguished slow and fast rhythmic movement, measuring a **2.18× difference in dominant frequency**.

![Rhythmic motion experiment](hardware/recordings/imu_20261129_233446_rhythmic_motion.png)

Three subsequent metronome-guided trials produced a mean estimated frequency of 0.5003 Hz against an intended target of 0.5 Hz.

These results demonstrate preliminary repeatability at the available FFT resolution, rather than independently validated measurement accuracy.

### Physical Motion Anomaly Detection

The initial statistical detector relied on movement intensity and variability. Its sensitivity to ordinary movement changes motivated a second detector focused on rhythmic consistency.

V2 incorporates normalized gyroscope signals, autocorrelation, spectral entropy, dominant frequency deviation, and off-rhythm spectral energy.

![Rhythm-based anomaly detection](hardware/analysis/v2_detection.png)

When evaluated on the same subsequent recording, V2 produced fewer flags during ordinary rhythmic movement before the deliberate disruption.

Both detectors remain exploratory. Differences in analysis window lengths and the absence of independently verified movement labels limit direct performance comparisons.

**[Full Experimental Methods, Results & Limitations](hardware/EXPERIMENTS.md)**

[Embedded Firmware](hardware/firmware/) · [Sensor Recordings](hardware/recordings/) · [Analysis Results](hardware/analysis/) · [Development Photos](hardware/media/)

## Tech Stack

**Machine Learning & Signal Processing:** Python, NumPy, pandas, scikit-learn, FFT, Isolation Forest

**Embedded Systems:** Arduino Nano ESP32, Modulino Movement IMU, C++, I2C, USB Serial, PySerial

**Visualization & Deployment:** Matplotlib, Plotly, Streamlit, GitHub Pages

## Repository Structure

```text
gaittrace/
├── hardware/
│   ├── firmware/       # Arduino sketches
│   ├── recordings/     # Original IMU datasets
│   ├── analysis/       # Anomaly detection results
│   ├── media/          # Hardware development photos
│   ├── EXPERIMENTS.md  # Hardware research documentation
│   └── *.py            # Acquisition and analysis scripts
├── src/                # Machine learning experiments
├── results/            # ML results and visualizations
├── data/               # Public dataset
└── README.md
```

## Run Locally

```bash
git clone https://github.com/addiekochanik-main/gaittrace.git
cd gaittrace
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install pyserial
```

### Machine Learning

Download the [UCI HAR dataset](https://archive.ics.uci.edu/dataset/240/human+activity+recognition+using+smartphones) and extract it into `data/UCI HAR Dataset/`.

```bash
python src/adaptive_model.py
python src/statistical_analysis.py
python src/sensor_ablation.py
python src/sensor_sabotage.py
python src/false_alarm_study.py
python src/fingerprint_study.py
python src/fingerprint_leakage_test.py
```

### Hardware

Install the Arduino Nano ESP32 board package and Arduino Modulino library in Arduino IDE. Select GPIO-based pin numbering and upload the IMU firmware from `hardware/firmware/`.

Configure the serial port in `hardware/collect_imu.py` for your connected device.

```bash
python hardware/collect_imu.py
python hardware/visualize_imu.py
```

Analyze existing recordings without connecting the hardware:

```bash
python hardware/analyze_noise.py
python hardware/analyze_repeatability.py
python hardware/detect_irregular_motion.py
python hardware/detect_irregular_motion_v2.py
```

Additional instructions and experimental protocols are available in [EXPERIMENTS.md](hardware/EXPERIMENTS.md).

## Limitations

GaitTrace is a research prototype, not a medical device.

- Public-dataset experiments evaluate simulated signal changes rather than real neurological gait abnormalities.
- Physical hardware experiments currently use manually generated motion, not human walking.
- The physical prototype and original hybrid ML pipeline are not yet integrated.
- Timestamp discontinuities and stationary gyroscope outliers require further investigation.
- Clinical accuracy and real-world gait anomaly detection have not been established.

## Phase 3 — Wearable Development

- [ ] Improve sensor reliability and timestamp integrity.
- [ ] Implement Bluetooth-based wireless data transmission.
- [ ] Develop a compact, battery-powered ankle-mounted prototype.
- [ ] Collect independent human walking recordings.
- [ ] Integrate physical sensor data with the hybrid ML pipeline.
- [ ] Develop adaptive personalized movement baselines.
- [ ] Evaluate longitudinal gait monitoring and false alarms.

## Dataset Acknowledgment

Anguita, D., Ghio, A., Oneto, L., Parra, X., and Reyes-Ortiz, J. L. *A Public Domain Dataset for Human Activity Recognition Using Smartphones.* ESANN, 2013.

## About

Built independently during **Horowitz Andreessen Academy SideQuest Sundays**.

GaitTrace combines machine learning research and physical hardware development to investigate personalized, continuous movement monitoring.
