"""Downloads StatsBomb open-data JSON files and caches them on disk."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import requests

from . import config
from .utils import log, retry


class StatsBombClient:
    """Fetches competitions, matches, line-ups and events, with a local JSON cache."""

    def __init__(self, cache_dir: Path = config.CACHE_DIR, base_url: str = config.BASE_URL) -> None:
        self.cache_dir = Path(cache_dir)
        self.base_url = base_url
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self._session = requests.Session()

    # Context-manager support so the HTTP session is always closed.
    def __enter__(self) -> "StatsBombClient":
        return self

    def __exit__(self, *exc_info) -> None:
        self._session.close()

    @retry(times=config.MAX_RETRIES)
    def _download(self, url: str) -> Any:
        response = self._session.get(url, timeout=config.REQUEST_TIMEOUT_S)
        response.raise_for_status()
        return response.json()

    def _get(self, relative_path: str) -> Any:
        cache_file = self.cache_dir / relative_path
        if cache_file.exists():
            log.debug("cache hit: %s", relative_path)
            with cache_file.open(encoding="utf-8") as fh:
                return json.load(fh)
        log.info("downloading %s", relative_path)
        data = self._download(f"{self.base_url}/{relative_path}")
        cache_file.parent.mkdir(parents=True, exist_ok=True)
        with cache_file.open("w", encoding="utf-8") as fh:
            json.dump(data, fh)
        return data

    def competitions(self) -> list[dict]:
        return self._get("competitions.json")

    def matches(self, competition_id: int, season_id: int) -> list[dict]:
        return self._get(f"matches/{competition_id}/{season_id}.json")

    def events(self, match_id: int) -> list[dict]:
        return self._get(f"events/{match_id}.json")

    def lineups(self, match_id: int) -> list[dict]:
        return self._get(f"lineups/{match_id}.json")

    def find_match(self, match_id: int, competition_id: int, season_id: int) -> dict:
        for match in self.matches(competition_id, season_id):
            if match["match_id"] == match_id:
                return match
        raise KeyError(f"match {match_id} not found in competition {competition_id}/{season_id}")
