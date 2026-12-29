from __future__ import annotations

import csv
from datetime import datetime, timedelta

import pandas as pd
import pytest

from src.data import dataset
from src.data.dataset import NUMERIC_COLS, load_frame


@pytest.fixture
def dataset_for_validation(tmp_path, monkeypatch):
    path = tmp_path / "dataset.csv"
    path.touch()
    data = {column: [0, 0] for column in NUMERIC_COLS}
    data["target_regression_revenue_usd"] = [100.0, 200.0]
    data["record_id"] = ["row-1", "row-2"]
    data["timestamp"] = [
        "2024-01-01T00:00:00Z",
        "2024-01-02T00:00:00Z",
    ]
    frame = pd.DataFrame(data)
    monkeypatch.setattr(dataset, "MIN_ROWS", 1)
    monkeypatch.setattr(dataset.pd, "read_csv", lambda _: frame)
    return frame, lambda: load_frame(path)


def test_load_frame_raises_for_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError, match="Dataset not found"):
        load_frame(tmp_path / "missing.csv")


def test_load_frame_rejects_missing_required_columns(tmp_path):
    path = tmp_path / "incomplete.csv"
    path.write_text("feature_engagement\n0\n", encoding="utf-8")

    with pytest.raises(ValueError, match="Missing required columns"):
        load_frame(path)


def test_load_frame_rejects_dataset_with_too_few_rows(tmp_path):
    path = tmp_path / "too_small.csv"
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["record_id", "timestamp", *NUMERIC_COLS])
        writer.writerow([
            "row-1",
            "2024-01-01T00:00:00Z",
            *([0] * len(NUMERIC_COLS)),
        ])

    with pytest.raises(ValueError, match="need >=50,000"):
        load_frame(path)


def test_load_frame_rejects_duplicate_record_ids(dataset_for_validation):
    frame, load = dataset_for_validation
    frame.loc[1, "record_id"] = frame.loc[0, "record_id"]

    with pytest.raises(ValueError, match="duplicate"):
        load()


def test_load_frame_normalizes_timestamps_to_ist(dataset_for_validation):
    _, load = dataset_for_validation

    frame = load()

    assert datetime.fromisoformat(frame.loc[0, "timestamp"]).utcoffset() == timedelta(
        hours=5, minutes=30
    )


@pytest.mark.parametrize(
    "column",
    [
        "feature_engagement",
        "target_classification_revenue",
        "target_regression_revenue_usd",
        "target_anomaly",
    ],
)
@pytest.mark.parametrize("missing", [None, float("nan")])
def test_load_frame_rejects_null_required_values(
    dataset_for_validation, column, missing
):
    frame, load = dataset_for_validation
    frame.loc[0, column] = missing

    with pytest.raises(ValueError, match="Null/NaN values"):
        load()


@pytest.mark.parametrize(
    "column",
    ["target_classification_revenue", "target_anomaly"],
)
def test_load_frame_rejects_nonbinary_targets(dataset_for_validation, column):
    frame, load = dataset_for_validation
    frame.loc[0, column] = 2

    with pytest.raises(ValueError, match="binary 0/1"):
        load()


def test_load_frame_rejects_negative_regression_target(dataset_for_validation):
    frame, load = dataset_for_validation
    frame.loc[0, "target_regression_revenue_usd"] = -0.01

    with pytest.raises(ValueError, match="finite non-negative"):
        load()


def test_load_frame_rejects_invalid_timestamp(dataset_for_validation):
    frame, load = dataset_for_validation
    frame.loc[0, "timestamp"] = "not-a-timestamp"

    with pytest.raises(ValueError, match="timestamp contains invalid"):
        load()

