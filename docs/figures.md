# Reproducing the figures

All figures are saved as 300 dpi PNG and SVG. The confusion matrix and per-class metrics use the [aggregate archived hardware report](guided-hardware-results.json). To regenerate them from the repository root, run the following commands.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-figures.txt
.\.venv\Scripts\python.exe -m scripts.plot_results
```

For the four CSI figures, add `--session` with a permitted copy of the original `har_three_class_20261124_171627_920919_UTC` calibration directory. It must contain the four NPZ captures and their original manifest. The captures remain with the project team.

```powershell
.\.venv\Scripts\python.exe -m scripts.plot_results --session 'path\to\har_three_class_20261124_171627_920919_UTC'
```

The script checks session hashes with the recognition loader. It uses seconds **5–25** after each phase started in `phase_01_EMPTY_BEFORE.npz`, `phase_02_SITTING.npz`, and `phase_03_WALKING.npz`. It uses the 53 active exported CSI bins recorded in the validation report. The following transformations apply equally to all activities.

| Figure | Method |
| --- | --- |
| [Comparative heatmaps](figures/csi-amplitude-heatmaps.svg) | Take the median of log-amplitudes per bin in 250 ms packet groups, with one shared color scale covering the full observed aggregate range. |
| [Temporal amplitudes](figures/csi-temporal-amplitude.svg) | For each packet take the median across active bins, then plot the median and interquartile range of those values per 250 ms group. |
| [Median bin profiles](figures/csi-bin-profiles.svg) | Take each active bin's median log-amplitude across all packets in the interval. |
| [Motion distributions](figures/csi-motion-features.svg) | Use valid two-second windows entirely in the interval and display the two existing model features for mean temporal SD and mean absolute first difference across bins. Boxes show quartiles, with default 1.5× IQR whiskers and individual outliers. |
| [Confusion matrix](figures/hardware-confusion.svg) | Plot the observed counts with prompted activity as rows and raw predicted activity as columns. |
| [Per-class metrics](figures/hardware-class-metrics.svg) | Plot archived precision, recall, and F1, on a common percentage scale. |

The CSI values use the recognition transform `20 * log10(amplitude + 0.001)` on uncalibrated amplitude units. They are shown on a dB-like scale. The CSI panels illustrate one calibration session. The classification results come from a separate hardware test.
