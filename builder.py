"""Assembles a Match object from the three StatsBomb files for one game."""

from __future__ import annotations

from . import config
from .loader import StatsBombClient
from .models import Event, Match, Player, Shot, Team


def _players(lineup: dict) -> list[Player]:
    players = []
    for raw in lineup["lineup"]:
        positions = raw.get("positions", [])
        starter = any(p.get("start_reason") == "Starting XI" for p in positions)
        players.append(
            Player(
                name=raw["player_name"],
                nickname=raw.get("player_nickname"),
                jersey=raw["jersey_number"],
                starter=starter,
            )
        )
    return players


def _shootout_score(events: list[Event], home: str, away: str) -> tuple[int, int] | None:
    shootout = [e for e in events if isinstance(e, Shot) and e.period == config.SHOOTOUT_PERIOD]
    if not shootout:
        return None
    goals = lambda team: sum(1 for s in shootout if s.team == team and s.is_goal)  # noqa: E731
    return goals(home), goals(away)


def build_match(client: StatsBombClient, match_id: int, competition_id: int, season_id: int) -> Match:
    info = client.find_match(match_id, competition_id, season_id)
    events = [Event.from_json(raw) for raw in client.events(match_id)]
    lineups = {team["team_name"]: team for team in client.lineups(match_id)}

    home_name = info["home_team"]["home_team_name"]
    away_name = info["away_team"]["away_team_name"]

    def team(name: str, side: str) -> Team:
        managers = info[f"{side}_team"].get("managers") or [{}]
        return Team(
            name=name,
            score=info[f"{side}_score"],
            manager=managers[0].get("name", ""),
            players=_players(lineups[name]) if name in lineups else [],
        )

    return Match(
        match_id=match_id,
        competition=info["competition"]["competition_name"],
        season=info["season"]["season_name"],
        stage=info["competition_stage"]["name"],
        date=info["match_date"],
        stadium=(info.get("stadium") or {}).get("name", ""),
        referee=(info.get("referee") or {}).get("name", ""),
        home=team(home_name, "home"),
        away=team(away_name, "away"),
        events=events,
        penalty_score=_shootout_score(events, home_name, away_name),
    )
