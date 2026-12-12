"""Check the archived November 24 guided result using permitted local captures."""

import argparse
import json
from pathlib import Path

import numpy as np
from sklearn.metrics import confusion_matrix

import iota_csi_4class_har as har


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("session", type=Path, help="Original four-phase calibration directory")
    parser.add_argument("test", type=Path, help="Original guided test directory")
    args = parser.parse_args()

    expected = json.loads((Path(__file__).resolve().parents[1] /
                           "docs/guided-hardware-results.json").read_text(encoding="utf-8"))
    records = har.load_four_phase_session(args.session)
    model, active, _ = har.train_model(records)
    np.testing.assert_array_equal(np.flatnonzero(active), expected["calibration"]["active_carriers"])
    if har.CLASS_NAMES != expected["class_names"]:
        raise RuntimeError("Activity labels differ from the archived report")

    predictions, truth = [], []
    for index, step in enumerate(expected["test_steps"], 1):
        label = step["expected_activity"]
        path = args.test / f"test_{index:02d}_{label}.npz"
        collected, _ = har.load_recording(path, require_all=False)
        if set(collected) != {label} or len(collected[label]) != step["packets"]:
            raise RuntimeError(f"Unexpected activity label or packet count in {path.name}")
        features = har.build_windows(collected[label], active, enforce_coverage=True)
        if len(features) != step["windows"]:
            raise RuntimeError(f"Unexpected window count in {path.name}")
        raw_ids = np.argmax(har.ordered_probabilities(model, features), axis=1)
        predictions.extend(raw_ids.tolist())
        truth.extend([har.CLASS_NAMES.index(label)] * len(raw_ids))

    matrix = confusion_matrix(truth, predictions, labels=range(len(har.CLASS_NAMES)))
    np.testing.assert_array_equal(matrix, expected["confusion_matrix"])
    print(f"Archived guided test reproduced: {matrix.trace()}/{matrix.sum()} raw windows.")
    print(matrix)


if __name__ == "__main__":
    main()
