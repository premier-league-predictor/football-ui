from .data import latest_season_key, load_season_frames, season_label


def build_team_summary(frame, team):
    home = frame[frame["HomeTeam"] == team]
    away = frame[frame["AwayTeam"] == team]

    home_wins = int((home["FTHG"] > home["FTAG"]).sum())
    home_draws = int((home["FTHG"] == home["FTAG"]).sum())
    home_losses = int((home["FTHG"] < home["FTAG"]).sum())
    away_wins = int((away["FTAG"] > away["FTHG"]).sum())
    away_draws = int((away["FTAG"] == away["FTHG"]).sum())
    away_losses = int((away["FTAG"] < away["FTHG"]).sum())

    home_goals_for = int(home["FTHG"].sum())
    home_goals_against = int(home["FTAG"].sum())
    away_goals_for = int(away["FTAG"].sum())
    away_goals_against = int(away["FTHG"].sum())

    shots_for = int(home["HS"].sum() + away["AS"].sum())
    shots_against = int(home["AS"].sum() + away["HS"].sum())
    shots_on_target_for = int(home["HST"].sum() + away["AST"].sum())
    shots_on_target_against = int(home["AST"].sum() + away["HST"].sum())
    corners_for = int(home["HC"].sum() + away["AC"].sum())
    corners_against = int(home["AC"].sum() + away["HC"].sum())
    yellow_cards = int(home["HY"].sum() + away["AY"].sum())
    red_cards = int(home["HR"].sum() + away["AR"].sum())
    clean_sheets = int(home.loc[home["FTAG"] == 0].shape[0] + away.loc[away["FTHG"] == 0].shape[0])

    played = int(len(home) + len(away))
    wins = home_wins + away_wins
    draws = home_draws + away_draws
    losses = home_losses + away_losses
    goals_for = home_goals_for + away_goals_for
    goals_against = home_goals_against + away_goals_against
    goal_difference = goals_for - goals_against
    points = wins * 3 + draws

    chance_created = shots_on_target_for + corners_for
    attacking_actions_for = shots_for + shots_on_target_for + corners_for
    attacking_actions_against = shots_against + shots_on_target_against + corners_against
    possession_proxy = (
        round(attacking_actions_for / (attacking_actions_for + attacking_actions_against), 3)
        if (attacking_actions_for + attacking_actions_against)
        else 0
    )

    return {
        "team": team,
        "played": played,
        "wins": wins,
        "draws": draws,
        "losses": losses,
        "points": points,
        "goals_for": goals_for,
        "goals_against": goals_against,
        "goal_difference": goal_difference,
        "home_wins": home_wins,
        "home_draws": home_draws,
        "home_losses": home_losses,
        "away_wins": away_wins,
        "away_draws": away_draws,
        "away_losses": away_losses,
        "home_record": f"{home_wins}-{home_draws}-{home_losses}",
        "away_record": f"{away_wins}-{away_draws}-{away_losses}",
        "shots_for": shots_for,
        "shots_against": shots_against,
        "shots_on_target_for": shots_on_target_for,
        "shots_on_target_against": shots_on_target_against,
        "corners_for": corners_for,
        "corners_against": corners_against,
        "yellow_cards": yellow_cards,
        "red_cards": red_cards,
        "clean_sheets": clean_sheets,
        "chance_created": chance_created,
        "possession_proxy": possession_proxy,
    }


def build_standings(frame):
    teams = sorted(set(frame["HomeTeam"].dropna()).union(frame["AwayTeam"].dropna()))
    standings = [build_team_summary(frame, team) for team in teams]
    standings.sort(
        key=lambda row: (row["points"], row["goal_difference"], row["goals_for"], row["team"]),
        reverse=True,
    )

    for position, row in enumerate(standings, start=1):
        row["position"] = position
    return standings


def build_season_overview(season_key=None):
    frames = load_season_frames()
    if not frames:
        return None

    selected_key = season_key or latest_season_key()
    if selected_key not in frames:
        selected_key = latest_season_key()

    frame = frames[selected_key]
    standings = build_standings(frame)
    return {
        "season": {
            "key": selected_key,
            "label": season_label(selected_key),
            "matches": int(len(frame)),
        },
        "standings": standings,
        "notes": [
            "League table uses match-level CSV data.",
            "Player leaderboards and spatial heat maps require player/event tracking data.",
        ],
    }
