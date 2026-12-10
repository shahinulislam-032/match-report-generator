"""Unit tests on a tiny hand-made match, no network needed."""

import unittest

from matchreport.models import Event, Match, Pass, Player, Shot, Team
from matchreport.stats import MatchStats


def raw_event(i, kind, team, player, minute, period=1, location=(60, 40), **extra):
    raw = {"id": f"e{i}", "index": i, "period": period, "minute": minute, "second": 0,
           "type": {"name": kind}, "team": {"name": team}, "player": {"name": player},
           "location": list(location)}
    raw.update(extra)
    return raw


def shot(i, team, player, minute, xg, outcome, period=1):
    return raw_event(i, "Shot", team, player, minute, period, (108, 40),
                     shot={"statsbomb_xg": xg, "outcome": {"name": outcome}})


def pas(i, team, player, recipient, minute, completed=True):
    body = {"recipient": {"name": recipient}, "end_location": [70, 40]}
    if not completed:
        body["outcome"] = {"name": "Incomplete"}
    return raw_event(i, "Pass", team, player, minute, **{"pass": body})


def make_match() -> Match:
    raws = [
        shot(1, "Home", "Ann A", 10, 0.30, "Goal"),
        shot(2, "Home", "Ann A", 20, 0.10, "Saved"),
        shot(3, "Away", "Bob B", 30, 0.50, "Off T"),
        shot(4, "Away", "Bob B", 120, 0.78, "Goal", period=5),  # shoot-out: must be ignored
        *[pas(10 + k, "Home", "Ann A", "Cat C", 5 + k) for k in range(3)],
        pas(20, "Home", "Cat C", "Ann A", 15, completed=False),
        pas(21, "Away", "Bob B", "Dan D", 16),
    ]
    events = [Event.from_json(r) for r in raws]
    home = Team("Home", 1, players=[Player("Ann A", "Ann", 9, True), Player("Cat C", None, 8, True)])
    away = Team("Away", 0, players=[Player("Bob B", None, 10, True)])
    return Match(1, "Test Cup", "2026", "Final", "2026-12-10", "Ground", "Ref", home, away, events)


class ModelTests(unittest.TestCase):
    def test_from_json_builds_subclasses(self):
        events = make_match().events
        self.assertIsInstance(events[0], Shot)
        self.assertIsInstance(events[4], Pass)
        self.assertTrue(events[0].is_goal and events[0].on_target)
        self.assertTrue(events[1].on_target and not events[1].is_goal)
        self.assertFalse(events[7].completed)


class StatsTests(unittest.TestCase):
    def setUp(self):
        self.stats = MatchStats(make_match())

    def test_shootout_excluded(self):
        self.assertEqual(len(self.stats.shots), 3)

    def test_team_summary(self):
        home, away = self.stats.team_summary()
        self.assertEqual((home.shots, home.on_target, home.xg), (2, 2, 0.40))
        self.assertEqual((away.shots, away.on_target, away.xg), (1, 0, 0.50))
        self.assertEqual(home.pass_accuracy, 75.0)
        self.assertEqual(home.possession + away.possession, 100.0)

    def test_xg_timeline_is_cumulative(self):
        home = self.stats.xg_timeline().query("team == 'Home'")
        self.assertAlmostEqual(home.cum_xg.iloc[-1], 0.40)

    def test_pass_network_threshold(self):
        nodes, links = self.stats.pass_network("Home")
        self.assertEqual(len(links), 1)  # Ann -> Cat (3 passes); Cat -> Ann failed
        self.assertIn("Cat C", nodes.index)  # receiver-only player still appears
        self.assertEqual(int(nodes.loc["Ann A", "count"]), 3)

    def test_short_name_uses_nickname(self):
        self.assertEqual(self.stats.short("Ann A"), "Ann")
        self.assertEqual(self.stats.short("Cat C"), "C")


if __name__ == "__main__":
    unittest.main()
