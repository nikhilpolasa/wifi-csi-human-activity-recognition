# Technical documentation

## CSI and features

RX acquires legacy L-LTF estimates from the configured 802.11g ESP-NOW probes. It checks the peer addresses, channel, receive format, status, and exact 128-byte length. A bounded queue transfers callback records to the serial loop. It drops whole records on USB backpressure and reports counters. The ESP-NOW payload is a 32-byte probe carrying a marker, sequence, transmitter uptime, and reserved bytes. CSI comes from the radio's separate channel estimator.

```text
CSI_DATA,seq,mac,rssi,rate,noise_floor,fft_gain,agc_gain,channel,local_timestamp,sig_len,rx_format,len,first_word,"[I0,Q0,I1,Q1,...]"
```

RX always removes the first four raw bytes (two complex estimates) because the first word may be invalid. Espressif stores signed imaginary then real bytes. RX transmits real then imaginary, 124 scalar values or 62 pairs, and sets the exported first-word marker to zero. RSSI is measured. FFT and AGC gain fields are constant zero placeholders because the public CSI metadata in this build lacks those gains. The model uses host arrival time for windows.

- Choose the modal vector length. The active mask uses only fitting-region EMPTY packets. A bin must have median amplitude above 1.0 and over 90% of its amplitudes above 0.5. At least 40 bins must pass.
- Build 2.0 s windows at a nominal 0.5 s stride. Require at least 80 matching packets, at least 1.5 s of coverage, and no arrival gap above 0.25 s. Calibration requires 700 usable packets per capture block. Each block is split chronologically with a nominal 65% fitting boundary and a four-window purge on either side.
- For the active bins, calculate `20 * log10(amplitude + 0.001)`. Concatenate four per-bin vectors in order, comprising the median amplitude profile, the profile centered on its bin-wise median, temporal standard deviation, and mean absolute first difference.
- Add 15 global values. The first three summarize the profile (mean, median, SD), the next six summarize temporal SD and first difference (mean, median, 90th percentile each), and the last six are mean and SD pairs for RSSI, AGC, and FFT gain. This yields `4K + 15` features for `K` active bins, or 227 for the archived calibration.
- The motion subset uses `log1p` of nonnegative per-bin temporal SD and first differences, the six global motion summaries, and RSSI SD. It yields `2K + 7` features, or 113 for the archived calibration.

## Model training and live decisions

Calibration collects EMPTY before (30 s), SITTING (50 s), WALKING (50 s), and EMPTY after (30 s), with preparation prompts outside capture time. Both stages use StandardScaler, PCA with `n_components=min(15, n_fit-2, input_dimensions)`, `svd_solver="full"`, and `random_state=42`, followed by balanced Logistic Regression with `C=0.5`, `max_iter=5000`, `random_state=42`, and the library's default `lbfgs` solver.

The presence stage learns EMPTY versus OCCUPIED from all classes. The activity stage fits only occupied data and compares the motion-only and full-amplitude inputs on occupied calibration tails. It ranks them by minimum class recall, then macro F1, then fewer input features. It combines the fitted probabilities as follows, with `p = P(OCCUPIED)` and `w = P(WALKING | OCCUPIED)`.

```text
EMPTY       1 - p
SITTING     p * (1 - w)
WALKING     p * w
```

The presence threshold maximizes balanced accuracy on calibration tails over 0.10–0.90 in 0.005 increments. Ties favor the value closest to 0.50. The archived session chose 0.345. Raw thresholded decisions on the calibration tails must achieve at least 0.80 recall for each class or live recognition is halted. Distances from the nearest scaled fitting window are logged by default. The distance limit is the calibration-tail 99th percentile multiplied by 1.25, with a floor of 0.000001.

Live stabilization uses the median of the last five occupied probabilities and the median of their conditional walking probabilities. Entry requires four consecutive median presence scores at or above the calibrated threshold, exit requires five consecutive scores below it, and an occupied label requires three consecutive consistent candidates. A conditional walking probability above 0.5 selects WALKING within the occupied state.

## Evidence and interpretation

The guided hardware test scores the argmax of the joint three-class probabilities for each usable overlapping window. This report covers raw windows. The browser and terminal consume the finalized stabilized state, which includes coverage and confirmation delay. The reported acquisition rate is a separate 30-second transport measurement. The [aggregate results](guided-hardware-results.json) retain source report names, calibration counts, test step counts, and the class-wise metrics.

Calibration captures and logs are created locally under `recordings/`. A saved four-phase session consists of a manifest and checksummed phase NPZ files. The `--evaluate` path verifies the manifest and rebuilds the model in memory. It writes an evaluation JSON in the supplied session directory. Use a scratch copy when the source session must stay untouched.
