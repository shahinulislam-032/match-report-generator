"""Plain data classes that turn raw StatsBomb JSON into typed Python objects."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass(frozen=True)
class Location:
    x: float
    y: float

    @classmethod
    def from_list(cls, values: Optional[list]) -> Optional["Location"]:
        return cls(float(values[0]), float(values[1])) if values else None


@dataclass
class Event:
    id: str
    index: int
    period: int
    minute: int
    second: int
    type: str
    team: str
    player: Optional[str]
    location: Optional[Location]

    @property
    def match_minute(self) -> float:
        return self.minute + self.second / 60

    @classmethod
    def from_json(cls, raw: dict) -> "Event":
        kind = raw["type"]["name"]
        common = dict(
            id=raw["id"],
            index=raw["index"],
            period=raw["period"],
            minute=raw["minute"],
            second=raw["second"],
            type=kind,
            team=raw["team"]["name"],
            player=raw.get("player", {}).get("name"),
            location=Location.from_list(raw.get("location")),
        )
        if kind == "Shot":
            shot = raw["shot"]
            return Shot(
                **common,
                xg=float(shot.get("statsbomb_xg", 0.0)),
                outcome=shot["outcome"]["name"],
                body_part=shot.get("body_part", {}).get("name", ""),
                shot_type=shot.get("type", {}).get("name", ""),
                end_location=Location.from_list(shot.get("end_location")),
            )
        if kind == "Pass":
            pas = raw["pass"]
            return Pass(
                **common,
                recipient=pas.get("recipient", {}).get("name"),
                end_location=Location.from_list(pas.get("end_location")),
                outcome=pas.get("outcome", {}).get("name"),  # None means completed
            )
        if kind == "Substitution":
            return Substitution(**common, replacement=raw["substitution"]["replacement"]["name"])
        return cls(**common)


@dataclass
class Shot(Event):
    xg: float = 0.0
    outcome: str = ""
    body_part: str = ""
    shot_type: str = ""
    end_location: Optional[Location] = None

    @property
    def is_goal(self) -> bool:
        return self.outcome == "Goal"

    @property
    def on_target(self) -> bool:
        return self.outcome in {"Goal", "Saved", "Saved To Post"}


@dataclass
class Pass(Event):
    recipient: Optional[str] = None
    end_location: Optional[Location] = None
    outcome: Optional[str] = None

    @property
    def completed(self) -> bool:
        return self.outcome is None


@dataclass
class Substitution(Event):
    replacement: str = ""


@dataclass
class Player:
    name: str
    nickname: Optional[str]
    jersey: int
    starter: bool

    @property
    def short_name(self) -> str:
        return self.nickname or self.name.split()[-1]


@dataclass
class Team:
    name: str
    score: int
    manager: str = ""
    players: list[Player] = field(default_factory=list)

    def starters(self) -> list[Player]:
        return [p for p in self.players if p.starter]


@dataclass
class Match:
    match_id: int
    competition: str
    season: str
    stage: str
    date: str
    stadium: str
    referee: str
    home: Team
    away: Team
    events: list[Event]
    penalty_score: Optional[tuple[int, int]] = None

    @property
    def title(self) -> str:
        return f"{self.home.name} {self.home.score}-{self.away.score} {self.away.name}"

    def events_of(self, kind: type) -> list:
        return [e for e in self.events if isinstance(e, kind)]
