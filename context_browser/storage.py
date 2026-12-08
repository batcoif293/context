"""Persistent settings, history and bookmarks for Context.

Everything lives under the current user's roaming/local AppData folders, so
Context never needs administrator rights.
"""

from __future__ import annotations

import json
import time
from copy import deepcopy
from pathlib import Path

from PySide6.QtCore import QStandardPaths

from .config import START_URL


def _atomic_write(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


class UserData:
    """Owns the on-disk locations and the three little data stores."""

    def __init__(self) -> None:
        roaming = Path(
            QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppDataLocation)
        )
        cache = Path(
            QStandardPaths.writableLocation(QStandardPaths.StandardLocation.CacheLocation)
        )
        self.data_dir = roaming
        self.cache_dir = cache
        self.profile_dir = roaming / "profile"
        for folder in (self.data_dir, self.cache_dir, self.profile_dir):
            folder.mkdir(parents=True, exist_ok=True)

        self.settings = Settings(self.data_dir / "settings.json")
        self.history = History(self.data_dir / "history.json")
        self.bookmarks = Bookmarks(self.data_dir / "bookmarks.json")


class Settings:
    DEFAULTS = {
        "homepage": "",
        "startup": "newtab",  # newtab | homepage | restore
        "search_engine": "DuckDuckGo",
        "accent": "#00e6a8",
        "layout": "default",  # default | studio | flow
        "compact_rail": False,
        "show_clock": True,
        "save_history": True,
        "download_dir": "",
        "window": {"w": 1280, "h": 820, "max": False},
        "last_session": {"urls": [], "active": 0},
    }

    def __init__(self, path: Path) -> None:
        self.path = path
        self.data = deepcopy(self.DEFAULTS)
        self.load()

    def load(self) -> None:
        try:
            stored = json.loads(self.path.read_text(encoding="utf-8"))
            if isinstance(stored, dict):
                for key, value in stored.items():
                    if key in self.DEFAULTS and isinstance(value, dict) and isinstance(
                        self.DEFAULTS[key], dict
                    ):
                        merged = deepcopy(self.DEFAULTS[key])
                        merged.update(value)
                        self.data[key] = merged
                    else:
                        self.data[key] = value
        except (OSError, ValueError):
            pass

    def save(self) -> None:
        try:
            _atomic_write(self.path, self.data)
        except OSError:
            pass

    def get(self, key: str, default=None):
        return self.data.get(key, self.DEFAULTS.get(key, default))

    def set(self, key: str, value) -> None:
        self.data[key] = value
        self.save()

    def update(self, **values) -> None:
        self.data.update(values)
        self.save()


class History:
    MAX_ENTRIES = 2000

    def __init__(self, path: Path) -> None:
        self.path = path
        self.entries: list[dict] = []
        self.load()

    def load(self) -> None:
        try:
            stored = json.loads(self.path.read_text(encoding="utf-8"))
            if isinstance(stored, list):
                self.entries = [e for e in stored if isinstance(e, dict) and e.get("url")]
        except (OSError, ValueError):
            self.entries = []

    def save(self) -> None:
        try:
            _atomic_write(self.path, self.entries[-self.MAX_ENTRIES :])
        except OSError:
            pass

    @staticmethod
    def is_browsable(url: str) -> bool:
        return url.startswith(("http://", "https://")) and not url.startswith(START_URL)

    def add(self, url: str, title: str) -> None:
        if not self.is_browsable(url):
            return
        now = time.time()
        if self.entries:
            last = self.entries[-1]
            if last.get("url") == url and now - float(last.get("time", 0)) < 30:
                last["title"] = title or last.get("title", "")
                last["time"] = now
                self.save()
                return
        self.entries.append({"url": url, "title": title or url, "time": now})
        if len(self.entries) > self.MAX_ENTRIES:
            del self.entries[: len(self.entries) - self.MAX_ENTRIES]
        self.save()

    def recent(self, limit: int = 12) -> list[dict]:
        seen: set[str] = set()
        result: list[dict] = []
        for entry in reversed(self.entries):
            url = entry.get("url", "")
            if not url or url in seen:
                continue
            seen.add(url)
            result.append(entry)
            if len(result) >= limit:
                break
        return result

    def clear(self) -> None:
        self.entries = []
        self.save()


class Bookmarks:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.entries: list[dict] = []
        self.load()

    def load(self) -> None:
        try:
            stored = json.loads(self.path.read_text(encoding="utf-8"))
            if isinstance(stored, list):
                self.entries = [e for e in stored if isinstance(e, dict) and e.get("url")]
        except (OSError, ValueError):
            self.entries = []

    def save(self) -> None:
        try:
            _atomic_write(self.path, self.entries)
        except OSError:
            pass

    def is_bookmarked(self, url: str) -> bool:
        return any(entry.get("url") == url for entry in self.entries)

    def toggle(self, url: str, title: str) -> bool:
        """Toggle the bookmark and return True if it was added."""
        if not url.startswith(("http://", "https://")):
            return False
        for index, entry in enumerate(self.entries):
            if entry.get("url") == url:
                del self.entries[index]
                self.save()
                return False
        self.entries.append({"url": url, "title": title or url, "time": time.time()})
        self.save()
        return True

    def remove(self, url: str) -> None:
        before = len(self.entries)
        self.entries = [entry for entry in self.entries if entry.get("url") != url]
        if len(self.entries) != before:
            self.save()

    def clear(self) -> None:
        self.entries = []
        self.save()
