from .data import latest_season_key, load_season_frames, season_label
from .seasons import build_standings


def _normalize(values):
    total = sum(values)
    if total <= 0:
        return [0, 0, 0]
    return [round((value / total) * 100, 1) for value in values]


def build_team_zone_profiles(season_key=None):
    frames = load_season_frames()
    if not frames:
        return None

    selected_key = season_key or latest_season_key()
    if selected_key not in frames:
        selected_key = latest_season_key()

    frame = frames[selected_key]
    standings = build_standings(frame)

    teams = []
    for row in standings:
        defensive = (row["clean_sheets"] * 2) + max(row["played"] - row["goals_against"], 0)
        midfield = int(round(row["possession_proxy"] * 100)) + row["corners_for"]
        attacking = row["goals_for"] + row["shots_on_target_for"] + row["chance_created"]
        defensive_pct, midfield_pct, attacking_pct = _normalize([defensive, midfield, attacking])
        teams.append({
            "team": row["team"],
            "zones": [
                {"zone": "Defensive third", "value": defensive_pct},
                {"zone": "Middle third", "value": midfield_pct},
                {"zone": "Attacking third", "value": attacking_pct},
            ],
        })

    return {
        "season": {"key": selected_key, "label": season_label(selected_key)},
        "teams": teams,
        "note": "Zone control is a match-stat proxy because the current CSVs do not include event-location data.",
    }
