from .data import latest_season_key, load_season_frames, season_label
from .seasons import build_standings


def _top_rows(rows, metric, size=5, reverse=True):
    ordered = sorted(rows, key=lambda row: (row[metric], row["team"]), reverse=reverse)
    return [{"team": row["team"], "value": row[metric]} for row in ordered[:size]]


def build_team_leaders(season_key=None):
    frames = load_season_frames()
    if not frames:
        return None

    selected_key = season_key or latest_season_key()
    if selected_key not in frames:
        selected_key = latest_season_key()

    frame = frames[selected_key]
    standings = build_standings(frame)
    return {
        "season": {"key": selected_key, "label": season_label(selected_key)},
        "leaders": {
            "goals": _top_rows(standings, "goals_for"),
            "chances_created": _top_rows(standings, "chance_created"),
            "possession": _top_rows(standings, "possession_proxy"),
            "red_cards": _top_rows(standings, "red_cards"),
            "yellow_cards": _top_rows(standings, "yellow_cards"),
        },
        "notes": [
            "Possession is a proxy derived from attacking-action share in the CSV data.",
            "True possession needs event-level or tracking data.",
        ],
    }
