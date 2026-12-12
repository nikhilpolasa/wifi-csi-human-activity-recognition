# Wi-Fi CSI-Based Human Activity Recognition

**Contactless and Camera-Free Indoor Activity Sensing Using ESP32-C6**

![ESP32-C6](https://img.shields.io/badge/hardware-ESP32--C6-334155) ![Python 3.11](https://img.shields.io/badge/Python-3.11-2563EB) ![Local SSE dashboard](https://img.shields.io/badge/dashboard-local%20SSE-059669)

## Performance at a glance

| Metric | Observed result |
| --- | --- |
| Guided hardware test accuracy | **98.52%** (133 of 135 raw prediction windows) |
| CSI reception rate | **Approximately 98.7 packets/s** (2,961 valid packets over 30 s in a separate check) |
| Supported activities | **3** ` EMPTY, SITTING, WALKING |

Accuracy was measured in one calibrated indoor setup with overlapping prediction windows. [Experimental results](#experimental-results) ` [Hardware setup and reception check](#hardware-and-experimental-setup)

**Contents** ` [Overview](#project-overview) ` [Hardware demo](#project-demonstration) ` [Architecture](#system-architecture) ` [Hardware setup](#hardware-and-experimental-setup) ` [Software-only demo](#software-only-dashboard-demo) ` [Installation](#installation-and-execution) ` [Testing](#testing-and-reproducibility) ` [Results](#experimental-results) ` [Limitations](#limitations) ` [Contributors](#contributors) ` [Licensing](#licensing)

## Project overview

A pair of ESP32-C6 boards turns a Wi-Fi link into a room sensor. The transmitter sends ESP-NOW probes and the receiver records the channel response. A person sitting or walking changes the propagation paths and the measured amplitude across CSI bins. A laptop learns the local signal baseline and classifies the sensing region as **EMPTY**, **SITTING**, or **WALKING**.

### Key features

- Contactless sensing without cameras or wearable devices.
- Direct ESP-NOW over a fixed 2.4 GHz channel, without an access point.
- Site-specific calibration and statistical features from CSI amplitude.
- Two-stage Logistic Regression with temporal stabilization.
- A real-time browser dashboard fed by the same finalized prediction as the terminal.
- Local serial, inference, and browser communication. Internet access is useful for initial installation.

## Project demonstration

[**Watch the ESP32-C6 project demonstration ↗**](https://drive.google.com/file/d/1FRFqHYH9YHDR1WFu1VTMvzl9k9D0UyYK/view`usp=drivesdk)

![Three aligned ESP32-C6 CSI heatmaps for empty, sitting and walking calibration captures](docs/figures/csi-amplitude-heatmaps.png)

*Measured calibration CSI. Every panel shows seconds 5–25 with the same amplitude scale. Each column is a 250 ms median.*

## System architecture

```mermaid
flowchart TD
    TX["ESP32-C6 transmitter"] --> RF["ESP-NOW probes over a Wi-Fi link"]
    RF --> PATH["Indoor propagation changes with human activity"]
    PATH --> RX["ESP32-C6 receiver"]
    RX --> CSI["Legacy L-LTF CSI acquisition"]
    CSI --> USB["USB serial · CSI_DATA rows"]
    USB --> PRE["Python parsing and preprocessing"]
    PRE --> WIN["Active CSI bins and window features"]
    WIN --> CAL["Calibration · fit two classifiers and check holdout recall"]
    CAL --> MODEL["Live inference · hierarchical Logistic Regression"]
    WIN --> MODEL
    MODEL --> STABLE["Prediction stabilization"]
    STABLE --> TERM["Terminal output"]
    STABLE --> SSE["Local SSE publisher"]
    SSE --> WEB["Browser dashboard"]
```

## Hardware and experimental setup

Two ESP32-C6 boards with onboard PCB antennas face a fixed indoor sensing region with a clear line of sight. The TX can run from a USB power bank and the RX uses a data-capable cable to the laptop's native USB Serial/JTAG CDC connector. In the documented acquisition check the boards were approximately **2 m** apart. Keep the boards, antenna orientation, operator position, and chair fixed. Place the sitting and walking activity between the boards and have the participant wait outside this region for EMPTY.

| Parameter | Configuration or measurement |
| --- | --- |
| Wireless link | Direct unencrypted ESP-NOW unicast |
| Frequency and channel | 2.4 GHz band, channel 6 (2.437 GHz center) |
| Bandwidth and PHY | 20 MHz, fixed IEEE 802.11g OFDM at 6 Mb/s |
| Probe payload | 32 bytes |
| TX interval | 10 ms target (100 probes/s); busy intervals can be skipped |
| Measured acquisition | 2,961 valid CSI packets in 30 s, about 98.7 packets/s, in a separate reception check |
| Serial | Native USB CDC configured at 921600 baud, ASCII CSI rows |

## CSI data format and preprocessing

For bin $k$, the complex channel estimate is $H_k = I_k + jQ_k$ and its amplitude is $A_k = \sqrt{I_k^2 + Q_k^2}$. The RX checks for 128 signed CSI bytes, drops the first four bytes because the first word can be invalid, and reorders the remaining bytes into 62 real/imaginary pairs. Python calculates the amplitudes and applies $20\log_{10}(A_k + 10^{-3})$ for feature extraction.

The model learns its active-bin mask from the fitting portions of the two EMPTY blocks. The reported capture selected **53 of 62** bins. Each **2 s** window advances by a nominal **0.5 s** and requires at least **80 packets** plus arrival coverage. Per-bin median and relative median, temporal standard deviation, mean absolute packet-to-packet change, and 15 global summaries produce **227** presence inputs at 53 bins. [Data format and feature definitions](docs/technical-documentation.md#csi-and-features)

## Machine learning architecture

```mermaid
flowchart TD
    F["Window features"] --> P["StandardScaler → PCA → balanced Logistic Regression"]
    P --> O["Presence probability · EMPTY or OCCUPIED"]
    F --> A["Occupied activity features"]
    A --> L["StandardScaler → PCA → balanced Logistic Regression"]
    L --> C["Conditional probabilities · SITTING or WALKING"]
    O --> J["Combine presence and conditional probabilities"]
    C --> J
    J --> S["Median smoothing and state confirmation"]
    S --> R["Final activity · EMPTY, SITTING, or WALKING"]
```

Each stage uses full-solver PCA with up to 15 components and balanced Logistic Regression with `C=0.5`, `max_iter=5000`, and `random_state=42`. Training selects the occupied-stage inputs from a motion subset and the full amplitude feature vector. The reported session chose **113 motion inputs** and a **0.345** occupancy threshold. The calibration gate requires **80% recall per class** on the calibration tails. Live decisions use a five-window median, four successive presence confirmations for entry, five for exit, and three consistent occupied-activity decisions. [Probability equations and calibration details](docs/technical-documentation.md#model-training-and-live-decisions)

## Real-time IoT dashboard

The Python standard-library HTTP server serves HTML, CSS, and vanilla JavaScript on `127.0.0.1:8000`. The browser uses `EventSource` and receives finalized labels, confidence, and lifecycle updates over SSE. It reconnects on stream interruption and marks predictions stale after 2.5 s without a fresh event. The browser draws the result and runs no inference. SSE transport starts after a prediction is finalized. Recognition itself depends on the two-second window, arrival coverage, and stabilization. [Dashboard usage and software-only test](docs/dashboard.md)

## Software-only dashboard demo

Run from the repository root with Python 3.11. The demo uses the Python standard library and requires no ESP32 boards, serial connection, recordings, or model. Activity labels and confidence scores come from a scripted test sequence.

```powershell
python -m dashboard.demo_dashboard
```

Open [the software-only demo](http://127.0.0.1:8001/) in your browser. Press Ctrl+C in the terminal to stop it. [Dashboard guide](docs/dashboard.md)

## Installation and execution

Use **Windows PowerShell** and Python **3.11**. Software verification used **Python 3.11.5**. If you downloaded the ZIP, open the extracted directory and start at the virtual environment command.

```powershell
git clone https://github.com/nikhilpolasa/wifi-csi-human-activity-recognition.git
Set-Location wifi-csi-human-activity-recognition
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

1. If the boards need firmware, install Arduino-ESP32 **3.3.12** (bundled ESP-IDF **5.5.5**) and build/upload each sketch separately with USB CDC On Boot enabled. Use the [hardware and firmware guide](docs/hardware.md) for board settings and upload commands. Boards already running the correct sketches can move to a different laptop with their existing firmware.
2. Power the TX and connect the RX native USB port to the laptop. Close other serial monitors and list ports, then identify RX by unplugging and reconnecting it.
3. Replace the example `COM5` below with the RX port. Follow terminal prompts for EMPTY before, SITTING, WALKING, and EMPTY after. The 160 seconds of active capture exclude preparation.
4. After calibration and training, the same process starts live recognition and streams finalized predictions. Open [the local dashboard](http://127.0.0.1:8000/) while the program is running. Stop with Ctrl+C.

```powershell
.\.venv\Scripts\python.exe -m serial.tools.list_ports -v
$rxPort = 'COM5'
.\.venv\Scripts\python.exe iota_csi_4class_har.py --port $rxPort --baud 921600 --recording recordings\room-baseline --dashboard
```

Run offline evaluation or reuse the same setup later by adding `--live`:

```powershell
.\.venv\Scripts\python.exe iota_csi_4class_har.py --evaluate recordings\room-baseline
.\.venv\Scripts\python.exe iota_csi_4class_har.py --evaluate recordings\room-baseline --live --port $rxPort --dashboard
```

The entry-point filename retains `4class` for compatibility. The supported CLI emits **EMPTY**, **SITTING**, and **WALKING**. Linux and macOS are untested.

## Testing and reproducibility

Run the dashboard tests from the repository root with Python 3.11. They exercise HTTP and SSE with local test events.

```powershell
python -m unittest -v dashboard.test_dashboard
```

After [installation](#installation-and-execution), verify the runtime dependencies and check the recognition CLI. To regenerate the hardware-test confusion matrix and class metrics from the committed aggregate results, install the figure dependencies and write the output to a separate directory.

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe iota_csi_4class_har.py --help
.\.venv\Scripts\python.exe -m pip install -r requirements-figures.txt
.\.venv\Scripts\python.exe -m scripts.plot_results --output .\build\reproduced-figures
```

The CSI figures and archived guided-test replay require project-held captures. A fresh guided test can be run with the ESP32 pair and a new calibration. [Test and replay instructions](docs/testing.md) ` [Figure methods and required inputs](docs/figures.md)

## Experimental results

In the archived **24 November 2026** guided hardware test, **133/135 raw windows** matched the activity prompts (**98.52% accuracy**, **98.39% macro F1**). A separate four-phase calibration captured **15,845 packets** across **160 s**. The guided sequence was EMPTY → SITTING → EMPTY → WALKING → EMPTY, with 15 seconds of capture per step. Test captures were held out of model fitting. Windows overlap and are correlated. These results describe the calibrated indoor setup.

![Guided hardware-test confusion matrix, with two EMPTY windows predicted as WALKING](docs/figures/hardware-confusion.png)

| Activity | Precision | Recall | F1 | Windows |
| --- | ---: | ---: | ---: | ---: |
| EMPTY | 100.00% | 97.53% | 98.75% | 81 |
| SITTING | 100.00% | 100.00% | 100.00% | 27 |
| WALKING | 93.10% | 100.00% | 96.43% | 27 |

[Aggregate source metrics](docs/guided-hardware-results.json) · [Figure methods and more figures](docs/figures.md) · [Verification and testing](docs/testing.md)

## Applications

Potential applications include occupancy-driven energy management, contactless sensing in classrooms, workspaces and libraries, indoor automation, and privacy-conscious assisted-living activity monitoring. These are prospective applications for the sensing approach.

## Limitations

- Each room layout and board placement needs its own calibration. Moving furniture, people outside the region, and radio interference can shift the signal.
- Evidence covers a line-of-sight indoor setup and the three labels above. Cross-room, cross-person, multi-person, and reflected-path performance are unverified.
- Window coverage and temporal confirmation add activity-change latency. A loss of CSI can delay or stop fresh labels.
- Calibration tail scores are used to select the presence threshold and activity features. Use a separate capture to evaluate performance.

## Contributors

Developed for the Internet of Things and Applications (IoTA) course by **Ajmeera Jaiveer Naik**, **Nikhil Polasa**, and **Sajja Venkata Naveen**.

## Research references

- Dwi Joko Suroso, Aisyah A. Susanto, Liyas F.R. Tarigan, and Nazrul Effendy. *EnSta-Fi: Ensemble Stacking-based Human Activity Recognition by Leveraging Channel State Information Amplitude in Wi-Fi Sensing*. Sensors and Materials 37(9), 3869–3879 (2025). [Publisher PDF and DOI 10.18494/SAM5740](https://sensors.myu-group.co.jp/sm_pdf/SM4158.pdf)
- Tolga Nizamoğlu and Ozgun Pınarer. *Low-Cost Wi-Fi CSI Human Presence Detection in Severe NLOS via Automated Cross-Modal Labeling*. Journal of Naval Sciences and Engineering 22(2), 2026. [Publisher and DOI 10.56850/jnse.2056991](https://dergipark.org.tr/en/pub/jnse/article/2056991)
- Espressif firmware dependencies and APIs. [Arduino-ESP32 3.3.12](https://github.com/espressif/arduino-esp32/releases/tag/3.3.12) · [ESP32-C6 ESP-NOW](https://docs.espressif.com/projects/esp-idf/en/v5.5.5/esp32c6/api-reference/network/esp_now.html) · [ESP32-C6 Wi-Fi CSI](https://docs.espressif.com/projects/esp-idf/en/v5.5.5/esp32c6/api-guides/wifi.html#wi-fi-channel-state-information) · [Espressif ESP-CSI examples for related reading](https://github.com/espressif/esp-csi)

## Licensing

A repository-wide license is pending contributor agreement and a review of third-party provenance. The project currently grants no general reuse or redistribution license. [Licensing and provenance](docs/licensing.md)
