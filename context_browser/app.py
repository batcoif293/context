"""Application entry point for Context."""

from __future__ import annotations

import ctypes
import os
import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QFontDatabase, QPalette
from PySide6.QtWebEngineCore import QWebEngineProfile
from PySide6.QtWidgets import QApplication, QMessageBox

from .config import APP_AUTHOR, APP_ID, APP_NAME, VERSION
from .icons import brand_icon
from .storage import UserData
from .theme import accent_text, build_stylesheet
from .window import MainWindow


def _set_windows_app_id() -> None:
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
    except Exception:
        pass


def _build_palette(accent: str) -> QPalette:
    palette = QPalette()
    colors = {
        QPalette.ColorRole.Window: "#08090c",
        QPalette.ColorRole.WindowText: "#e7ecf5",
        QPalette.ColorRole.Base: "#11141b",
        QPalette.ColorRole.AlternateBase: "#151a22",
        QPalette.ColorRole.ToolTipBase: "#1a1f29",
        QPalette.ColorRole.ToolTipText: "#e7ecf5",
        QPalette.ColorRole.Text: "#e7ecf5",
        QPalette.ColorRole.Button: "#11141b",
        QPalette.ColorRole.ButtonText: "#e7ecf5",
        QPalette.ColorRole.BrightText: "#ffffff",
        QPalette.ColorRole.Link: accent,
        QPalette.ColorRole.Highlight: accent,
        QPalette.ColorRole.HighlightedText: accent_text(accent),
        QPalette.ColorRole.PlaceholderText: "#6f7788",
    }
    for role, value in colors.items():
        palette.setColor(role, QColor(value))
    for role in (
        QPalette.ColorRole.WindowText,
        QPalette.ColorRole.Text,
        QPalette.ColorRole.ButtonText,
    ):
        palette.setColor(QPalette.ColorGroup.Disabled, role, QColor("#5b6475"))
    return palette


def _build_font() -> QFont:
    families = set(QFontDatabase.families())
    for family in ("Segoe UI Variable Text", "Segoe UI", "Inter", "Arial"):
        if family in families:
            font = QFont(family)
            break
    else:
        font = QFont()
    font.setPointSize(10)
    return font


def _create_profile(app: QApplication, data: UserData) -> QWebEngineProfile:
    profile = QWebEngineProfile("ContextProfile", app)
    profile.setPersistentStoragePath(str(data.profile_dir))
    profile.setCachePath(str(data.cache_dir))
    profile.setHttpCacheType(QWebEngineProfile.HttpCacheType.DiskHttpCache)
    profile.setPersistentCookiesPolicy(
        QWebEngineProfile.PersistentCookiesPolicy.ForcePersistentCookies
    )
    profile.setHttpUserAgent(profile.httpUserAgent() + f" Context/{VERSION}")
    return profile


def main() -> int:
    _set_windows_app_id()

    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationDisplayName(APP_NAME)
    app.setApplicationVersion(VERSION)
    app.setOrganizationName(APP_AUTHOR)
    app.setOrganizationDomain("batcoif.local")
    app.setStyle("Fusion")

    try:
        data = UserData()
    except Exception as error:  # pragma: no cover - only on broken installs
        QMessageBox.critical(None, "Context", f"Could not prepare the data folder:\n{error}")
        return 1

    accent = str(data.settings.get("accent"))
    app.setPalette(_build_palette(accent))
    app.setFont(_build_font())
    app.setStyleSheet(build_stylesheet(accent))
    app.setWindowIcon(brand_icon(accent))

    profile = _create_profile(app, data)
    docs_path = Path(__file__).resolve().parent.parent / "DOCUMENTATION.md"

    window = MainWindow(
        settings=data.settings,
        history=data.history,
        bookmarks=data.bookmarks,
        profile=profile,
        data_dir=data.data_dir,
        docs_path=docs_path,
    )
    window.show()

    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
