"""Small custom widgets that make Context feel like Context."""

from __future__ import annotations

from PySide6.QtCore import (
    QEasingCurve,
    QPoint,
    QPropertyAnimation,
    QRect,
    QSize,
    Qt,
    QTimer,
    Signal,
)
from PySide6.QtGui import QColor, QFont, QFontMetrics, QIcon, QPainter, QPen
from PySide6.QtWidgets import (
    QFrame,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QSizePolicy,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from .icons import brand_pixmap, icon


class ElidedLabel(QLabel):
    """A label that shortens its text instead of stretching the layout."""

    def __init__(self, text: str = "", parent: QWidget | None = None) -> None:
        super().__init__(text, parent)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.setMinimumWidth(10)

    def paintEvent(self, event) -> None:  # noqa: N802 (Qt naming)
        painter = QPainter(self)
        painter.setFont(self.font())
        painter.setPen(self.palette().color(self.foregroundRole()))
        metrics = QFontMetrics(self.font())
        elided = metrics.elidedText(self.text(), Qt.TextElideMode.ElideRight, self.width())
        painter.drawText(self.rect(), int(self.alignment()), elided)


class TabItem(QWidget):
    closeRequested = Signal()

    def __init__(self, accent: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._accent = accent
        self._active = False
        self._compact = False
        self.setObjectName("TabItem")
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

        self._layout = QHBoxLayout(self)
        self._layout.setContentsMargins(9, 0, 6, 0)
        self._layout.setSpacing(9)

        self.favicon = QLabel(self)
        self.favicon.setFixedSize(18, 18)
        self.favicon.setScaledContents(True)
        self.favicon.setStyleSheet("background: transparent;")

        self.title = ElidedLabel("New tab", self)
        self.title.setObjectName("TabTitle")

        self.close_button = QToolButton(self)
        self.close_button.setObjectName("TabClose")
        self.close_button.setIcon(icon("close", "#8b93a7", 14))
        self.close_button.setIconSize(QSize(14, 14))
        self.close_button.setFixedSize(22, 22)
        self.close_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.close_button.setToolTip("Close tab")
        self.close_button.clicked.connect(self.closeRequested.emit)

        self._layout.addWidget(self.favicon, 0, Qt.AlignmentFlag.AlignVCenter)
        self._layout.addWidget(self.title, 1, Qt.AlignmentFlag.AlignVCenter)
        self._layout.addWidget(self.close_button, 0, Qt.AlignmentFlag.AlignVCenter)

    # ------------------------------------------------------------------
    def set_title(self, text: str) -> None:
        self.title.setText(text or "New tab")
        self.setToolTip(text or "New tab")

    def set_favicon(self, favicon: QIcon) -> None:
        self.favicon.setPixmap(favicon.pixmap(18, 18))
        self.favicon.setStyleSheet("background: transparent;")

    def set_active(self, active: bool) -> None:
        self._active = active
        self.title.setProperty("active", "true" if active else "false")
        self.title.style().unpolish(self.title)
        self.title.style().polish(self.title)
        self._update_close_visibility()
        self.update()

    def set_accent(self, accent: str) -> None:
        self._accent = accent
        self.update()

    def set_compact(self, compact: bool) -> None:
        self._compact = compact
        self.title.setVisible(not compact)
        if compact:
            self._layout.setContentsMargins(0, 0, 0, 0)
            self._layout.setSpacing(0)
            self.favicon.setFixedSize(20, 20)
            self._layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        else:
            self._layout.setContentsMargins(9, 0, 6, 0)
            self._layout.setSpacing(9)
            self.favicon.setFixedSize(18, 18)
            self._layout.setAlignment(Qt.AlignmentFlag.AlignLeft)
        self._layout.setAlignment(self.favicon, Qt.AlignmentFlag.AlignVCenter)
        self._update_close_visibility()

    def _update_close_visibility(self) -> None:
        self.close_button.setVisible(
            (not self._compact) and (self._active or self.underMouse())
        )

    # ------------------------------------------------------------------
    def enterEvent(self, event) -> None:  # noqa: N802
        self._update_close_visibility()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: N802
        self._update_close_visibility()
        super().leaveEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.MiddleButton:
            self.closeRequested.emit()
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def paintEvent(self, event) -> None:  # noqa: N802
        if self._active and not self._compact:
            painter = QPainter(self)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(self._accent))
            painter.drawRoundedRect(QRect(1, (self.height() - 18) // 2, 3, 18), 1.5, 1.5)
        super().paintEvent(event)


class TitleBar(QWidget):
    minimizeClicked = Signal()
    maximizeClicked = Signal()
    closeClicked = Signal()
    versionClicked = Signal()

    def __init__(self, accent: str, version: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("TitleBar")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setFixedHeight(44)
        self._drag_origin: QPoint | None = None

        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 0, 8, 0)
        layout.setSpacing(9)

        self.logo = QLabel(self)
        self.logo.setPixmap(brand_pixmap(22, accent))
        self.logo.setFixedSize(22, 22)
        self.logo.setStyleSheet("background: transparent;")

        self.brand = QLabel("CONTEXT", self)
        self.brand.setObjectName("Brand")
        brand_font = self.brand.font()
        brand_font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 2.6)
        self.brand.setFont(brand_font)

        self.author = QLabel("by batcoif", self)
        self.author.setObjectName("Author")

        self.version_button = QToolButton(self)
        self.version_button.setObjectName("VersionChip")
        self.version_button.setText(f"v{version}")
        self.version_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.version_button.setToolTip("About Context")
        self.version_button.clicked.connect(self.versionClicked.emit)

        # Tabs can live inline in the title bar (Studio and Flow layouts).
        self.tabs_area = QWidget(self)
        self.tabs_area.setObjectName("TitleTabs")
        self.tabs_area.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred
        )
        self.tabs_layout = QHBoxLayout(self.tabs_area)
        self.tabs_layout.setContentsMargins(0, 0, 8, 0)
        self.tabs_layout.setSpacing(6)

        layout.addWidget(self.logo)
        layout.addWidget(self.brand)
        layout.addWidget(self.author)
        layout.addWidget(self.version_button)
        layout.addWidget(self.tabs_area, 1)

        self.min_button = self._window_button("minimize", "Minimise")
        self.max_button = self._window_button("maximize", "Maximise")
        self.close_button = self._window_button("close", "Close")
        self.close_button.setObjectName("WinClose")
        layout.addWidget(self.min_button)
        layout.addWidget(self.max_button)
        layout.addWidget(self.close_button)

        self.min_button.clicked.connect(self.minimizeClicked.emit)
        self.max_button.clicked.connect(self.maximizeClicked.emit)
        self.close_button.clicked.connect(self.closeClicked.emit)

    def _window_button(self, icon_name: str, tooltip: str) -> QToolButton:
        button = QToolButton(self)
        button.setObjectName("WinButton")
        button.setIcon(icon(icon_name, "#c9d2e3", 15))
        button.setIconSize(button.iconSize())
        button.setFixedSize(38, 28)
        button.setToolTip(tooltip)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        return button

    def set_accent(self, accent: str) -> None:
        self.logo.setPixmap(brand_pixmap(22, accent))

    def set_maximized(self, maximized: bool) -> None:
        self.max_button.setIcon(icon("restore" if maximized else "maximize", "#c9d2e3", 15))
        self.max_button.setToolTip("Restore" if maximized else "Maximise")

    def set_inline_tabs(self, inline: bool) -> None:
        """Give the title bar room for tabs and hide the secondary branding."""
        self.setFixedHeight(52 if inline else 44)
        self.author.setVisible(not inline)
        self.tabs_area.setVisible(True)

    # ------------------------------------------------------------------
    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_origin = event.globalPosition().toPoint()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        if (
            self._drag_origin is not None
            and event.buttons() & Qt.MouseButton.LeftButton
            and (event.globalPosition().toPoint() - self._drag_origin).manhattanLength() >= 5
        ):
            self._drag_origin = None
            handle = self.window().windowHandle()
            if handle is not None:
                handle.startSystemMove()
                event.accept()
                return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        self._drag_origin = None
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_origin = None
            self.maximizeClicked.emit()
            event.accept()
            return
        super().mouseDoubleClickEvent(event)


class ResizeHandle(QWidget):
    """Invisible strip that hands resizing over to the window manager."""

    def __init__(self, parent: QWidget, edges: Qt.Edge, cursor: Qt.CursorShape) -> None:
        super().__init__(parent)
        self._edges = edges
        self.setCursor(cursor)
        self.setMouseTracking(True)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            handle = self.window().windowHandle()
            if handle is not None:
                handle.startSystemResize(self._edges)
            event.accept()
            return
        super().mousePressEvent(event)


class Toast(QFrame):
    """Small transient notification in the corner of the content area."""

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.setObjectName("Toast")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setVisible(False)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(13, 9, 15, 9)
        layout.setSpacing(9)
        self.toast_icon = QLabel(self)
        self.toast_icon.setFixedSize(16, 16)
        self.toast_icon.setScaledContents(True)
        self.text = QLabel(self)
        self.text.setObjectName("ToastText")
        layout.addWidget(self.toast_icon, 0, Qt.AlignmentFlag.AlignVCenter)
        layout.addWidget(self.text, 0, Qt.AlignmentFlag.AlignVCenter)

        self._effect = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(self._effect)
        self._animation = QPropertyAnimation(self._effect, b"opacity", self)
        self._animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._fade_out)

    def show_message(
        self,
        message: str,
        icon_name: str = "info",
        accent: str = "#00e6a8",
        duration: int = 3400,
    ) -> None:
        self.toast_icon.setPixmap(icon(icon_name, accent, 16).pixmap(16, 16))
        self.text.setText(message)
        self.adjustSize()
        self.place()
        self.setVisible(True)
        self.raise_()

        self._animation.stop()
        self._animation.setDuration(150)
        self._animation.setStartValue(0.0)
        self._animation.setEndValue(1.0)
        self._animation.start()
        self._timer.start(duration)

    def place(self) -> None:
        parent = self.parentWidget()
        if parent is None:
            return
        margin = 22
        self.move(
            max(margin, parent.width() - self.width() - margin),
            max(margin, parent.height() - self.height() - margin),
        )

    def _fade_out(self) -> None:
        self._animation.stop()
        self._animation.setDuration(220)
        self._animation.setStartValue(1.0)
        self._animation.setEndValue(0.0)
        self._animation.finished.connect(self._hide_once)
        self._animation.start()

    def _hide_once(self) -> None:
        try:
            self._animation.finished.disconnect(self._hide_once)
        except (RuntimeError, TypeError):
            pass
        self.setVisible(False)
