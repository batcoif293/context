"""The embedded Chromium view and start-page navigation handling."""

from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtCore import QUrl
from PySide6.QtGui import QColor
from PySide6.QtWebEngineCore import QWebEnginePage, QWebEngineProfile, QWebEngineSettings
from PySide6.QtWebEngineWidgets import QWebEngineView

if TYPE_CHECKING:  # pragma: no cover - only for type checkers
    from .window import MainWindow


class ContextPage(QWebEnginePage):
    """Page subclass that routes the start page's internal links to the window."""

    def __init__(
        self,
        profile: QWebEngineProfile,
        controller: "MainWindow",
        view: "ContextView",
    ) -> None:
        super().__init__(profile, view)
        self._controller = controller
        self._view = view

    def javaScriptConsoleMessage(self, level, message, line_number, source_id) -> None:  # noqa: N802
        # Start-page scripts are ours; silence their console output.
        pass

    def acceptNavigationRequest(self, url: QUrl, nav_type, is_main_frame: bool) -> bool:  # noqa: N802
        if is_main_frame and url.host() == "context.start":
            if self._controller.handle_start_navigation(self._view, url):
                return False
        return super().acceptNavigationRequest(url, nav_type, is_main_frame)


class ContextView(QWebEngineView):
    def __init__(
        self,
        profile: QWebEngineProfile,
        controller: "MainWindow",
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._controller = controller
        self._zoom = 1.0

        page = ContextPage(profile, controller, self)
        self.setPage(page)
        page.setBackgroundColor(QColor("#08090c"))

        web_settings = page.settings()
        web_settings.setAttribute(
            QWebEngineSettings.WebAttribute.JavascriptCanOpenWindows, True
        )
        web_settings.setAttribute(
            QWebEngineSettings.WebAttribute.FullScreenSupportEnabled, True
        )
        web_settings.setAttribute(
            QWebEngineSettings.WebAttribute.ScrollAnimatorEnabled, True
        )
        web_settings.setAttribute(
            QWebEngineSettings.WebAttribute.LocalStorageEnabled, True
        )

    # ------------------------------------------------------------------
    def createWindow(self, window_type) -> QWebEngineView:  # noqa: N802
        """Any target=_blank / window.open lands in a real Context tab."""
        return self._controller.create_popup_view()

    # ------------------------------------------------------------------
    def set_zoom(self, factor: float) -> None:
        self._zoom = max(0.25, min(5.0, factor))
        self.setZoomFactor(self._zoom)

    @property
    def zoom(self) -> float:
        return self._zoom

    def load_start_page(self, html: str, start_url: str) -> None:
        self.setHtml(html, QUrl(start_url))
