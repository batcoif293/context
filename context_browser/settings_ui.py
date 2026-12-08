"""The Context settings suite."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QPoint, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
    QColorDialog,
    QComboBox,
    QDialog,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from .config import ACCENTS, SEARCH_ENGINES, VERSION
from .icons import brand_pixmap, icon
from .layout_previews import layout_preview

STARTUP_OPTIONS = [
    ("New tab page", "newtab"),
    ("Open my homepage", "homepage"),
    ("Restore last session", "restore"),
]

LAYOUT_OPTIONS = [
    (
        "Context Default",
        "default",
        "Tabs run down the left rail, with a full side menu for tools.",
    ),
    (
        "Context Studio",
        "studio",
        "Tabs sit inline in the title bar, with a thin icon-only side rail.",
    ),
    (
        "Context Flow",
        "flow",
        "Tabs inline in the title bar, no side rail, and tools in a slim bottom dock.",
    ),
]


class _DragHeader(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._origin: QPoint | None = None

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self._origin = event.globalPosition().toPoint()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        if (
            self._origin is not None
            and event.buttons() & Qt.MouseButton.LeftButton
            and (event.globalPosition().toPoint() - self._origin).manhattanLength() >= 5
        ):
            self._origin = None
            handle = self.window().windowHandle()
            if handle is not None:
                handle.startSystemMove()
                event.accept()
                return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        self._origin = None
        super().mouseReleaseEvent(event)


class LayoutCard(QFrame):
    """A clickable layout choice with a painted mock-up and description."""

    clicked = Signal(str)

    def __init__(
        self,
        value: str,
        title: str,
        description: str,
        preview: QPixmap,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.value = value
        self.setObjectName("LayoutCard")
        self.setProperty("selected", "false")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        row = QHBoxLayout(self)
        row.setContentsMargins(12, 12, 14, 12)
        row.setSpacing(14)

        self.image = QLabel(self)
        self.image.setObjectName("LayoutPreview")
        self.image.setPixmap(preview)
        self.image.setFixedSize(176, 104)
        self.image.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        row.addWidget(self.image, 0, Qt.AlignmentFlag.AlignVCenter)

        text = QVBoxLayout()
        text.setContentsMargins(0, 0, 0, 0)
        text.setSpacing(5)

        name = QLabel(title, self)
        name.setObjectName("LayoutTitle")
        name.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        text.addWidget(name)

        hint = QLabel(description, self)
        hint.setObjectName("Hint")
        hint.setWordWrap(True)
        hint.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        text.addWidget(hint)

        self.badge = QLabel("ACTIVE", self)
        self.badge.setObjectName("AccentChip")
        self.badge.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.badge.hide()
        text.addWidget(self.badge, 0, Qt.AlignmentFlag.AlignLeft)
        text.addStretch(1)
        row.addLayout(text, 1)

    def set_selected(self, selected: bool) -> None:
        self.setProperty("selected", "true" if selected else "false")
        self.style().unpolish(self)
        self.style().polish(self)
        self.badge.setVisible(selected)

    def set_preview(self, preview: QPixmap) -> None:
        self.image.setPixmap(preview)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if (
            event.button() == Qt.MouseButton.LeftButton
            and self.rect().contains(event.position().toPoint())
        ):
            self.clicked.emit(self.value)
            event.accept()
            return
        super().mouseReleaseEvent(event)


class SettingsDialog(QDialog):
    def __init__(self, window, initial_page: int = 0) -> None:
        super().__init__(window)
        self.window_ref = window
        self.settings = window.settings
        self._swatches: list[tuple[QPushButton, str]] = []

        self.setWindowTitle("Context settings")
        self.setWindowFlags(Qt.WindowType.Dialog | Qt.WindowType.FramelessWindowHint)
        self.setWindowModality(Qt.WindowModality.ApplicationModal)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

        available = window.screen().availableGeometry() if window.screen() else None
        width = 920 if available is None else max(680, min(920, available.width() - 80))
        height = 700 if available is None else max(470, min(700, available.height() - 80))
        self.setFixedSize(width, height)

        shell = QFrame(self)
        shell.setObjectName("SettingsShell")
        shell.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        outer = QVBoxLayout(shell)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.addWidget(shell)

        outer.addWidget(self._build_header())
        body = QWidget(shell)
        body_layout = QHBoxLayout(body)
        body_layout.setContentsMargins(0, 0, 0, 0)
        body_layout.setSpacing(0)
        body_layout.addWidget(self._build_nav())
        self.stack = QStackedWidget(body)
        self.pages = [
            self._build_general(),
            self._build_layouts(),
            self._build_appearance(),
            self._build_privacy(),
            self._build_about(),
        ]
        for page in self.pages:
            self.stack.addWidget(page)
        body_layout.addWidget(self.stack, 1)
        outer.addWidget(body, 1)
        outer.addWidget(self._build_footer())

        self.nav.currentRowChanged.connect(self.stack.setCurrentIndex)
        index = max(0, min(int(initial_page), len(self.pages) - 1))
        self.nav.setCurrentRow(index)
        self.stack.setCurrentIndex(index)

        self._center_on_parent()

    # ------------------------------------------------------------------
    # Shell
    # ------------------------------------------------------------------
    def _build_header(self) -> QWidget:
        header = _DragHeader(self)
        header.setObjectName("SettingsHeader")
        header.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        header.setFixedHeight(54)

        layout = QHBoxLayout(header)
        layout.setContentsMargins(20, 0, 10, 0)
        layout.setSpacing(10)

        logo = QLabel(header)
        logo.setPixmap(brand_pixmap(24, str(self.settings.get("accent"))))
        logo.setFixedSize(24, 24)
        logo.setStyleSheet("background: transparent;")
        self.header_logo = logo
        layout.addWidget(logo)

        title = QLabel("Context settings", header)
        title.setObjectName("SectionTitle")
        layout.addWidget(title)

        chip = QLabel(f"v{VERSION}", header)
        chip.setObjectName("AccentChip")
        layout.addWidget(chip, 0, Qt.AlignmentFlag.AlignVCenter)
        layout.addStretch(1)

        close_button = QToolButton(header)
        close_button.setObjectName("WinButton")
        close_button.setIcon(icon("close", "#c9d2e3", 15))
        close_button.setIconSize(QSize(15, 15))
        close_button.setFixedSize(34, 30)
        close_button.setCursor(Qt.CursorShape.PointingHandCursor)
        close_button.setToolTip("Close settings")
        close_button.clicked.connect(self.accept)
        layout.addWidget(close_button)

        return header

    def _build_nav(self) -> QWidget:
        sidebar = QWidget(self)
        sidebar.setObjectName("SettingsSidebar")
        sidebar.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        sidebar.setFixedWidth(198)

        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(8, 14, 8, 12)
        layout.setSpacing(8)

        self.nav = QListWidget(sidebar)
        self.nav.setObjectName("SettingsNav")
        self.nav.setIconSize(QSize(18, 18))
        self.nav.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        entries = [
            ("General", "settings"),
            ("Layouts", "layout"),
            ("Appearance", "palette"),
            ("Privacy", "shield"),
            ("About", "info"),
        ]
        for label, icon_name in entries:
            item = QListWidgetItem(icon(icon_name, "#8b93a7", 18), label)
            item.setSizeHint(QSize(0, 40))
            self.nav.addItem(item)
        layout.addWidget(self.nav, 1)

        note = QLabel("Changes save instantly.", sidebar)
        note.setObjectName("Hint")
        note.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(note)

        version = QLabel(f"Context v{VERSION} · by batcoif", sidebar)
        version.setObjectName("RailVersion")
        version.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(version)

        return sidebar

    def _build_footer(self) -> QWidget:
        footer = QWidget(self)
        footer.setObjectName("SettingsFooter")
        footer.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        footer.setFixedHeight(54)

        layout = QHBoxLayout(footer)
        layout.setContentsMargins(20, 0, 16, 0)
        hint = QLabel("Preferences are stored on this device only.", footer)
        hint.setObjectName("Hint")
        layout.addWidget(hint)
        layout.addStretch(1)

        done = QPushButton("Done", footer)
        done.setObjectName("Primary")
        done.setFixedWidth(96)
        done.clicked.connect(self.accept)
        layout.addWidget(done)
        return footer

    def _center_on_parent(self) -> None:
        parent = self.parentWidget()
        if parent is not None:
            center = parent.frameGeometry().center()
            self.move(
                center.x() - self.width() // 2,
                center.y() - self.height() // 2,
            )

    # ------------------------------------------------------------------
    # Page helpers
    # ------------------------------------------------------------------
    def _page(self, title: str, subtitle: str) -> tuple[QScrollArea, QVBoxLayout]:
        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        content = QWidget(scroll)
        content.setObjectName("SettingsPage")
        layout = QVBoxLayout(content)
        layout.setContentsMargins(28, 22, 28, 28)
        layout.setSpacing(14)

        heading = QLabel(title, content)
        heading.setObjectName("PageTitle")
        layout.addWidget(heading)
        sub = QLabel(subtitle, content)
        sub.setObjectName("PageSubtitle")
        sub.setWordWrap(True)
        layout.addWidget(sub)

        scroll.setWidget(content)
        return scroll, layout

    def _card(self, parent_layout: QVBoxLayout, title: str | None = None) -> QVBoxLayout:
        card = QFrame(parent_layout.parentWidget())
        card.setObjectName("Card")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(16, 14, 16, 16)
        card_layout.setSpacing(11)
        if title:
            label = QLabel(title, card)
            label.setObjectName("CardTitle")
            card_layout.addWidget(label)
        parent_layout.addWidget(card)
        return card_layout

    def _add_field(
        self,
        layout: QVBoxLayout,
        label: str,
        widget: QWidget,
        hint: str | None = None,
    ) -> None:
        wrap = QWidget(layout.parentWidget())
        wrap_layout = QVBoxLayout(wrap)
        wrap_layout.setContentsMargins(0, 0, 0, 0)
        wrap_layout.setSpacing(6)
        field_label = QLabel(label, wrap)
        field_label.setObjectName("FieldLabel")
        wrap_layout.addWidget(field_label)
        wrap_layout.addWidget(widget)
        if hint:
            hint_label = QLabel(hint, wrap)
            hint_label.setObjectName("Hint")
            hint_label.setWordWrap(True)
            wrap_layout.addWidget(hint_label)
        layout.addWidget(wrap)

    def _confirm(self, title: str, text: str) -> bool:
        answer = QMessageBox.question(
            self,
            title,
            text,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        return answer == QMessageBox.StandardButton.Yes

    def _flash(self, button: QPushButton, message: str) -> None:
        if not isinstance(button, QPushButton):
            return
        original = button.text()
        button.setText(message)
        button.setEnabled(False)
        QTimer.singleShot(1500, lambda: (button.setText(original), button.setEnabled(True)))

    # ------------------------------------------------------------------
    # General
    # ------------------------------------------------------------------
    def _build_general(self) -> QWidget:
        page, layout = self._page(
            "General",
            "How Context starts, what it searches with and where downloads go.",
        )

        startup_card = self._card(layout, "On launch")
        self.startup_combo = QComboBox(startup_card.parentWidget())
        for label, value in STARTUP_OPTIONS:
            self.startup_combo.addItem(label, value)
        current = str(self.settings.get("startup"))
        index = max(0, self.startup_combo.findData(current))
        self.startup_combo.setCurrentIndex(index)
        self.startup_combo.currentIndexChanged.connect(self._save_startup)
        self._add_field(startup_card, "When Context opens", self.startup_combo)

        self.homepage_input = QLineEdit(startup_card.parentWidget())
        self.homepage_input.setPlaceholderText("Leave blank for the Context start page")
        self.homepage_input.setText(str(self.settings.get("homepage") or ""))
        self.homepage_input.editingFinished.connect(self._save_homepage)
        self.homepage_input.returnPressed.connect(self._save_homepage)
        self._add_field(
            startup_card,
            "Homepage",
            self.homepage_input,
            "Used by the home button when set. Example: https://example.com",
        )

        search_card = self._card(layout, "Search")
        self.search_combo = QComboBox(search_card.parentWidget())
        self.search_combo.addItems(list(SEARCH_ENGINES.keys()))
        engine = str(self.settings.get("search_engine"))
        self.search_combo.setCurrentText(engine if engine in SEARCH_ENGINES else "DuckDuckGo")
        self.search_combo.currentTextChanged.connect(
            lambda text: self.settings.set("search_engine", text)
        )
        self._add_field(
            search_card,
            "Search engine",
            self.search_combo,
            "Used when you type words instead of an address.",
        )

        downloads_card = self._card(layout, "Downloads")
        row = QWidget(downloads_card.parentWidget())
        row_layout = QHBoxLayout(row)
        row_layout.setContentsMargins(0, 0, 0, 0)
        row_layout.setSpacing(8)
        self.download_dir_input = QLineEdit(row)
        self.download_dir_input.setReadOnly(True)
        self.download_dir_input.setText(str(self.window_ref._download_folder()))
        row_layout.addWidget(self.download_dir_input, 1)
        choose = QPushButton("Choose…", row)
        choose.clicked.connect(self._choose_download_dir)
        row_layout.addWidget(choose)
        reset = QPushButton("Reset", row)
        reset.clicked.connect(self._reset_download_dir)
        row_layout.addWidget(reset)
        downloads_card.addWidget(row)
        hint = QLabel("Downloads always ask where to save, starting in this folder.", downloads_card.parentWidget())
        hint.setObjectName("Hint")
        downloads_card.addWidget(hint)

        layout.addStretch(1)
        return page

    def _save_startup(self, index: int) -> None:
        value = self.startup_combo.itemData(index)
        if value:
            self.settings.set("startup", value)

    def _save_homepage(self) -> None:
        text = self.homepage_input.text().strip()
        self.settings.set("homepage", text)

    def _choose_download_dir(self) -> None:
        folder = QFileDialog.getExistingDirectory(
            self, "Choose downloads folder", self.download_dir_input.text()
        )
        if folder:
            self.settings.set("download_dir", folder)
            self.download_dir_input.setText(folder)

    def _reset_download_dir(self) -> None:
        self.settings.set("download_dir", "")
        self.download_dir_input.setText(str(self.window_ref._download_folder()))

    # ------------------------------------------------------------------
    # Layouts
    # ------------------------------------------------------------------
    def _build_layouts(self) -> QWidget:
        page, layout = self._page(
            "Layouts",
            "Pick where tabs and tools live. Focus works in Studio and Flow; each layout switches instantly and keeps your tabs.",
        )

        layout_card = self._card(layout, "Browser layout")
        self.layout_cards: dict[str, LayoutCard] = {}
        accent = str(self.settings.get("accent"))
        for label, value, description in LAYOUT_OPTIONS:
            card = LayoutCard(
                value,
                label,
                description,
                layout_preview(value, accent, 176, 104),
                layout_card.parentWidget(),
            )
            card.clicked.connect(self._set_layout)
            layout_card.addWidget(card)
            self.layout_cards[value] = card
        self._refresh_layout_choices()
        layout.addStretch(1)
        return page

    def _refresh_layout_choices(self) -> None:
        current = str(self.settings.get("layout") or "default")
        for value, card in self.layout_cards.items():
            card.set_selected(value == current)

    def _set_layout(self, value: str) -> None:
        if value not in ("default", "studio", "flow"):
            return
        self.settings.set("layout", value)
        self.window_ref.apply_layout(save=False)
        self._refresh_layout_choices()
        self._sync_compact_setting()

    def _sync_compact_setting(self) -> None:
        if not hasattr(self, "compact_check"):
            return
        layout = str(self.settings.get("layout") or "default")
        self.compact_check.setEnabled(layout == "default")
        if layout == "studio":
            self.compact_hint.setText(
                "Context Studio always uses a thin, icon-only side rail, so this "
                "option is unavailable. It applies to Context Default."
            )
        elif layout == "flow":
            self.compact_hint.setText(
                "Context Flow has no side menu; its tools live in the bottom dock. "
                "This option applies to Context Default."
            )
        else:
            self.compact_hint.setText("Collapses the sidebar to just tab icons.")

    # ------------------------------------------------------------------
    # Appearance
    # ------------------------------------------------------------------
    def _build_appearance(self) -> QWidget:
        page, layout = self._page(
            "Appearance",
            "A dark room with one loud colour. Make the accent yours.",
        )

        accent_card = self._card(layout, "Accent colour")
        row = QWidget(accent_card.parentWidget())
        row_layout = QHBoxLayout(row)
        row_layout.setContentsMargins(0, 0, 0, 0)
        row_layout.setSpacing(9)

        for name, color in ACCENTS:
            swatch = QPushButton(row)
            swatch.setFixedSize(32, 32)
            swatch.setCursor(Qt.CursorShape.PointingHandCursor)
            swatch.setToolTip(name)
            swatch.clicked.connect(lambda checked=False, value=color: self._set_accent(value))
            row_layout.addWidget(swatch)
            self._swatches.append((swatch, color))

        custom = QPushButton("Custom…", row)
        custom.clicked.connect(self._pick_custom_accent)
        row_layout.addWidget(custom)
        row_layout.addStretch(1)
        accent_card.addWidget(row)
        self._refresh_swatches()

        hint = QLabel(
            "Accent is used for highlights, the active tab, links and the start page.",
            accent_card.parentWidget(),
        )
        hint.setObjectName("Hint")
        hint.setWordWrap(True)
        accent_card.addWidget(hint)

        interface_card = self._card(layout, "Interface")
        self.compact_check = QCheckBox("Compact tab rail", interface_card.parentWidget())
        self.compact_check.setChecked(bool(self.settings.get("compact_rail")))
        self.compact_check.toggled.connect(self._toggle_compact)
        interface_card.addWidget(self.compact_check)
        self.compact_hint = QLabel(
            "Collapses the sidebar to just tab icons.", interface_card.parentWidget()
        )
        self.compact_hint.setObjectName("Hint")
        interface_card.addWidget(self.compact_hint)

        self.clock_check = QCheckBox("Show the clock on the start page", interface_card.parentWidget())
        self.clock_check.setChecked(bool(self.settings.get("show_clock")))
        self.clock_check.toggled.connect(self._toggle_clock)
        interface_card.addWidget(self.clock_check)

        self._sync_compact_setting()
        layout.addStretch(1)
        return page

    def _refresh_swatches(self) -> None:
        selected = str(self.settings.get("accent")).lower()
        for button, color in self._swatches:
            ring = "#ffffff" if color.lower() == selected else "rgba(255,255,255,0.16)"
            button.setStyleSheet(
                "QPushButton {"
                f"background: {color}; border: 2px solid {ring}; border-radius: 15px;"
                "}"
                "QPushButton:hover { border-color: #ffffff; }"
            )

    def _set_accent(self, color: str) -> None:
        self.settings.set("accent", color)
        self.window_ref.apply_appearance()
        self._refresh_swatches()
        self.header_logo.setPixmap(brand_pixmap(24, color))
        if hasattr(self, "about_logo"):
            self.about_logo.setPixmap(brand_pixmap(64, color))
        if hasattr(self, "layout_cards"):
            for value, card in self.layout_cards.items():
                card.set_preview(layout_preview(value, color, 176, 104))

    def _pick_custom_accent(self) -> None:
        current = QColor(str(self.settings.get("accent")))
        chosen = QColorDialog.getColor(current, self, "Choose accent colour")
        if chosen.isValid():
            self._set_accent(chosen.name())

    def _toggle_compact(self, checked: bool) -> None:
        self.settings.set("compact_rail", checked)
        self.window_ref.apply_compact(save=False)

    def _toggle_clock(self, checked: bool) -> None:
        self.settings.set("show_clock", checked)
        self.window_ref.refresh_start_pages()

    # ------------------------------------------------------------------
    # Privacy
    # ------------------------------------------------------------------
    def _build_privacy(self) -> QWidget:
        page, layout = self._page(
            "Privacy",
            "Everything stays on this machine. Clear it whenever you like.",
        )

        history_card = self._card(layout, "History")
        self.history_check = QCheckBox("Save browsing history", history_card.parentWidget())
        self.history_check.setChecked(bool(self.settings.get("save_history")))
        self.history_check.toggled.connect(
            lambda checked: self.settings.set("save_history", checked)
        )
        history_card.addWidget(self.history_check)
        history_hint = QLabel(
            "When off, pages you visit will not be added to history. "
            "The start page uses history for its recents.",
            history_card.parentWidget(),
        )
        history_hint.setObjectName("Hint")
        history_hint.setWordWrap(True)
        history_card.addWidget(history_hint)

        clear_history = QPushButton("Clear history", history_card.parentWidget())
        clear_history.clicked.connect(self._clear_history)
        history_card.addWidget(clear_history)

        data_card = self._card(layout, "Site data")
        data_hint = QLabel(
            "Cookies keep you signed in. The cache keeps pages fast. "
            "Clearing either cannot be undone.",
            data_card.parentWidget(),
        )
        data_hint.setObjectName("Hint")
        data_hint.setWordWrap(True)
        data_card.addWidget(data_hint)

        button_row = QWidget(data_card.parentWidget())
        row_layout = QHBoxLayout(button_row)
        row_layout.setContentsMargins(0, 0, 0, 0)
        row_layout.setSpacing(8)
        cookies = QPushButton("Clear cookies & site data", button_row)
        cookies.clicked.connect(self._clear_cookies)
        cache = QPushButton("Clear cache", button_row)
        cache.clicked.connect(self._clear_cache)
        row_layout.addWidget(cookies)
        row_layout.addWidget(cache)
        row_layout.addStretch(1)
        data_card.addWidget(button_row)

        clear_all = QPushButton("Clear all browsing data", data_card.parentWidget())
        clear_all.setObjectName("Danger")
        clear_all.clicked.connect(self._clear_all)
        data_card.addWidget(clear_all)

        storage_card = self._card(layout, "Storage")
        path = QLabel(str(self.window_ref.data_dir), storage_card.parentWidget())
        path.setObjectName("ValueText")
        path.setWordWrap(True)
        path.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        storage_card.addWidget(path)
        storage_row = QWidget(storage_card.parentWidget())
        storage_layout = QHBoxLayout(storage_row)
        storage_layout.setContentsMargins(0, 0, 0, 0)
        storage_layout.setSpacing(8)
        open_data = QPushButton("Open data folder", storage_row)
        open_data.clicked.connect(self.window_ref.open_data_folder)
        open_docs = QPushButton("Open documentation", storage_row)
        open_docs.clicked.connect(self.window_ref.open_documentation)
        storage_layout.addWidget(open_data)
        storage_layout.addWidget(open_docs)
        storage_layout.addStretch(1)
        storage_card.addWidget(storage_row)

        layout.addStretch(1)
        return page

    def _clear_history(self) -> None:
        if self.window_ref.clear_history(confirm=True):
            self._flash(self.sender(), "History cleared")

    def _clear_cookies(self) -> None:
        if not self._confirm(
            "Clear site data",
            "Clear cookies and visited links for all sites? "
            "You will be signed out of most websites.",
        ):
            return
        self.window_ref.clear_cookies()
        self._flash(self.sender(), "Site data cleared")

    def _clear_cache(self) -> None:
        self.window_ref.clear_cache()
        self._flash(self.sender(), "Cache cleared")

    def _clear_all(self) -> None:
        if not self._confirm(
            "Clear all browsing data",
            "Clear history, cookies, cache and visited links? This cannot be undone.",
        ):
            return
        self.window_ref.clear_all_data()
        self._flash(self.sender(), "All data cleared")

    # ------------------------------------------------------------------
    # About
    # ------------------------------------------------------------------
    def _build_about(self) -> QWidget:
        page, layout = self._page(
            "About",
            "A small, quiet browser that gets out of the way.",
        )

        hero = QWidget(page)
        hero_layout = QHBoxLayout(hero)
        hero_layout.setContentsMargins(0, 4, 0, 4)
        hero_layout.setSpacing(16)

        logo = QLabel(hero)
        logo.setPixmap(brand_pixmap(64, str(self.settings.get("accent"))))
        logo.setFixedSize(64, 64)
        logo.setStyleSheet("background: transparent;")
        self.about_logo = logo
        hero_layout.addWidget(logo)

        text_wrap = QWidget(hero)
        text_layout = QVBoxLayout(text_wrap)
        text_layout.setContentsMargins(0, 0, 0, 0)
        text_layout.setSpacing(4)

        name_row = QWidget(text_wrap)
        name_layout = QHBoxLayout(name_row)
        name_layout.setContentsMargins(0, 0, 0, 0)
        name_layout.setSpacing(10)
        name = QLabel("Context", name_row)
        name.setObjectName("AboutName")
        chip = QLabel(f"v{VERSION}", name_row)
        chip.setObjectName("AccentChip")
        name_layout.addWidget(name)
        name_layout.addWidget(chip, 0, Qt.AlignmentFlag.AlignVCenter)
        name_layout.addStretch(1)
        text_layout.addWidget(name_row)

        tag = QLabel("by batcoif", text_wrap)
        tag.setObjectName("AboutTag")
        text_layout.addWidget(tag)

        body = QLabel(
            "A simple, dark browser built for focus: three switchable layouts, a "
            "page-only focus mode, and settings that stay out of the way. "
            "No accounts, no sync, no telemetry.",
            text_wrap,
        )
        body.setObjectName("AboutBody")
        body.setWordWrap(True)
        text_layout.addWidget(body)

        hero_layout.addWidget(text_wrap, 1)
        layout.addWidget(hero)

        info_card = self._card(layout, "Build")
        self._info_row(info_card, "Version", f"v{VERSION}")
        self._info_row(
            info_card,
            "Layouts",
            "Context Default · Context Studio · Context Flow",
        )
        self._info_row(info_card, "Engine", "Qt WebEngine (Chromium)")
        self._info_row(info_card, "Built with", "Python · PySide6")
        self._info_row(info_card, "Data folder", str(self.window_ref.data_dir))

        button_row = QWidget(page)
        button_layout = QHBoxLayout(button_row)
        button_layout.setContentsMargins(0, 0, 0, 0)
        button_layout.setSpacing(8)
        docs = QPushButton("Open documentation", button_row)
        docs.setObjectName("Primary")
        docs.clicked.connect(self.window_ref.open_documentation)
        folder = QPushButton("Open data folder", button_row)
        folder.clicked.connect(self.window_ref.open_data_folder)
        button_layout.addWidget(docs)
        button_layout.addWidget(folder)
        button_layout.addStretch(1)
        layout.addWidget(button_row)

        layout.addStretch(1)
        return page

    def _info_row(self, layout: QVBoxLayout, key: str, value: str) -> None:
        row = QWidget(layout.parentWidget())
        row_layout = QHBoxLayout(row)
        row_layout.setContentsMargins(0, 0, 0, 0)
        row_layout.setSpacing(12)
        key_label = QLabel(key, row)
        key_label.setObjectName("FieldLabel")
        key_label.setFixedWidth(110)
        value_label = QLabel(value, row)
        value_label.setObjectName("ValueText")
        value_label.setWordWrap(True)
        value_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        row_layout.addWidget(key_label, 0, Qt.AlignmentFlag.AlignTop)
        row_layout.addWidget(value_label, 1)
        layout.addWidget(row)
