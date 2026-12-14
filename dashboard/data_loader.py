"""Dataset loading for the IPL Analytics Dashboard.

The ``data/`` folder is the single canonical data source.  The duplicate CSVs
in the project root are never loaded, concatenated, or modified; they are only
compared by the integrity check below.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"

REQUIRED_FILES = {
    "deliveries": "deliveries.csv",
    "matches": "matches.csv",
    "players": "players.csv",
    "season_stats": "player_season_stats.csv",
    "teams": "teams.csv",
}

REQUIRED_COLUMNS = {
    "deliveries": [
        "match_id", "inning", "batting_team", "bowling_team", "over", "ball",
        "batter", "bowler", "non_striker", "batsman_runs", "extra_runs",
        "total_runs", "is_wicket", "dismissal_kind", "player_dismissed",
    ],
    "matches": [
        "match_id", "season", "date", "city", "venue", "team1", "team2",
        "toss_winner", "toss_decision", "winner", "result", "result_margin",
        "player_of_match",
    ],
    "players": [
        "player_id", "player_name", "country", "role", "batting_style",
        "bowling_style",
    ],
    "season_stats": [
        "season", "player_name", "team_name", "matches_played", "runs",
        "balls_faced", "batting_average", "strike_rate", "fours", "sixes",
        "wickets", "economy_rate",
    ],
    "teams": ["team_id", "team_name", "team_short_name", "home_city"],
}

INTEGER_COLUMNS = {
    "deliveries": [
        "match_id", "inning", "over", "ball", "batsman_runs", "extra_runs",
        "total_runs", "is_wicket",
    ],
    "matches": ["match_id", "season", "result_margin"],
    "players": ["player_id"],
    "season_stats": [
        "season", "matches_played", "runs", "balls_faced", "fours", "sixes",
        "wickets",
    ],
    "teams": ["team_id"],
}

FLOAT_COLUMNS = {
    "deliveries": [],
    "matches": [],
    "players": [],
    "season_stats": ["batting_average", "strike_rate", "economy_rate"],
    "teams": [],
}


class DataLoadError(RuntimeError):
    """Raised when a required dataset is missing, empty, or malformed."""


@dataclass(frozen=True)
class DatasetBundle:
    """Immutable container for the five canonical datasets."""

    deliveries: pd.DataFrame
    matches: pd.DataFrame
    players: pd.DataFrame
    season_stats: pd.DataFrame
    teams: pd.DataFrame
    data_dir: Path


def _read_table(path: Path, table: str) -> pd.DataFrame:
    if not path.exists():
        raise DataLoadError(
            f"Required dataset '{path.name}' was not found at {path}. "
            f"Place all five CSV files in the 'data' folder."
        )
    if not path.is_file():
        raise DataLoadError(f"Dataset path is not a file: {path}")
    if path.stat().st_size == 0:
        raise DataLoadError(f"Dataset '{path.name}' is empty (0 bytes).")

    try:
        df = pd.read_csv(path, low_memory=False)
    except pd.errors.EmptyDataError as exc:
        raise DataLoadError(f"Dataset '{path.name}' contains no readable CSV data.") from exc
    except pd.errors.ParserError as exc:
        raise DataLoadError(f"Dataset '{path.name}' is not valid CSV: {exc}") from exc
    except UnicodeDecodeError as exc:
        raise DataLoadError(
            f"Dataset '{path.name}' could not be decoded as UTF-8. "
            f"Re-export it with UTF-8 encoding."
        ) from exc
    except Exception as exc:  # pragma: no cover - defensive wrapper
        raise DataLoadError(f"Dataset '{path.name}' could not be read: {exc}") from exc

    missing = [col for col in REQUIRED_COLUMNS[table] if col not in df.columns]
    if missing:
        raise DataLoadError(
            f"Dataset '{path.name}' is missing required column(s): "
            f"{', '.join(missing)}. Found: {', '.join(map(str, df.columns))}."
        )
    if len(df) == 0:
        raise DataLoadError(f"Dataset '{path.name}' contains headers but zero data rows.")

    for col in INTEGER_COLUMNS[table]:
        numeric = pd.to_numeric(df[col], errors="coerce")
        if numeric.isna().any():
            bad_count = int(numeric.isna().sum())
            raise DataLoadError(
                f"Dataset '{path.name}' column '{col}' contains {bad_count} "
                f"missing or non-integer value(s)."
            )
        df[col] = numeric.astype("int64")

    for col in FLOAT_COLUMNS[table]:
        numeric = pd.to_numeric(df[col], errors="coerce")
        if numeric.isna().any():
            bad_count = int(numeric.isna().sum())
            raise DataLoadError(
                f"Dataset '{path.name}' column '{col}' contains {bad_count} "
                f"missing or non-numeric value(s)."
            )
        df[col] = numeric.astype("float64")

    return df


def load_datasets(data_dir: str | Path | None = None) -> DatasetBundle:
    """Load the canonical datasets without modifying any source file.

    Parameters
    ----------
    data_dir:
        Folder containing the five CSV files.  Defaults to ``<project>/data``.
    """

    directory = Path(data_dir) if data_dir is not None else DATA_DIR
    if not directory.exists():
        raise DataLoadError(f"Dataset directory does not exist: {directory}")
    if not directory.is_dir():
        raise DataLoadError(f"Dataset path is not a directory: {directory}")

    matches = _read_table(directory / REQUIRED_FILES["matches"], "matches")
    try:
        matches["date"] = pd.to_datetime(matches["date"], errors="coerce")
    except Exception as exc:  # pragma: no cover - defensive
        raise DataLoadError(f"'matches.csv' date column could not be parsed: {exc}") from exc

    return DatasetBundle(
        deliveries=_read_table(directory / REQUIRED_FILES["deliveries"], "deliveries"),
        matches=matches,
        players=_read_table(directory / REQUIRED_FILES["players"], "players"),
        season_stats=_read_table(
            directory / REQUIRED_FILES["season_stats"], "season_stats"
        ),
        teams=_read_table(directory / REQUIRED_FILES["teams"], "teams"),
        data_dir=directory,
    )


def sha256_file(path: str | Path, chunk_size: int = 1024 * 1024) -> str:
    """Return the SHA-256 digest of a file, streaming it in chunks."""

    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def dataset_copy_status(project_root: str | Path | None = None) -> pd.DataFrame:
    """Compare the canonical ``data/`` copies with the project-root copies.

    This is informational only.  The application always loads from ``data/``.
    """

    root = Path(project_root) if project_root is not None else PROJECT_ROOT
    rows = []
    for key, filename in REQUIRED_FILES.items():
        canonical = root / "data" / filename
        root_copy = root / filename
        row = {
            "dataset": key,
            "file": filename,
            "canonical": str(canonical),
            "canonical_exists": canonical.exists(),
            "root_copy_exists": root_copy.exists(),
            "identical": None,
            "canonical_size": canonical.stat().st_size if canonical.exists() else None,
            "root_size": root_copy.stat().st_size if root_copy.exists() else None,
        }
        if canonical.exists() and root_copy.exists():
            row["identical"] = sha256_file(canonical) == sha256_file(root_copy)
        rows.append(row)
    return pd.DataFrame(rows)
