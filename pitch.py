"""Draws a StatsBomb 120 x 80 pitch with matplotlib."""

from __future__ import annotations

import matplotlib.pyplot as plt
from matplotlib.axes import Axes
from matplotlib.patches import Arc, Circle, Rectangle

from . import config

L, W = config.PITCH_LENGTH, config.PITCH_WIDTH


def draw_pitch(ax: Axes | None = None, colour: str = config.PITCH_LINE_COLOUR) -> Axes:
    if ax is None:
        _, ax = plt.subplots(figsize=(10, 6.8))
    kw = dict(fill=False, edgecolor=colour, linewidth=1.2)
    ax.add_patch(Rectangle((0, 0), L, W, **kw))
    ax.plot([L / 2, L / 2], [0, W], color=colour, linewidth=1.2)
    ax.add_patch(Circle((L / 2, W / 2), 10, **kw))
    ax.add_patch(Circle((L / 2, W / 2), 0.5, color=colour))
    for x0, sign in ((0, 1), (L, -1)):
        ax.add_patch(Rectangle((x0 if sign > 0 else x0 - 18, 18), 18, 44, **kw))  # penalty box
        ax.add_patch(Rectangle((x0 if sign > 0 else x0 - 6, 30), 6, 20, **kw))    # six-yard box
        ax.add_patch(Circle((x0 + sign * 12, W / 2), 0.5, color=colour))           # penalty spot
        theta = (308, 52) if sign > 0 else (128, 232)
        ax.add_patch(Arc((x0 + sign * 12, W / 2), 20, 20, theta1=theta[0], theta2=theta[1],
                         color=colour, linewidth=1.2))
        ax.add_patch(Rectangle((x0 - 2 if sign > 0 else x0, 36), 2, 8, **kw))     # goal
    ax.set_xlim(-3, L + 3)
    ax.set_ylim(W + 3, -3)  # StatsBomb y grows downwards
    ax.set_aspect("equal")
    ax.axis("off")
    return ax
