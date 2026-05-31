"""
Lightweight Flask API that wraps the nn_football prediction backend.

Endpoints:
    GET  /api/teams               -> list of available team names
    GET  /api/seasons             -> list of available EPL seasons
    GET  /api/season-overview     -> standings and season analytics
    GET  /api/team-leaders        -> team leaderboards for a season
    GET  /api/team-zones          -> team zone profiles for a season
    POST /api/predict             -> prediction for a home vs away match
    GET  /api/team-form/<team>    -> recent form for a specific team
    GET  /                        -> serves the static frontend
"""

import os

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
import pandas as pd

from analytics import (
    build_season_overview,
    build_team_leaders,
    build_team_zone_profiles,
    load_master_frame,
    load_season_catalog,
    latest_season_key,
)
from nn_football.predict import predict_match

# ── paths ──────────────────────────────────────────────────────────
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PREDICTOR_DIR = os.path.join(ROOT_DIR, "football-predictor")
CKPT_PATH = os.path.join(PREDICTOR_DIR, "artifacts", "model_best.pt")
SCALER_PATH = os.path.join(PREDICTOR_DIR, "artifacts", "scalers.pkl")
SEQ_LEN = 5
STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")

# ── bootstrap ──────────────────────────────────────────────────────
app = Flask(__name__, static_folder=STATIC_DIR)
CORS(app)

print("Loading match data …")
DF = load_master_frame()
TEAMS = sorted(DF["HomeTeam"].unique().tolist())
SEASONS = load_season_catalog()
LATEST_SEASON = latest_season_key()
print(f"  {len(TEAMS)} teams loaded.")


# ── static frontend ───────────────────────────────────────────────
@app.route("/")
def index():
    return send_from_directory(STATIC_DIR, "index.html")


@app.route("/<path:path>")
def static_files(path):
    return send_from_directory(STATIC_DIR, path)


# ── API: team list ────────────────────────────────────────────────
@app.route("/api/teams", methods=["GET"])
def api_teams():
    return jsonify({"teams": TEAMS})


@app.route("/api/seasons", methods=["GET"])
def api_seasons():
    return jsonify({"seasons": SEASONS, "latest": LATEST_SEASON})


@app.route("/api/season-overview", methods=["GET"])
def api_season_overview():
    overview = build_season_overview(request.args.get("season") or LATEST_SEASON)
    if overview is None:
        return jsonify({"error": "No season data available"}), 404
    return jsonify(overview)


@app.route("/api/team-leaders", methods=["GET"])
def api_team_leaders():
    season_key = request.args.get("season") or LATEST_SEASON
    leaders = build_team_leaders(season_key)
    if leaders is None:
        return jsonify({"error": "No season data available"}), 404
    return jsonify(leaders)


@app.route("/api/team-zones", methods=["GET"])
def api_team_zones():
    season_key = request.args.get("season") or LATEST_SEASON
    zones = build_team_zone_profiles(season_key)
    if zones is None:
        return jsonify({"error": "No season data available"}), 404
    return jsonify(zones)


# ── API: recent form ──────────────────────────────────────────────
@app.route("/api/team-form/<team>", methods=["GET"])
def api_team_form(team):
    date_str = request.args.get("date")
    n = int(request.args.get("n", 5))
    match_date = pd.to_datetime(date_str) if date_str else pd.Timestamp.now()

    sub = DF[DF["Date"] < match_date].copy()
    is_home = sub["HomeTeam"] == team
    is_away = sub["AwayTeam"] == team
    team_df = sub[is_home | is_away].sort_values("Date").tail(n)

    rows = []
    for _, r in team_df.iterrows():
        home = r["HomeTeam"]
        away = r["AwayTeam"]
        gf = int(r["FTHG"]) if team == home else int(r["FTAG"])
        ga = int(r["FTAG"]) if team == home else int(r["FTHG"])
        res = "W" if gf > ga else ("L" if gf < ga else "D")
        rows.append({
            "date": r["Date"].strftime("%Y-%m-%d"),
            "home": home,
            "away": away,
            "gf": gf,
            "ga": ga,
            "result": res,
        })
    return jsonify({"team": team, "form": rows})


# ── API: predict ──────────────────────────────────────────────────
@app.route("/api/predict", methods=["POST"])
def api_predict():
    body = request.get_json(force=True)
    home = body.get("home_team", "")
    away = body.get("away_team", "")
    date_str = body.get("date")
    match_date = pd.to_datetime(date_str) if date_str else pd.Timestamp.now()

    if home not in TEAMS:
        return jsonify({"error": f"Unknown home team: {home}"}), 400
    if away not in TEAMS:
        return jsonify({"error": f"Unknown away team: {away}"}), 400
    if home == away:
        return jsonify({"error": "Home and away teams must be different"}), 400

    try:
        pred = predict_match(
            DF,
            home_team=home,
            away_team=away,
            match_date=match_date,
            ckpt_path=CKPT_PATH,
            scaler_path=SCALER_PATH,
            seq_len=SEQ_LEN,
        )
    except Exception as e:
        return jsonify({"error": str(e)}), 500

    return jsonify({
        "home_team": home,
        "away_team": away,
        "date": match_date.strftime("%Y-%m-%d"),
        "outcome": pred["probs"],
        "goals": pred["goals"],
        "stats": pred["stats"],
    })


if __name__ == "__main__":
    app.run(debug=True, port=5000)
