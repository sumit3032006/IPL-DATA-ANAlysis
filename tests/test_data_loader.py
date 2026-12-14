from __future__ import annotations

import shutil
from dataclasses import replace
from pathlib import Path

import pandas as pd
import pytest

from dashboard.data_loader import (
    DATA_DIR,
    REQUIRED_COLUMNS,
    DataLoadError,
    dataset_copy_status,
    load_datasets,
)
from dashboard.data_validation import PASS, validate_datasets


def test_canonical_dataset_shapes(real_bundle):
    assert real_bundle.deliveries.shape == (100757, 15)
    assert real_bundle.matches.shape == (1079, 13)
    assert real_bundle.players.shape == (395, 6)
    assert real_bundle.season_stats.shape == (2457, 12)
    assert real_bundle.teams.shape == (15, 4)
    assert real_bundle.data_dir == DATA_DIR


def test_required_columns_present(real_bundle):
    for table, columns in REQUIRED_COLUMNS.items():
        frame = getattr(real_bundle, table)
        for column in columns:
            assert column in frame.columns, f"{table} is missing {column}"


def test_duplicate_root_copies_are_identical():
    status = dataset_copy_status()
    assert len(status) == 5
    if status["root_copy_exists"].all():
        assert status["identical"].all()


def test_missing_dataset_directory_raises(tmp_path):
    with pytest.raises(DataLoadError, match="does not exist"):
        load_datasets(tmp_path / "not-here")


def test_missing_dataset_file_raises(tmp_path):
    with pytest.raises(DataLoadError, match="was not found"):
        load_datasets(tmp_path)


def _copy_valid_tables_except_deliveries(tmp_path: Path) -> None:
    for filename in ["matches.csv", "players.csv", "player_season_stats.csv", "teams.csv"]:
        shutil.copy(DATA_DIR / filename, tmp_path / filename)


def test_empty_deliveries_file_raises(tmp_path):
    _copy_valid_tables_except_deliveries(tmp_path)
    (tmp_path / "deliveries.csv").write_bytes(b"")
    with pytest.raises(DataLoadError, match="empty"):
        load_datasets(tmp_path)


def test_missing_required_column_raises(tmp_path):
    _copy_valid_tables_except_deliveries(tmp_path)
    bad = pd.DataFrame({"match_id": [1], "inning": [1]})
    bad.to_csv(tmp_path / "deliveries.csv", index=False)
    with pytest.raises(DataLoadError, match="missing required column"):
        load_datasets(tmp_path)


def test_validation_has_no_failures(real_report):
    assert real_report.has_failures is False
    assert real_report.total_matches == 1079
    assert real_report.covered_matches == 433
    assert real_report.coverage_pct == pytest.approx(40.13, abs=0.01)
    assert len(real_report.schema) == 5
    assert {check.status for check in real_report.checks} <= {"PASS", "WARN", "FAIL"}
    assert any(check.status == "WARN" for check in real_report.warnings)


def test_reconciliation_is_reported(real_report):
    assert not real_report.reconciliation.empty
    runs = real_report.reconciliation.set_index("metric").loc["Runs"]
    assert runs["exact_pct"] < 100
    assert runs["compared_player_seasons"] > 0


def test_missing_required_value_is_detected(real_bundle):
    deliveries = real_bundle.deliveries.copy()
    deliveries.loc[0, "batter"] = None
    report = validate_datasets(replace(real_bundle, deliveries=deliveries))
    check = next(c for c in report.checks if c.name == "No nulls in required fields: deliveries")
    assert check.status == "FAIL"


def test_duplicate_primary_key_is_detected(real_bundle):
    matches = pd.concat(
        [real_bundle.matches, real_bundle.matches.iloc[[0]]], ignore_index=True
    )
    report = validate_datasets(replace(real_bundle, matches=matches))
    check = next(c for c in report.checks if c.name == "Primary key uniqueness: matches")
    assert check.status == "FAIL"


def test_orphan_delivery_is_detected(real_bundle):
    extra = real_bundle.deliveries.iloc[[0]].copy()
    extra["match_id"] = 999999
    deliveries = pd.concat([real_bundle.deliveries, extra], ignore_index=True)
    report = validate_datasets(replace(real_bundle, deliveries=deliveries))
    check = next(c for c in report.checks if c.name == "deliveries.match_id -> matches.match_id")
    assert check.status == "FAIL"


def test_invalid_date_is_detected(real_bundle):
    matches = real_bundle.matches.copy()
    matches.loc[0, "date"] = pd.NaT
    report = validate_datasets(replace(real_bundle, matches=matches))
    check = next(c for c in report.checks if c.name == "Match dates parse correctly")
    assert check.status == "FAIL"


def test_checks_frame_contract(real_report):
    frame = real_report.checks_frame()
    assert list(frame.columns) == ["Check", "Status", "Detail"]
    assert len(frame) == len(real_report.checks)
    assert (frame["Status"] == PASS).any()
