"""Command-line entry point: `python -m matchreport ...`."""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

from .builder import build_match
from .loader import StatsBombClient
from .report import MatchReport
from .stats import MatchStats
from .utils import timed


def cmd_competitions(client: StatsBombClient, _: argparse.Namespace) -> None:
    for c in client.competitions():
        print(f"{c['competition_id']:>4} {c['season_id']:>4}  {c['competition_name']} {c['season_name']}")


def cmd_matches(client: StatsBombClient, args: argparse.Namespace) -> None:
    for m in sorted(client.matches(args.competition, args.season), key=lambda m: m["match_date"]):
        print(f"{m['match_id']}  {m['match_date']}  {m['home_team']['home_team_name']} "
              f"{m['home_score']}-{m['away_score']} {m['away_team']['away_team_name']}")


def cmd_report(client: StatsBombClient, args: argparse.Namespace) -> None:
    with timed("whole report"):
        match = build_match(client, args.match_id, args.competition, args.season)
        stats = MatchStats(match)
        report = MatchReport(stats)
        paths = report.save(Path(args.out))
    print(report.headline)
    print(stats.summary_table().to_string())
    for name, path in paths.items():
        print(f"{name:>18}: {path}")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="matchreport", description=__doc__)
    parser.add_argument("-v", "--verbose", action="store_true")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("competitions", help="list available competitions and seasons")
    p = sub.add_parser("matches", help="list matches of one competition season")
    p.add_argument("--competition", type=int, required=True)
    p.add_argument("--season", type=int, required=True)
    p = sub.add_parser("report", help="build the report for one match")
    p.add_argument("match_id", type=int)
    p.add_argument("--competition", type=int, required=True)
    p.add_argument("--season", type=int, required=True)
    p.add_argument("--out", default="reports")

    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO if args.verbose else logging.WARNING,
                        format="%(levelname)s %(message)s")
    handlers = {"competitions": cmd_competitions, "matches": cmd_matches, "report": cmd_report}
    with StatsBombClient() as client:
        handlers[args.command](client, args)
