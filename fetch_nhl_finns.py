from datetime import datetime, timezone
import json
import time
import requests

SEASON_ID = "20262027"
GAME_TYPE = 2  # 2 = runkosarja, 3 = pudotuspelit

# NHL-joukkueiden tunnusvärit graafia varten
TEAM_COLORS = {
    "ANA": "#F47A38",
    "BOS": "#FFB81C",
    "BUF": "#003087",
    "CGY": "#D2001C",
    "CAR": "#CE1126",
    "CHI": "#CF0A2C",
    "COL": "#6F263D",
    "CBJ": "#002654",
    "DAL": "#006847",
    "DET": "#CE1126",
    "EDM": "#FF4C00",
    "FLA": "#C8102E",
    "LAK": "#A2AAAD",
    "MIN": "#154734",
    "MTL": "#AF1E2D",
    "NSH": "#FFB81C",
    "NJD": "#CE1126",
    "NYI": "#00539B",
    "NYR": "#0038A8",
    "OTT": "#E31837",
    "PHI": "#F74902",
    "PIT": "#FCB514",
    "SJS": "#006D75",
    "SEA": "#99D9D9",
    "STL": "#002F87",
    "TBL": "#002868",
    "TOR": "#00205B",
    "UTA": "#71AFE5",
    "VAN": "#00205B",
    "VGK": "#B4975A",
    "WSH": "#C8102E",
    "WPG": "#041E42",
}


def get_finnish_skaters():
    url = "https://api.nhle.com/stats/rest/en/skater/summary"
    params = {
        "limit": -1,
        "cayenneExp": (
            f'nationalityCode="FIN" and seasonId={SEASON_ID} and'
            f" gameTypeId={GAME_TYPE}"
        ),
    }
    resp = requests.get(url, params=params, timeout=15)
    resp.raise_for_status()
    return resp.json().get("data", [])


def get_player_gamelog(player_id):
    url = f"https://api-web.nhle.com/v1/player/{player_id}/game-log/{SEASON_ID}/{GAME_TYPE}"
    resp = requests.get(url, timeout=15)
    resp.raise_for_status()
    return resp.json().get("gameLog", [])


def main():
    print("Haetaan suomalaispelaajien lista...")
    skaters = get_finnish_skaters()
    print(f"Löytyi {len(skaters)} suomalaista kenttäpelaajaa.")

    players_output = []
    all_dates = set()

    for s in skaters:
        pid = s["playerId"]
        name = s["skaterFullName"]
        team = s.get("teamAbbrevs", "NHL").split(",")[-1].strip()
        print(f"Haetaan peliloki: {name} ({team})...")

        try:
            gamelog = get_player_gamelog(pid)
        except Exception as e:
            print(f"Virhe pelaajan {name} haussa: {e}")
            continue

        # Järjestetään pelit vanhimmasta uusimpaan
        gamelog.sort(key=lambda x: x["gameDate"])

        games_list = []
        cum_g, cum_a, cum_p = 0, 0, 0

        for idx, g in enumerate(gamelog, start=1):
            date_str = g["gameDate"]  # YYYY-MM-DD
            goals = g.get("goals", 0)
            assists = g.get("assists", 0)
            points = g.get("points", 0)
            opp = g.get("opponentAbbrev", "")

            cum_g += goals
            cum_a += assists
            cum_p += points

            all_dates.add(date_str)
            games_list.append({
                "gameNum": idx,
                "date": date_str,
                "opp": opp,
                "g": goals,
                "a": assists,
                "p": points,
                "cumG": cum_g,
                "cumA": cum_a,
                "cumP": cum_p,
            })

        if games_list:
            players_output.append({
                "id": pid,
                "name": name,
                "team": team,
                "color": TEAM_COLORS.get(team, "#38bdf8"),
                "gp": len(games_list),
                "goals": cum_g,
                "assists": cum_a,
                "points": cum_p,
                "games": games_list,
            })

        # Pieni tauko, jotta NHL:n rajapinta ei rajoita kutsuja
        time.sleep(0.25)

    # Järjestetään pistepörssin mukaiseen järjestykseen (pisteet, maalit, ottelut)
    players_output.sort(key=lambda x: (-x["points"], -x["goals"], x["gp"]))

    output_data = {
        "updatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "season": SEASON_ID,
        "dates": sorted(list(all_dates)),
        "players": players_output,
    }

    with open("nhl_finns.json", "w", encoding="utf-8") as f:
        json.dump(output_data, f, ensure_ascii=False, indent=2)

    print("Valmis! Tallennettu tiedostoon nhl_finns.json")


if __name__ == "__main__":
    main()
