"""All match charts. Each function returns a matplotlib Figure."""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.figure import Figure  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

from . import config  # noqa: E402
from .pitch import draw_pitch  # noqa: E402
from .stats import MatchStats  # noqa: E402

plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})


def _colours(stats: MatchStats) -> dict[str, str]:
    return {stats.match.home.name: config.HOME_COLOUR, stats.match.away.name: config.AWAY_COLOUR}


def shot_map(stats: MatchStats) -> Figure:
    """Home shots attack the left goal, away shots the right goal; size = xG, filled = goal."""
    fig, ax = plt.subplots(figsize=(10, 6.8))
    draw_pitch(ax)
    colours = _colours(stats)
    for _, s in stats.shots.iterrows():
        x = config.PITCH_LENGTH - s.x if s.team == stats.match.home.name else s.x
        y = config.PITCH_WIDTH - s.y if s.team == stats.match.home.name else s.y
        ax.scatter(x, y, s=80 + 1400 * s.xg, color=colours[s.team] if s.goal else "white",
                   edgecolor=colours[s.team], linewidth=1.5, alpha=0.9, zorder=3)
    for summary, x_text, ha in zip(stats.team_summary(), (2, config.PITCH_LENGTH - 2), ("left", "right")):
        ax.text(x_text, -1, f"{summary.team}: {summary.shots} shots, {summary.xg:.2f} xG",
                color=colours[summary.team], ha=ha, va="bottom", fontsize=11, fontweight="bold")
    handles = [Line2D([], [], marker="o", ls="", markerfacecolor="grey", markeredgecolor="grey", label="Goal"),
               Line2D([], [], marker="o", ls="", markerfacecolor="white", markeredgecolor="grey", label="No goal")]
    ax.legend(handles=handles, loc="lower center", ncol=2, frameon=False, bbox_to_anchor=(0.5, -0.06))
    ax.set_title("Shot map (marker size = xG, penalty shoot-out excluded)", pad=18)
    return fig


def xg_timeline(stats: MatchStats) -> Figure:
    fig, ax = plt.subplots(figsize=(10, 4.5))
    timeline = stats.xg_timeline()
    colours = _colours(stats)
    end = max(timeline.minute.max(), 90) + 2
    for team, colour in colours.items():
        t = timeline[timeline.team == team]
        xs = [0, *t.minute, end]
        ys = [0, *t.cum_xg, t.cum_xg.iloc[-1] if len(t) else 0]
        ax.step(xs, ys, where="post", color=colour, linewidth=2.2, label=team)
        goals = t[t.goal]
        ax.scatter(goals.minute, goals.cum_xg, color=colour, s=60, zorder=3)
        for _, g in goals.iterrows():
            ax.annotate(f"{stats.short(g.player)} {int(g.minute) + 1}'", (g.minute, g.cum_xg),
                        textcoords="offset points", xytext=(-4, 8), ha="right", fontsize=8, color=colour)
    for minute in (45, 90, 105):
        if minute < end:
            ax.axvline(minute, color="#D0D3E0", linewidth=0.8, zorder=0)
    ax.set_xlim(0, end)
    ax.set_xlabel("Minute")
    ax.set_ylabel("Cumulative xG")
    ax.set_title("Expected goals over time (dots mark goals; labels use official match minutes)")
    ax.legend(frameon=False, loc="upper left")
    fig.tight_layout()
    return fig


def pass_network(stats: MatchStats, team: str) -> Figure:
    fig, ax = plt.subplots(figsize=(10, 6.8))
    draw_pitch(ax)
    colour = _colours(stats)[team]
    nodes, links = stats.pass_network(team)
    max_links = links["count"].max() if len(links) else 1
    for _, link in links.iterrows():
        a, b = nodes.loc[link.player], nodes.loc[link.recipient]
        ax.plot([a.x, b.x], [a.y, b.y], color=colour, alpha=0.25 + 0.6 * link["count"] / max_links,
                linewidth=1 + 6 * link["count"] / max_links, zorder=2)
    max_count = nodes["count"].max()
    for name, node in nodes.iterrows():
        ax.scatter(node.x, node.y, s=200 + 900 * node["count"] / max_count, color=colour,
                   edgecolor="white", linewidth=1.5, zorder=3)
        ax.text(node.x, node.y + 4.5, stats.short(name).split()[-1], ha="center", va="top", fontsize=8, zorder=4)
    cutoff = stats.first_substitution_minute(team)
    ax.set_title(f"{team} pass network until first substitution ({int(cutoff) + 1}'), "
                 f"links with {config.MIN_PASS_COMBINATIONS}+ passes; attacking left to right", fontsize=10)
    return fig


def stats_bars(stats: MatchStats) -> Figure:
    """Horizontal 'tug of war' bars comparing the two teams on each statistic."""
    table = stats.summary_table()
    home, away = stats.match.home.name, stats.match.away.name
    fig, ax = plt.subplots(figsize=(8, 4.2))
    for i, (label, row) in enumerate(table.iterrows()):
        h, a = float(row[home]), float(row[away])
        total = h + a or 1
        ax.barh(i, h / total, color=config.HOME_COLOUR, height=0.55)
        ax.barh(i, a / total, left=h / total, color=config.AWAY_COLOUR, height=0.55)
        fmt = (lambda v: f"{v:.2f}") if "xG" in label else (lambda v: f"{v:g}")
        ax.text(-0.01, i, fmt(h), ha="right", va="center", fontsize=9)
        ax.text(1.01, i, fmt(a), ha="left", va="center", fontsize=9)
        ax.text(0.5, i - 0.42, label, ha="center", va="bottom", fontsize=8, color="#555")
    ax.set_ylim(len(table) - 0.4, -0.9)
    ax.set_xlim(-0.12, 1.12)
    ax.axis("off")
    ax.set_title(f"{home} (left) vs {away} (right)")
    fig.tight_layout()
    return fig
