"""Plot archived hardware metrics and aggregate CSI capture measurements."""

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
import numpy as np

import iota_csi_4class_har as har


ROOT = Path(__file__).resolve().parents[1]
LABELS = har.CLASS_NAMES
COLORS = ["#64748B", "#2563EB", "#059669"]
NAVY = "#14243D"
PHASES = ["EMPTY_BEFORE", "SITTING", "WALKING"]
START, END, STEP = 5, 25, 0.25


def save(fig, directory, name):
    fig.savefig(directory / f"{name}.png", dpi=300, facecolor="white")
    svg = directory / f"{name}.svg"
    fig.savefig(svg, facecolor="white", metadata={"Date": None})
    lines = svg.read_text(encoding="utf-8").splitlines()
    svg.write_text("\n".join(line.rstrip() for line in lines) + "\n",
                   encoding="utf-8", newline="\n")
    plt.close(fig)


def report_figures(report, directory):
    matrix = np.array(report["confusion_matrix"])
    fig, ax = plt.subplots(figsize=(6.1, 4), layout="constrained")
    image = ax.imshow(matrix, cmap="Blues", vmin=0, vmax=matrix.sum(axis=1).max())
    for (row, col), count in np.ndenumerate(matrix):
        ax.text(col, row, str(count), ha="center", va="center", fontsize=14,
                color="white" if count > 50 else NAVY)
    ax.set(xticks=range(3), xticklabels=LABELS, yticks=range(3), yticklabels=LABELS,
           xlabel="Predicted activity", ylabel="Prompted activity",
           title=f"Guided hardware test · {matrix.trace()}/{matrix.sum()} raw windows")
    fig.colorbar(image, ax=ax, label="Window count")
    save(fig, directory, "hardware-confusion")

    fig, ax = plt.subplots(figsize=(7.3, 3.8), layout="constrained")
    scores = report["classification_report"]
    x = np.arange(3)
    for offset, label, color in zip([-0.24, 0, 0.24], LABELS, COLORS):
        values = [scores[label][metric] for metric in ("precision", "recall", "f1-score")]
        bars = ax.bar(x + offset, values, width=0.22, label=label, color=color)
        ax.bar_label(bars, labels=[f"{value:.1%}" for value in values], fontsize=8, padding=3)
    ax.set(xticks=x, xticklabels=["Precision", "Recall", "F1-score"], ylim=(0, 1.15),
           title="Guided hardware test · class-wise scores", ylabel="Score")
    ax.set_yticks(np.linspace(0, 1, 6))
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.legend(loc="lower center", ncols=3, frameon=False)
    save(fig, directory, "hardware-class-metrics")


def capture_figures(session, carriers, directory):
    phases = har.load_four_phase_session(session)
    lengths = [len(row["amp"]) for row in phases["EMPTY_BEFORE"]]
    length = max(set(lengths), key=lengths.count)
    active = np.zeros(length, dtype=bool)
    active[carriers] = True
    edges = np.arange(START, END + STEP, STEP)
    heatmaps, envelopes, profiles, deviations, changes = [], [], [], [], []
    for phase in PHASES:
        rows = [row for row in phases[phase] if len(row["amp"]) == length]
        times = np.asarray([row["time"] for row in rows])
        db = 20 * np.log10(np.stack([row["amp"] for row in rows])[:, active] + 1e-3)
        bounds = np.searchsorted(times, edges)
        if np.any(np.diff(bounds) == 0):
            raise ValueError(f"{phase} has an empty time bin in the selected interval")
        heatmap = [np.median(db[left:right], axis=0) for left, right in zip(bounds, bounds[1:])]
        heatmaps.append(np.array(heatmap))
        packet_medians = np.median(db, axis=1)
        envelopes.append(np.array([np.percentile(packet_medians[left:right], [25, 50, 75])
                                   for left, right in zip(bounds, bounds[1:])]))
        profiles.append(np.median(db[bounds[0]:bounds[-1]], axis=0))
        windows, starts, _ = har.prepare_windows(rows, length)
        features = np.stack([har.extract_features(window, active)
                             for window, start in zip(windows, starts)
                             if start >= START and start + har.WINDOW_SECONDS <= END])
        deviations.append(features[:, -12])
        changes.append(features[:, -9])

    fig, axes = plt.subplots(1, 3, figsize=(10.8, 3.8), layout="constrained", sharey=True)
    low, high = np.min(heatmaps), np.max(heatmaps)
    for ax, label, color, heat in zip(axes, LABELS, COLORS, heatmaps):
        image = ax.imshow(heat.T, origin="lower", aspect="auto", interpolation="nearest",
                          extent=(START, END, 0, len(carriers)), cmap="cividis",
                          vmin=low, vmax=high)
        ax.set_title(label, color=color)
        ax.set_xlabel("Seconds into capture")
    axes[0].set_ylabel("Active bin rank (ascending)")
    fig.colorbar(image, ax=axes, label="Median log amplitude (dB-like)")
    fig.suptitle("Calibration CSI · 250 ms packet medians")
    save(fig, directory, "csi-amplitude-heatmaps")

    fig, ax = plt.subplots(figsize=(8.2, 3.8), layout="constrained")
    centers = edges[:-1] + STEP / 2
    for label, color, envelope in zip(LABELS, COLORS, envelopes):
        ax.plot(centers, envelope[:, 1], label=label, color=color)
        ax.fill_between(centers, envelope[:, 0], envelope[:, 2], color=color, alpha=0.13)
    ax.set(xlim=(START, END), xlabel="Seconds into capture", ylabel="Log amplitude (dB-like)",
           title="Temporal amplitude across active CSI bins")
    ax.legend(frameon=False, ncols=3)
    save(fig, directory, "csi-temporal-amplitude")

    fig, ax = plt.subplots(figsize=(8.2, 3.8), layout="constrained")
    for label, color, profile in zip(LABELS, COLORS, profiles):
        ax.plot(carriers, profile, label=label, color=color, marker=".", markersize=3)
    ax.set(xlabel="Exported CSI bin index (zero-based)", ylabel="Median log amplitude (dB-like)",
           title="Median amplitude profile · 5–25 seconds")
    ax.legend(frameon=False, ncols=3)
    save(fig, directory, "csi-bin-profiles")

    fig, axes = plt.subplots(1, 2, figsize=(8.8, 3.8), layout="constrained")
    for ax, values, title in zip(axes, [deviations, changes],
                                 ["Mean per-bin temporal SD", "Mean per-bin absolute change"]):
        boxes = ax.boxplot(values, patch_artist=True, medianprops={"color": "white"})
        for box, color in zip(boxes["boxes"], COLORS):
            box.set_facecolor(color)
        ax.set(xticks=[1, 2, 3], xticklabels=LABELS,
               title=title, ylabel="Feature value (dB-like)")
    fig.suptitle("Motion features · 2 s calibration windows")
    save(fig, directory, "csi-motion-features")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, default=ROOT / "docs/guided-hardware-results.json")
    parser.add_argument("--session", type=Path, help="Original private four-phase calibration directory")
    parser.add_argument("--output", type=Path, default=ROOT / "docs/figures")
    args = parser.parse_args()
    report = json.loads(args.report.read_text(encoding="utf-8"))
    plt.rcParams.update({"text.color": NAVY, "axes.labelcolor": NAVY,
                         "xtick.color": NAVY, "ytick.color": NAVY, "axes.edgecolor": NAVY,
                         "axes.titlecolor": NAVY, "axes.spines.top": False,
                         "axes.spines.right": False, "svg.hashsalt": "iota-csi"})
    args.output.mkdir(parents=True, exist_ok=True)
    report_figures(report, args.output)
    if args.session:
        capture_figures(args.session, report["calibration"]["active_carriers"], args.output)


if __name__ == "__main__":
    main()
