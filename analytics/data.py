from functools import lru_cache
from pathlib import Path

import pandas as pd

from nn_football.data import read_epl_csvs


BASE_DIR = Path(__file__).resolve().parents[1]
PREDICTOR_DIR = BASE_DIR.parent / "football-predictor"
DATA_DIR = PREDICTOR_DIR / "data" / "epl"


def season_suffix(season_key):
    return season_key.split("-", 1)[-1]


def season_years(season_key):
    suffix = season_suffix(season_key)
    if not suffix.isdigit() or len(suffix) != 4:
        return None, None

    if suffix.startswith("20"):
        return int(suffix) - 1, int(suffix)

    return 2000 + int(suffix[:2]), 2000 + int(suffix[2:])


def season_label(season_key):
    start_year, end_year = season_years(season_key)
    if start_year is None:
        return season_key
    return f"{start_year}/{str(end_year)[-2:]}"


def season_sort_key(season_key):
    start_year, end_year = season_years(season_key)
    return (end_year or 0, start_year or 0, season_key)


@lru_cache(maxsize=1)
def load_master_frame():
    return read_epl_csvs(str(DATA_DIR))


@lru_cache(maxsize=1)
def load_season_frames():
    frames = {}
    for csv_path in sorted(DATA_DIR.glob("season-*.csv")):
        season_key = csv_path.stem
        frame = pd.read_csv(csv_path)
        frame["Date"] = pd.to_datetime(frame["Date"], errors="coerce")
        frame = frame.dropna(subset=["Date"]).copy()
        frames[season_key] = frame
    return frames


def load_season_catalog():
    frames = load_season_frames()
    catalog = [
        {"key": season_key, "label": season_label(season_key), "matches": int(len(frame))}
        for season_key, frame in frames.items()
    ]
    catalog.sort(key=lambda item: season_sort_key(item["key"]))
    return catalog


def latest_season_key():
    catalog = load_season_catalog()
    return catalog[-1]["key"] if catalog else None
