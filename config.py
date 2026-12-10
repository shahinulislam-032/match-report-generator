"""Central settings for the Match Report Generator."""

from pathlib import Path

BASE_URL = "https://raw.githubusercontent.com/statsbomb/open-data/master/data"
CACHE_DIR = Path.home() / ".cache" / "matchreport"
REQUEST_TIMEOUT_S = 30
MAX_RETRIES = 3

# StatsBomb pitch is 120 x 80 yards, origin at the top-left corner.
PITCH_LENGTH = 120
PITCH_WIDTH = 80

# Penalty shoot-outs are period 5; they are excluded from open-play stats.
SHOOTOUT_PERIOD = 5

# Minimum number of passes between two players to draw a network edge.
MIN_PASS_COMBINATIONS = 3

HOME_COLOUR = "#304090"
AWAY_COLOUR = "#C02080"
PITCH_LINE_COLOUR = "#9AA0B5"
