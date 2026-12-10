# Match Report Generator

Turns free StatsBomb open event data into a football match report: team statistics,
a shot map, an expected-goals (xG) timeline and pass networks, saved as PNG charts,
a self-contained HTML page and a PDF.

## Setup

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Use

```bash
python -m matchreport competitions                              # list competitions/seasons
python -m matchreport matches --competition 43 --season 106     # FIFA World Cup 2022 matches
python -m matchreport -v report 3869685 --competition 43 --season 106 --out reports/wc2022_final
```

Downloaded JSON is cached in `~/.cache/matchreport`, so a second run works offline.

## Tests

```bash
python -m unittest -v
```

## Layout

| File | Role |
|---|---|
| `matchreport/config.py` | URLs, pitch size, colours, thresholds |
| `matchreport/utils.py` | `@retry` decorator, `timed()` context manager |
| `matchreport/loader.py` | `StatsBombClient`: download + disk cache |
| `matchreport/models.py` | Data classes: `Event`, `Shot`, `Pass`, `Substitution`, `Player`, `Team`, `Match` |
| `matchreport/builder.py` | Builds a `Match` from matches, events and line-ups JSON |
| `matchreport/stats.py` | `MatchStats`: pandas tables, xG timeline, pass network |
| `matchreport/pitch.py` | Draws a 120 x 80 pitch with matplotlib |
| `matchreport/plots.py` | Shot map, xG timeline, pass networks, stat bars |
| `matchreport/report.py` | `MatchReport`: PNG, HTML and PDF output |
| `matchreport/cli.py` | `argparse` command-line interface |
| `tests/test_stats.py` | Unit tests on a hand-made match |

Data: [StatsBomb Open Data](https://github.com/statsbomb/open-data) (free for non-commercial use, credit StatsBomb).
