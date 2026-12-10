"""Turns a Match into pandas tables of team and player statistics."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from . import config
from .models import Match, Pass, Shot, Substitution


@dataclass
class TeamSummary:
    team: str
    goals: int
    shots: int
    on_target: int
    xg: float
    passes: int
    pass_accuracy: float
    possession: float


class MatchStats:
    """All derived numbers for one match. Penalty shoot-outs are left out."""

    def __init__(self, match: Match) -> None:
        self.match = match
        self.names = {p.name: p.short_name for t in (match.home, match.away) for p in t.players}
        self.shots = self._shots_frame()
        self.passes = self._passes_frame()

    def _shots_frame(self) -> pd.DataFrame:
        rows = [
            {
                "team": s.team,
                "player": s.player,
                "minute": s.match_minute,
                "period": s.period,
                "x": s.location.x if s.location else None,
                "y": s.location.y if s.location else None,
                "xg": s.xg,
                "outcome": s.outcome,
                "goal": s.is_goal,
                "on_target": s.on_target,
                "body_part": s.body_part,
                "shot_type": s.shot_type,
            }
            for s in self.match.events_of(Shot)
            if s.period != config.SHOOTOUT_PERIOD
        ]
        return pd.DataFrame(rows)

    def _passes_frame(self) -> pd.DataFrame:
        rows = [
            {
                "team": p.team,
                "player": p.player,
                "recipient": p.recipient,
                "minute": p.match_minute,
                "period": p.period,
                "x": p.location.x,
                "y": p.location.y,
                "end_x": p.end_location.x if p.end_location else None,
                "end_y": p.end_location.y if p.end_location else None,
                "completed": p.completed,
            }
            for p in self.match.events_of(Pass)
            if p.period != config.SHOOTOUT_PERIOD and p.location is not None
        ]
        return pd.DataFrame(rows)

    def short(self, name: str) -> str:
        """Display name: the line-up nickname (e.g. 'Lionel Messi') or the last word."""
        return self.names.get(name, name.split()[-1])

    def team_summary(self) -> list[TeamSummary]:
        total_passes = len(self.passes)
        summaries = []
        for team in (self.match.home, self.match.away):
            shots = self.shots[self.shots.team == team.name]
            passes = self.passes[self.passes.team == team.name]
            summaries.append(
                TeamSummary(
                    team=team.name,
                    goals=team.score,
                    shots=len(shots),
                    on_target=int(shots.on_target.sum()),
                    xg=round(float(shots.xg.sum()), 2),
                    passes=len(passes),
                    pass_accuracy=round(100 * passes.completed.mean(), 1) if len(passes) else 0.0,
                    possession=round(100 * len(passes) / total_passes, 1) if total_passes else 0.0,
                )
            )
        return summaries

    def summary_table(self) -> pd.DataFrame:
        frame = pd.DataFrame([s.__dict__ for s in self.team_summary()]).set_index("team").T.astype(object)
        frame.loc[["goals", "shots", "on_target", "passes"]] = frame.loc[
            ["goals", "shots", "on_target", "passes"]].astype(int)
        frame.index = ["Goals", "Shots", "Shots on target", "Expected goals (xG)", "Passes",
                       "Pass accuracy (%)", "Possession, pass share (%)"]
        return frame

    def xg_timeline(self) -> pd.DataFrame:
        """Cumulative xG per team, minute by minute, for the step chart."""
        frame = self.shots.sort_values("minute")[["team", "minute", "xg", "goal", "player"]].copy()
        frame["cum_xg"] = frame.groupby("team")["xg"].cumsum()
        return frame

    def top_players(self, n: int = 5) -> pd.DataFrame:
        shots = self.shots.groupby(["team", "player"]).agg(shots=("xg", "size"), xg=("xg", "sum"),
                                                           goals=("goal", "sum"))
        passes = self.passes.groupby(["team", "player"]).agg(passes=("completed", "size"),
                                                             completed=("completed", "sum"))
        table = passes.join(shots, how="outer").fillna(0)
        table["xg"] = table["xg"].round(2)
        table = table.astype({"shots": int, "goals": int, "passes": int, "completed": int})
        table = table.sort_values(["goals", "xg"], ascending=False).head(n).reset_index()
        table["player"] = table["player"].map(self.short)
        return table

    def first_substitution_minute(self, team: str) -> float:
        subs = [s.match_minute for s in self.match.events_of(Substitution) if s.team == team]
        return min(subs) if subs else float("inf")

    def pass_network(self, team: str) -> tuple[pd.DataFrame, pd.DataFrame]:
        """Average positions and pass links for the starting XI until the first substitution.

        Node size (`count`) is the number of completed passes the player made plus received.
        """
        cutoff = self.first_substitution_minute(team)
        passes = self.passes[(self.passes.team == team) & (self.passes.minute < cutoff)
                             & self.passes.completed & self.passes.recipient.notna()]
        # A player's position is the average spot of every pass he made or received.
        made = passes[["player", "x", "y"]]
        received = passes[["recipient", "end_x", "end_y"]].set_axis(["player", "x", "y"], axis=1)
        touches = pd.concat([made, received], ignore_index=True)
        nodes = touches.groupby("player").agg(x=("x", "mean"), y=("y", "mean"), count=("x", "size"))
        links = passes.groupby(["player", "recipient"]).size().reset_index(name="count")
        links = links[links["count"] >= config.MIN_PASS_COMBINATIONS]
        links = links[links.recipient.isin(nodes.index)]
        return nodes, links
