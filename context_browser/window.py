"""The Context main window: custom chrome, tabs and everything wired together."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING
from urllib.parse import quote

from PySide6.QtCore import QEvent, QPoint, QSize, QStandardPaths, Qt, QTimer, QUrl, QUrlQuery
from PySide6.QtGui import (
    QColor,
    QDesktopServices,
    QIcon,
    QKeySequence,
    QShortcut,
)
from PySide6.QtWebEngineCore import (
    QWebEngineDownloadRequest,
    QWebEnginePage,
    QWebEngineProfile,
)
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSizePolicy,
    QStackedWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from .config import SEARCH_ENGINES, START_URL, VERSION
from .icons import DEFAULT_ICON_COLOR, brand_icon, icon, letter_icon
from .startpage import build_start_page
from .storage import Bookmarks, History, Settings
from .theme import accent_text, build_stylesheet
from .web import ContextView
from .widgets import ResizeHandle, TabItem, TitleBar, Toast

if TYPE_CHECKING:  # pragma: no cover
    from .settings_ui import SettingsDialog


@dataclass
class Tab:
    view: ContextView
    item: QListWidgetItem
    widget: TabItem
    title: str = "New tab"
    url: str = ""
    favicon: QIcon | None = None


class MainWindow(QWidget):
    def __init__(
        self,
        settings: Settings,
        history: History,
        bookmarks: Bookmarks,
        profile: QWebEngineProfile,
        data_dir: Path,
        docs_path: Path,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.settings = settings
        self.history = history
        self.bookmarks = bookmarks
        self.profile = profile
        self.data_dir = data_dir
        self.docs_path = docs_path
        self._tabs: list[Tab] = []
        self._closed_tabs: list[tuple[str, str]] = []
        self._downloads: list[QWebEngineDownloadRequest] = []
        self._suspend_switch = False
        self._closing = False
        self._handles: list[tuple[ResizeHandle, str]] = []
        self._focus_mode = False
        self._browser_fullscreen = False
        self._site_fullscreen = False
        self._site_fullscreen_view: ContextView | None = None
        self._site_fullscreen_was_fullscreen = False
        self._pre_fullscreen_state = "normal"
        self._load_in_progress = False

        self.setObjectName("ContextWindow")
        self.setWindowFlags(Qt.WindowType.Window | Qt.WindowType.FramelessWindowHint)
        self.setMinimumSize(920, 620)
        self.setWindowTitle("Context")
        self.setWindowIcon(brand_icon(self._accent()))
        self.setMouseTracking(True)

        self._build_ui()
        self._build_shortcuts()
        self._connect_profile()
        self._restore_window()
        self.apply_layout(save=False)
        self._startup()

    # ------------------------------------------------------------------
    # Construction
    # ------------------------------------------------------------------
    def _build_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        root = QWidget(self)
        root.setObjectName("Root")
        root.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        outer.addWidget(root)

        root_layout = QVBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        self.titlebar = TitleBar(self._accent(), VERSION)
        self.titlebar.minimizeClicked.connect(self.showMinimized)
        self.titlebar.maximizeClicked.connect(self.toggle_maximized)
        self.titlebar.closeClicked.connect(self.close)
        self.titlebar.versionClicked.connect(lambda: self.open_settings(4))

        self.top_new_tab = QToolButton(self.titlebar)
        self.top_new_tab.setObjectName("TopNewTab")
        self.top_new_tab.setIcon(icon("plus", self._accent(), 16))
        self.top_new_tab.setIconSize(QSize(16, 16))
        self.top_new_tab.setFixedSize(30, 30)
        self.top_new_tab.setCursor(Qt.CursorShape.PointingHandCursor)
        self.top_new_tab.setToolTip("New tab  (Ctrl+T)")
        self.top_new_tab.clicked.connect(lambda: self.new_tab())
        self.top_new_tab.hide()
        self.titlebar.tabs_layout.addWidget(
            self.top_new_tab, 0, Qt.AlignmentFlag.AlignVCenter
        )
        root_layout.addWidget(self.titlebar)

        body = QWidget(root)
        body_layout = QHBoxLayout(body)
        body_layout.setContentsMargins(0, 0, 0, 0)
        body_layout.setSpacing(0)

        body_layout.addWidget(self._build_sidebar())

        self.content_host = QWidget(body)
        self.content_host.setObjectName("ContentHost")
        self.content_host.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        content_layout = QVBoxLayout(self.content_host)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)

        self.toolbar = self._build_toolbar()
        content_layout.addWidget(self.toolbar)

        self.load_bar = QProgressBar(self.content_host)
        self.load_bar.setObjectName("LoadBar")
        self.load_bar.setTextVisible(False)
        self.load_bar.setRange(0, 100)
        self.load_bar.setValue(0)
        self.load_bar.setVisible(False)
        content_layout.addWidget(self.load_bar)

        self.find_bar = self._build_find_bar()
        content_layout.addWidget(self.find_bar)

        self.stack = QStackedWidget(self.content_host)
        self.stack.setObjectName("ViewStack")
        content_layout.addWidget(self.stack, 1)

        body_layout.addWidget(self.content_host, 1)
        root_layout.addWidget(body, 1)

        self.bottom_dock = self._build_bottom_dock(root)
        root_layout.addWidget(self.bottom_dock)

        self.toast = Toast(self.content_host)
        self.toast.place()

        # Focus/exit button. A normal child widget cannot sit above Qt WebEngine's
        # native render surface, which would swallow its clicks. A small owned
        # tool window is a real top layer: it floats above the page, keeps its
        # hover styling, and receives every click in its rectangle.
        self.focus_layer = QWidget(
            self,
            Qt.WindowType.Tool
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.NoDropShadowWindowHint,
        )
        self.focus_layer.setObjectName("FocusLayer")
        self.focus_layer.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground, True
        )
        self.focus_layer.setAttribute(
            Qt.WidgetAttribute.WA_ShowWithoutActivating, True
        )
        self.focus_layer.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.focus_layer.setFixedSize(42, 42)

        layer_layout = QVBoxLayout(self.focus_layer)
        layer_layout.setContentsMargins(0, 0, 0, 0)
        layer_layout.setSpacing(0)

        self.focus_back = QToolButton(self.focus_layer)
        self.focus_back.setObjectName("FocusBack")
        self.focus_back.setIcon(icon("back", "#ffffff", 20))
        self.focus_back.setIconSize(QSize(20, 20))
        self.focus_back.setFixedSize(42, 42)
        self.focus_back.setCursor(Qt.CursorShape.PointingHandCursor)
        self.focus_back.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.focus_back.setToolTip("Back · leave focus when there is no history  (Esc)")
        self.focus_back.clicked.connect(self._focus_back_pressed)
        layer_layout.addWidget(self.focus_back)
        self.focus_layer.hide()

        self._build_resize_handles()

    def _build_sidebar(self) -> QWidget:
        self.sidebar = QWidget(self)
        self.sidebar.setObjectName("Sidebar")
        self.sidebar.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.sidebar.setFixedWidth(248)

        layout = QVBoxLayout(self.sidebar)
        layout.setContentsMargins(10, 12, 10, 10)
        layout.setSpacing(7)
        self.sidebar_layout = layout

        self.new_tab_button = QPushButton("New tab", self.sidebar)
        self.new_tab_button.setObjectName("NewTab")
        self.new_tab_button.setIcon(icon("plus", self._accent(), 16))
        self.new_tab_button.setIconSize(QSize(16, 16))
        self.new_tab_button.setFixedHeight(40)
        self.new_tab_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.new_tab_button.clicked.connect(lambda: self.new_tab())
        layout.addWidget(self.new_tab_button)

        self.focus_button = self._rail_button(
            "Focus", "focus", "Focus — just the webpage  (Ctrl+Shift+F)"
        )
        self.focus_button.setObjectName("FocusButton")
        self.focus_button.setIcon(icon("focus", self._accent(), 20))
        self.focus_button.clicked.connect(self.enter_focus_mode)
        self.focus_button.hide()
        layout.addWidget(self.focus_button)

        self.tab_list = QListWidget(self.sidebar)
        self.tab_list.setObjectName("TabList")
        self.tab_list.setVerticalScrollMode(QListWidget.ScrollMode.ScrollPerPixel)
        self.tab_list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.tab_list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tab_list.customContextMenuRequested.connect(self._tab_context_menu)
        self.tab_list.currentRowChanged.connect(self._on_row_changed)
        self.tab_list.viewport().installEventFilter(self)
        layout.addWidget(self.tab_list, 1)

        # Keeps the utility buttons at the bottom of the Studio rail once the
        # tab list has moved up into the title bar.
        self.sidebar_spacer = QWidget(self.sidebar)
        self.sidebar_spacer.setSizePolicy(
            QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding
        )
        self.sidebar_spacer.setAttribute(
            Qt.WidgetAttribute.WA_TransparentForMouseEvents, True
        )
        self.sidebar_spacer.hide()
        layout.addWidget(self.sidebar_spacer, 1)

        self.bookmarks_button = self._rail_button("Bookmarks", "bookmark", "Bookmarks")
        self.history_button = self._rail_button("History", "history", "Browsing history")
        self.downloads_button = self._rail_button("Downloads", "download", "Open downloads folder")
        self.settings_button = self._rail_button("Settings", "settings", "Context settings  (Ctrl+,)")

        self.bookmarks_button.clicked.connect(lambda: self._show_bookmarks_menu(self.bookmarks_button))
        self.history_button.clicked.connect(lambda: self._show_history_menu(self.history_button))
        self.downloads_button.clicked.connect(self.open_downloads_folder)
        self.settings_button.clicked.connect(lambda: self.open_settings(0))

        layout.addWidget(self.bookmarks_button)
        layout.addWidget(self.history_button)
        layout.addWidget(self.downloads_button)
        layout.addWidget(self.settings_button)

        self.version_label = QLabel(f"Context v{VERSION}", self.sidebar)
        self.version_label.setObjectName("RailVersion")
        self.version_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.version_label)

        return self.sidebar

    def _rail_button(self, text: str, icon_name: str, tooltip: str) -> QToolButton:
        button = QToolButton(self.sidebar)
        button.setObjectName("RailButton")
        button.setText(text)
        button.setIcon(icon(icon_name, "#8b93a7", 18))
        button.setIconSize(QSize(18, 18))
        button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        button.setFixedHeight(38)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setToolTip(tooltip)
        button.setProperty("railLabel", text)
        return button

    def _build_toolbar(self) -> QWidget:
        toolbar = QWidget(self.content_host)
        toolbar.setObjectName("Toolbar")
        toolbar.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        toolbar.setFixedHeight(58)

        layout = QHBoxLayout(toolbar)
        layout.setContentsMargins(11, 9, 14, 9)
        layout.setSpacing(4)

        self.back_button = self._tool_button("back", "Back  (Alt+Left)")
        self.forward_button = self._tool_button("forward", "Forward  (Alt+Right)")
        self.reload_button = self._tool_button("reload", "Reload  (Ctrl+R)")
        self.home_button = self._tool_button("home", "Home")

        self.back_button.clicked.connect(self.go_back)
        self.forward_button.clicked.connect(self.go_forward)
        self.reload_button.clicked.connect(self.reload_page)
        self.home_button.clicked.connect(self.go_home)

        layout.addWidget(self.back_button)
        layout.addWidget(self.forward_button)
        layout.addWidget(self.reload_button)
        layout.addWidget(self.home_button)

        self.address_chip = QFrame(toolbar)
        self.address_chip.setObjectName("AddressChip")
        self.address_chip.setFixedHeight(40)
        self.address_chip.setProperty("focused", "false")
        chip_layout = QHBoxLayout(self.address_chip)
        chip_layout.setContentsMargins(13, 0, 6, 0)
        chip_layout.setSpacing(8)

        self.security_icon = QLabel(self.address_chip)
        self.security_icon.setFixedSize(16, 16)
        self.security_icon.setPixmap(icon("globe", "#8b93a7", 16).pixmap(16, 16))
        self.security_icon.setStyleSheet("background: transparent;")
        chip_layout.addWidget(self.security_icon, 0, Qt.AlignmentFlag.AlignVCenter)

        self.address = QLineEdit(self.address_chip)
        self.address.setObjectName("AddressInput")
        self.address.setPlaceholderText("Search or enter an address")
        self.address.setClearButtonEnabled(False)
        self.address.returnPressed.connect(self._on_address_entered)
        self.address.installEventFilter(self)
        chip_layout.addWidget(self.address, 1)

        self.star_button = QToolButton(self.address_chip)
        self.star_button.setObjectName("AddressStar")
        self.star_button.setIcon(icon("star", "#8b93a7", 16))
        self.star_button.setIconSize(QSize(16, 16))
        self.star_button.setFixedSize(28, 28)
        self.star_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.star_button.setToolTip("Bookmark this page  (Ctrl+D)")
        self.star_button.clicked.connect(self.toggle_bookmark)
        chip_layout.addWidget(self.star_button, 0, Qt.AlignmentFlag.AlignVCenter)

        layout.addWidget(self.address_chip, 1)

        self.menu_button = self._tool_button("menu", "Context menu")
        self.menu_button.setFixedSize(40, 40)
        self.menu_button.clicked.connect(self._show_main_menu)
        layout.addWidget(self.menu_button)

        return toolbar

    def _tool_button(self, icon_name: str, tooltip: str) -> QToolButton:
        button = QToolButton(self.content_host)
        button.setObjectName("ToolButton")
        button.setIcon(icon(icon_name, DEFAULT_ICON_COLOR, 20))
        button.setIconSize(QSize(20, 20))
        button.setFixedSize(36, 36)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setToolTip(tooltip)
        return button

    def _build_bottom_dock(self, parent: QWidget) -> QWidget:
        dock = QWidget(parent)
        dock.setObjectName("BottomDock")
        dock.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        dock.setFixedHeight(48)
        dock.hide()

        layout = QHBoxLayout(dock)
        layout.setContentsMargins(10, 6, 12, 6)
        layout.setSpacing(4)

        self.dock_new_tab = self._dock_button(dock, "plus", "New tab  (Ctrl+T)")
        self.dock_new_tab.setIcon(icon("plus", self._accent(), 18))
        self.dock_new_tab.clicked.connect(lambda: self.new_tab())
        layout.addWidget(self.dock_new_tab)

        divider = QFrame(dock)
        divider.setObjectName("DockDivider")
        divider.setFixedSize(1, 22)
        layout.addWidget(divider)

        self.dock_bookmarks_button = self._dock_button(dock, "bookmark", "Bookmarks")
        self.dock_history_button = self._dock_button(dock, "history", "Browsing history")
        self.dock_downloads_button = self._dock_button(
            dock, "download", "Open downloads folder"
        )
        self.dock_focus_button = self._dock_button(
            dock, "focus", "Focus — just the webpage  (Ctrl+Shift+F)"
        )
        self.dock_settings_button = self._dock_button(
            dock, "settings", "Context settings  (Ctrl+,)"
        )

        self.dock_bookmarks_button.clicked.connect(
            lambda: self._show_bookmarks_menu(self.dock_bookmarks_button)
        )
        self.dock_history_button.clicked.connect(
            lambda: self._show_history_menu(self.dock_history_button)
        )
        self.dock_downloads_button.clicked.connect(self.open_downloads_folder)
        self.dock_focus_button.clicked.connect(self.enter_focus_mode)
        self.dock_settings_button.clicked.connect(lambda: self.open_settings(0))

        for button in (
            self.dock_bookmarks_button,
            self.dock_history_button,
            self.dock_downloads_button,
            self.dock_focus_button,
            self.dock_settings_button,
        ):
            layout.addWidget(button)

        layout.addStretch(1)
        self.dock_version = QLabel(f"Context v{VERSION}", dock)
        self.dock_version.setObjectName("DockVersion")
        layout.addWidget(self.dock_version)
        return dock

    def _dock_button(self, parent: QWidget, icon_name: str, tooltip: str) -> QToolButton:
        button = QToolButton(parent)
        button.setObjectName("DockButton")
        button.setIcon(icon(icon_name, "#8b93a7", 18))
        button.setIconSize(QSize(18, 18))
        button.setFixedSize(32, 32)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setToolTip(tooltip)
        return button

    def _build_find_bar(self) -> QWidget:
        bar = QWidget(self.content_host)
        bar.setObjectName("FindBar")
        bar.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        bar.setFixedHeight(44)
        bar.setVisible(False)

        layout = QHBoxLayout(bar)
        layout.setContentsMargins(14, 6, 10, 6)
        layout.setSpacing(8)

        search_icon = QLabel(bar)
        search_icon.setPixmap(icon("search", "#8b93a7", 15).pixmap(15, 15))
        search_icon.setStyleSheet("background: transparent;")
        layout.addWidget(search_icon)

        self.find_input = QLineEdit(bar)
        self.find_input.setObjectName("FindInput")
        self.find_input.setPlaceholderText("Find in page")
        self.find_input.setFixedWidth(280)
        self.find_input.textChanged.connect(lambda _text: self._run_find())
        self.find_input.returnPressed.connect(lambda: self._run_find())
        self.find_input.installEventFilter(self)
        layout.addWidget(self.find_input)

        self.find_count = QLabel("", bar)
        self.find_count.setObjectName("FindCount")
        layout.addWidget(self.find_count)
        layout.addStretch(1)

        self.find_prev_button = self._small_button("up", "Previous match  (Shift+Enter)")
        self.find_next_button = self._small_button("down", "Next match  (Enter)")
        self.find_close_button = self._small_button("close", "Close find bar  (Esc)")
        self.find_prev_button.clicked.connect(lambda: self._run_find(backward=True))
        self.find_next_button.clicked.connect(lambda: self._run_find())
        self.find_close_button.clicked.connect(self.hide_find_bar)
        layout.addWidget(self.find_prev_button)
        layout.addWidget(self.find_next_button)
        layout.addWidget(self.find_close_button)

        return bar

    def _small_button(self, icon_name: str, tooltip: str) -> QToolButton:
        button = QToolButton(self)
        button.setObjectName("ToolButton")
        button.setIcon(icon(icon_name, "#aab3c5", 16))
        button.setIconSize(QSize(16, 16))
        button.setFixedSize(30, 30)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setToolTip(tooltip)
        return button

    def _build_resize_handles(self) -> None:
        specs = [
            ("tl", Qt.Edge.TopEdge | Qt.Edge.LeftEdge, Qt.CursorShape.SizeFDiagCursor),
            ("t", Qt.Edge.TopEdge, Qt.CursorShape.SizeVerCursor),
            ("tr", Qt.Edge.TopEdge | Qt.Edge.RightEdge, Qt.CursorShape.SizeBDiagCursor),
            ("l", Qt.Edge.LeftEdge, Qt.CursorShape.SizeHorCursor),
            ("r", Qt.Edge.RightEdge, Qt.CursorShape.SizeHorCursor),
            ("bl", Qt.Edge.BottomEdge | Qt.Edge.LeftEdge, Qt.CursorShape.SizeBDiagCursor),
            ("b", Qt.Edge.BottomEdge, Qt.CursorShape.SizeVerCursor),
            ("br", Qt.Edge.BottomEdge | Qt.Edge.RightEdge, Qt.CursorShape.SizeFDiagCursor),
        ]
        for name, edges, cursor in specs:
            handle = ResizeHandle(self, edges, cursor)
            self._handles.append((handle, name))

    def _build_shortcuts(self) -> None:
        shortcuts = {
            "Ctrl+T": lambda: self.new_tab(),
            "Ctrl+W": self.close_current_tab,
            "Ctrl+Shift+T": self.reopen_closed_tab,
            "Ctrl+L": self.focus_address,
            "Alt+D": self.focus_address,
            "Ctrl+R": self.reload_page,
            "F5": self.reload_page,
            "Ctrl+Shift+R": self.hard_reload,
            "Alt+Left": self.go_back,
            "Alt+Right": self.go_forward,
            "Ctrl+Tab": self.next_tab,
            "Ctrl+Shift+Tab": self.previous_tab,
            "Ctrl+D": self.toggle_bookmark,
            "Ctrl+H": lambda: self._show_history_menu(self.history_button),
            "Ctrl+J": self.open_downloads_folder,
            "Ctrl+,": lambda: self.open_settings(0),
            "Ctrl+=": self.zoom_in,
            "Ctrl+-": self.zoom_out,
            "Ctrl+0": self.zoom_reset,
            "Ctrl+F": self.show_find_bar,
            "F11": self.toggle_fullscreen,
            "Ctrl+Shift+F": self.enter_focus_mode,
            "Escape": self._escape,
            "Ctrl+Q": self.close,
            "Ctrl+Shift+Delete": lambda: self.open_settings(3),
            "Ctrl+1": lambda: self.select_tab(0),
            "Ctrl+2": lambda: self.select_tab(1),
            "Ctrl+3": lambda: self.select_tab(2),
            "Ctrl+4": lambda: self.select_tab(3),
            "Ctrl+5": lambda: self.select_tab(4),
            "Ctrl+6": lambda: self.select_tab(5),
            "Ctrl+7": lambda: self.select_tab(6),
            "Ctrl+8": lambda: self.select_tab(7),
            "Ctrl+9": self.select_last_tab,
        }
        self._shortcuts: list[QShortcut] = []
        for sequence, callback in shortcuts.items():
            shortcut = QShortcut(QKeySequence(sequence), self)
            shortcut.activated.connect(callback)
            self._shortcuts.append(shortcut)

        close_find = QShortcut(QKeySequence("Escape"), self.find_bar)
        close_find.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        close_find.activated.connect(self.hide_find_bar)
        self._shortcuts.append(close_find)

    def _connect_profile(self) -> None:
        self.profile.downloadRequested.connect(self._on_download_requested)

    # ------------------------------------------------------------------
    # Appearance / window state
    # ------------------------------------------------------------------
    def _accent(self) -> str:
        return str(self.settings.get("accent"))

    def apply_appearance(self) -> None:
        app = QApplication.instance()
        if app is not None:
            app.setStyleSheet(build_stylesheet(self._accent()))
        accent = self._accent()
        self.setWindowIcon(brand_icon(accent))
        self.titlebar.set_accent(accent)
        self.new_tab_button.setIcon(icon("plus", accent, 16))
        self.top_new_tab.setIcon(icon("plus", accent, 16))
        self.focus_button.setIcon(icon("focus", accent, 20))
        self.dock_new_tab.setIcon(icon("plus", accent, 18))
        self.dock_focus_button.setIcon(icon("focus", accent, 18))
        for tab in self._tabs:
            tab.widget.set_accent(accent)
            if tab.favicon is None:
                self._apply_fallback_icon(tab)
        self._update_star()
        self._update_security_icon()
        self._update_focus_back_state()
        self.refresh_start_pages()

    def _layout_name(self) -> str:
        value = str(self.settings.get("layout"))
        return value if value in ("studio", "flow") else "default"

    def _is_studio(self) -> bool:
        return self._layout_name() == "studio"

    def _is_flow(self) -> bool:
        return self._layout_name() == "flow"

    def _inline_tabs(self) -> bool:
        return self._layout_name() in ("studio", "flow")

    def _focus_available(self) -> bool:
        return self._inline_tabs()

    def _compact_active(self) -> bool:
        return bool(self.settings.get("compact_rail")) and self._layout_name() == "default"

    def _tab_item_hint(self) -> QSize:
        if self._inline_tabs():
            return QSize(186, 36)
        return QSize(0, 42 if self._compact_active() else 46)

    def apply_layout(self, save: bool = True) -> None:
        layout = self._layout_name()
        if save:
            self.settings.set("layout", layout)
        if self._focus_mode and layout == "default":
            self.exit_focus_mode()

        self.titlebar.set_inline_tabs(self._inline_tabs())
        self._place_tab_list()
        self._configure_tab_list()
        self._style_sidebar()
        self._resize_tabs()
        self._update_chrome_visibility()

    def _place_tab_list(self) -> None:
        """Move the one tab list between the sidebar and the title bar."""
        if self._inline_tabs():
            if self.tab_list.parentWidget() is not self.titlebar.tabs_area:
                self.sidebar_layout.removeWidget(self.tab_list)
                self.titlebar.tabs_layout.insertWidget(
                    1, self.tab_list, 1, Qt.AlignmentFlag.AlignVCenter
                )
        else:
            if self.tab_list.parentWidget() is not self.sidebar:
                self.titlebar.tabs_layout.removeWidget(self.tab_list)
                self.sidebar_layout.insertWidget(2, self.tab_list, 1)
        # Reparenting hides a widget; the layout will place it, but show it now
        # so the first switch into an inline layout is not a blank title bar.
        self.tab_list.show()
        self.tab_list.updateGeometry()

    def _configure_tab_list(self) -> None:
        inline = self._inline_tabs()
        if inline:
            self.tab_list.setViewMode(QListWidget.ViewMode.IconMode)
            self.tab_list.setFlow(QListWidget.Flow.LeftToRight)
            self.tab_list.setWrapping(False)
            self.tab_list.setResizeMode(QListWidget.ResizeMode.Adjust)
            self.tab_list.setMovement(QListWidget.Movement.Static)
            self.tab_list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
            self.tab_list.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            self.tab_list.setHorizontalScrollMode(QListWidget.ScrollMode.ScrollPerPixel)
            self.tab_list.setFixedHeight(42)
            self.tab_list.setProperty("inline", "true")
        else:
            self.tab_list.setViewMode(QListWidget.ViewMode.ListMode)
            self.tab_list.setFlow(QListWidget.Flow.TopToBottom)
            self.tab_list.setWrapping(False)
            self.tab_list.setResizeMode(QListWidget.ResizeMode.Adjust)
            self.tab_list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            self.tab_list.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
            self.tab_list.setVerticalScrollMode(QListWidget.ScrollMode.ScrollPerPixel)
            self.tab_list.setMinimumHeight(0)
            self.tab_list.setMaximumHeight(16777215)
            self.tab_list.setProperty("inline", "false")
        self.tab_list.style().unpolish(self.tab_list)
        self.tab_list.style().polish(self.tab_list)

    def _style_sidebar(self) -> None:
        layout = self._layout_name()
        studio = layout == "studio"
        flow = layout == "flow"
        compact = self._compact_active()
        icon_only = studio or flow or compact

        if studio:
            self.sidebar.setFixedWidth(54)
            self.sidebar_layout.setContentsMargins(7, 10, 7, 8)
            self.new_tab_button.hide()
            self.focus_button.show()
            self.top_new_tab.show()
        elif flow:
            self.sidebar.setFixedWidth(54)
            self.sidebar_layout.setContentsMargins(7, 10, 7, 8)
            self.new_tab_button.hide()
            self.focus_button.hide()
            self.top_new_tab.show()
        else:
            self.sidebar.setFixedWidth(78 if compact else 248)
            self.sidebar_layout.setContentsMargins(10, 12, 10, 10)
            self.new_tab_button.show()
            self.focus_button.hide()
            self.top_new_tab.hide()

        self.sidebar_spacer.setVisible(studio)
        self.new_tab_button.setText("" if compact else "New tab")
        self.new_tab_button.setToolTip("New tab" if compact else "")
        self.version_label.setVisible(not icon_only)

        for button in (
            self.bookmarks_button,
            self.history_button,
            self.downloads_button,
            self.settings_button,
        ):
            button.setToolButtonStyle(
                Qt.ToolButtonStyle.ToolButtonIconOnly
                if icon_only
                else Qt.ToolButtonStyle.ToolButtonTextBesideIcon
            )
            label = button.property("railLabel")
            button.setText("" if icon_only else str(label or ""))

        self.focus_button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
        self.focus_button.setText("")

    def _resize_tabs(self) -> None:
        compact = self._compact_active()
        hint = self._tab_item_hint()
        for tab in self._tabs:
            tab.item.setSizeHint(hint)
            tab.widget.set_compact(compact)
        # After a layout move or a size-hint change, QListWidget keeps the old
        # icon-mode geometry until it is asked to relayout. Without this, extra
        # inline tabs stay at their old sidebar coordinates and appear missing.
        self.tab_list.doItemsLayout()

    def apply_compact(self, save: bool = True) -> None:
        if save:
            self.settings.set("compact_rail", bool(self.settings.get("compact_rail")))
        self._style_sidebar()
        self._resize_tabs()

    def refresh_start_pages(self) -> None:
        for tab in self._tabs:
            if tab.url.startswith(START_URL):
                self._load_start(tab)

    def _restore_window(self) -> None:
        window = self.settings.get("window", {})
        try:
            width = int(window.get("w", 1280))
            height = int(window.get("h", 820))
        except (TypeError, ValueError):
            width, height = 1280, 820
        self.resize(max(920, width), max(620, height))
        if window.get("max"):
            self.setWindowState(Qt.WindowState.WindowMaximized)

    def _save_window_state(self) -> None:
        geometry = self.normalGeometry() if self.isMaximized() or self.isFullScreen() else self.geometry()
        self.settings.set(
            "window",
            {"w": geometry.width(), "h": geometry.height(), "max": self.isMaximized()},
        )

    def toggle_maximized(self) -> None:
        if self.isMaximized():
            self.showNormal()
        else:
            self.showMaximized()

    def changeEvent(self, event) -> None:  # noqa: N802
        super().changeEvent(event)
        if event.type() == QEvent.Type.WindowStateChange:
            self.titlebar.set_maximized(self.isMaximized())
            self._position_handles()

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        self._position_handles()
        if hasattr(self, "focus_layer") and self.focus_layer.isVisible():
            self._position_focus_back()
        if hasattr(self, "toast") and self.toast.isVisible():
            self.toast.place()

    def moveEvent(self, event) -> None:  # noqa: N802
        super().moveEvent(event)
        if hasattr(self, "focus_layer") and self.focus_layer.isVisible():
            self._position_focus_back()

    def _position_handles(self) -> None:
        width, height = self.width(), self.height()
        border, corner = 5, 10
        visible = not (self.isMaximized() or self.isFullScreen())
        for handle, name in self._handles:
            handle.setVisible(visible)
            if not visible:
                continue
            if name == "tl":
                handle.setGeometry(0, 0, corner, corner)
            elif name == "t":
                handle.setGeometry(corner, 0, max(0, width - 2 * corner), border)
            elif name == "tr":
                handle.setGeometry(width - corner, 0, corner, corner)
            elif name == "l":
                handle.setGeometry(0, corner, border, max(0, height - 2 * corner))
            elif name == "r":
                handle.setGeometry(width - border, corner, border, max(0, height - 2 * corner))
            elif name == "bl":
                handle.setGeometry(0, height - corner, corner, corner)
            elif name == "b":
                handle.setGeometry(corner, height - border, max(0, width - 2 * corner), border)
            elif name == "br":
                handle.setGeometry(width - corner, height - corner, corner, corner)
            handle.raise_()

    # ------------------------------------------------------------------
    # Tab management
    # ------------------------------------------------------------------
    def current_tab(self) -> Tab | None:
        row = self.tab_list.currentRow()
        if 0 <= row < len(self._tabs):
            return self._tabs[row]
        return None

    def new_tab(self, url: str | None = None, switch: bool = True) -> Tab:
        view = ContextView(self.profile, self)
        widget = TabItem(self._accent())
        item = QListWidgetItem()
        item.setSizeHint(self._tab_item_hint())

        tab = Tab(view=view, item=item, widget=widget)
        self._tabs.append(tab)
        self.stack.addWidget(view)

        self._suspend_switch = True
        self.tab_list.addItem(item)
        self.tab_list.setItemWidget(item, widget)
        self._suspend_switch = False

        widget.set_compact(self._compact_active())
        widget.closeRequested.connect(lambda t=tab: self.close_tab(t))
        view.titleChanged.connect(lambda title, t=tab: self._on_title_changed(t, title))
        view.urlChanged.connect(lambda changed, t=tab: self._on_url_changed(t, changed))
        view.iconChanged.connect(lambda changed, t=tab: self._on_icon_changed(t, changed))
        view.loadStarted.connect(lambda t=tab: self._on_load_started(t))
        view.loadProgress.connect(lambda value, t=tab: self._on_load_progress(t, value))
        view.loadFinished.connect(lambda ok, t=tab: self._on_load_finished(t, ok))
        view.page().findTextFinished.connect(
            lambda result, t=tab: self._on_find_finished(t, result)
        )
        view.page().fullScreenRequested.connect(
            lambda request, t=tab: self._on_fullscreen_requested(t, request)
        )

        self._apply_fallback_icon(tab)

        if url is None:
            self._load_start(tab)
        else:
            view.setUrl(QUrl(url) if isinstance(url, str) else url)

        if switch:
            index = self._tabs.index(tab)
            self.tab_list.setCurrentRow(index)
            self._on_row_changed(index)
            view.setFocus()
        return tab

    def create_popup_view(self) -> ContextView:
        tab = self.new_tab("about:blank", switch=True)
        return tab.view

    def _load_start(self, tab: Tab) -> None:
        accent = self._accent()
        color = QColor(accent)
        html = build_start_page(
            accent=accent,
            accent_text_color=accent_text(accent),
            accent_rgb=f"{color.red()},{color.green()},{color.blue()}",
            history=self.history.recent(8),
            show_clock=bool(self.settings.get("show_clock")),
            version=VERSION,
        )
        tab.title = "New tab"
        tab.widget.set_title("New tab")
        tab.view.load_start_page(html, START_URL)

    def close_current_tab(self) -> None:
        tab = self.current_tab()
        if tab is not None:
            self.close_tab(tab)

    def close_tab(self, tab: Tab) -> None:
        if tab not in self._tabs or self._closing:
            return
        index = self._tabs.index(tab)
        was_current = self.current_tab() is tab
        if tab.url.startswith(("http://", "https://")) and not tab.url.startswith(START_URL):
            self._closed_tabs.append((tab.url, tab.title))
            self._closed_tabs = self._closed_tabs[-20:]

        if self._site_fullscreen_view is tab.view:
            self._end_site_fullscreen()

        self._suspend_switch = True
        self.tab_list.takeItem(index)
        self.stack.removeWidget(tab.view)
        self._tabs.remove(tab)
        self._suspend_switch = False

        tab.view.stop()
        tab.view.deleteLater()

        if not self._tabs:
            self.new_tab()
            return
        if was_current:
            new_row = min(index, len(self._tabs) - 1)
            self.tab_list.setCurrentRow(new_row)
            self._on_row_changed(new_row)
        else:
            self._on_row_changed(self.tab_list.currentRow())

    def reopen_closed_tab(self) -> None:
        if not self._closed_tabs:
            self.toast.show_message("No recently closed tabs", "info", self._accent())
            return
        url, _title = self._closed_tabs.pop()
        self.new_tab(url)

    def _on_row_changed(self, row: int) -> None:
        if self._suspend_switch:
            return
        if not (0 <= row < len(self._tabs)):
            return
        tab = self._tabs[row]
        self.stack.setCurrentWidget(tab.view)
        for other in self._tabs:
            other.widget.set_active(other is tab)
        self.tab_list.scrollToItem(tab.item, QListWidget.ScrollHint.EnsureVisible)
        self._sync_chrome()

    def switch_tab(self, row: int) -> None:
        if 0 <= row < len(self._tabs):
            self.tab_list.setCurrentRow(row)

    def select_tab(self, index: int) -> None:
        self.switch_tab(index)

    def select_last_tab(self) -> None:
        if self._tabs:
            self.switch_tab(len(self._tabs) - 1)

    def next_tab(self) -> None:
        if not self._tabs:
            return
        row = (self.tab_list.currentRow() + 1) % len(self._tabs)
        self.switch_tab(row)

    def previous_tab(self) -> None:
        if not self._tabs:
            return
        row = (self.tab_list.currentRow() - 1) % len(self._tabs)
        self.switch_tab(row)

    def _tab_context_menu(self, position: QPoint) -> None:
        item = self.tab_list.itemAt(position)
        if item is None:
            return
        row = self.tab_list.row(item)
        if not (0 <= row < len(self._tabs)):
            return
        tab = self._tabs[row]
        menu = QMenu(self)
        close_action = menu.addAction("Close tab")
        close_action.triggered.connect(lambda: self.close_tab(tab))
        duplicate_action = menu.addAction("Duplicate tab")
        duplicate_action.triggered.connect(lambda: self.new_tab(tab.url))
        others = menu.addAction("Close other tabs")
        others.triggered.connect(lambda: self._close_other_tabs(tab))
        new_action = menu.addAction("New tab")
        new_action.triggered.connect(lambda: self.new_tab())
        menu.exec(self.tab_list.viewport().mapToGlobal(position))

    def _close_other_tabs(self, keep: Tab) -> None:
        for tab in list(self._tabs):
            if tab is not keep:
                self.close_tab(tab)

    # ------------------------------------------------------------------
    # View events
    # ------------------------------------------------------------------
    def _on_title_changed(self, tab: Tab, title: str) -> None:
        if tab.url.startswith(START_URL):
            tab.title = "New tab"
        else:
            tab.title = (title or "Untitled").strip() or "Untitled"
        tab.widget.set_title(tab.title)
        if self.current_tab() is tab:
            self.setWindowTitle(f"{tab.title} — Context")

    def _on_url_changed(self, tab: Tab, url: QUrl) -> None:
        tab.url = url.toString()
        if tab.favicon is None:
            self._apply_fallback_icon(tab)
        if self.current_tab() is tab:
            self._sync_chrome()

    def _on_icon_changed(self, tab: Tab, icon_changed: QIcon) -> None:
        if icon_changed.isNull():
            tab.favicon = None
            self._apply_fallback_icon(tab)
            return
        tab.favicon = icon_changed
        tab.widget.set_favicon(icon_changed)

    def _apply_fallback_icon(self, tab: Tab) -> None:
        if tab.url.startswith(START_URL) or not tab.url:
            tab.widget.set_favicon(QIcon(brand_icon(self._accent())))
            return
        host = QUrl(tab.url).host()
        tab.widget.set_favicon(letter_icon(host or "•", self._accent(), 18))

    def _on_load_started(self, tab: Tab) -> None:
        self._load_in_progress = True
        if self.current_tab() is tab:
            self.load_bar.setValue(0)
            self.load_bar.setVisible(not self._chrome_hidden())

    def _on_load_progress(self, tab: Tab, value: int) -> None:
        self._load_in_progress = value < 100
        if self.current_tab() is tab:
            self.load_bar.setValue(value)
            self.load_bar.setVisible(value < 100 and not self._chrome_hidden())

    def _on_load_finished(self, tab: Tab, ok: bool) -> None:
        self._load_in_progress = False
        if self.current_tab() is tab:
            self.load_bar.setVisible(False)
            self.load_bar.setValue(0)
            self._sync_chrome()
        if ok and bool(self.settings.get("save_history")):
            if not tab.url.startswith(START_URL):
                self.history.add(tab.url, tab.title)

    def _on_find_finished(self, tab: Tab, result) -> None:
        if self.current_tab() is not tab or not self.find_bar.isVisible():
            return
        try:
            total = int(result.numberOfMatches())
            active = int(result.activeMatch())
        except (AttributeError, TypeError):
            return
        if total <= 0:
            self.find_count.setText("No matches")
        else:
            self.find_count.setText(f"{active + 1} of {total}")

    def _sync_chrome(self) -> None:
        tab = self.current_tab()
        if tab is None:
            return
        self.stack.setCurrentWidget(tab.view)
        is_start = tab.url.startswith(START_URL) or tab.url in ("", "about:blank")
        self.address.blockSignals(True)
        if is_start:
            self.address.setText("")
            self.address.setPlaceholderText("Search or enter an address")
        else:
            self.address.setText(tab.url)
            self.address.setPlaceholderText("Search or enter an address")
        self.address.blockSignals(False)

        history = tab.view.history()
        self.back_button.setEnabled(history.canGoBack())
        self.forward_button.setEnabled(history.canGoForward())
        self.back_button.setIcon(
            icon("back", DEFAULT_ICON_COLOR if history.canGoBack() else "#495162", 20)
        )
        self.forward_button.setIcon(
            icon("forward", DEFAULT_ICON_COLOR if history.canGoForward() else "#495162", 20)
        )
        self.setWindowTitle(f"{tab.title} — Context" if tab.title else "Context")
        self._update_star()
        self._update_security_icon()
        self._update_focus_back_state()

    def _update_star(self) -> None:
        tab = self.current_tab()
        url = tab.url if tab else ""
        bookmarked = self.bookmarks.is_bookmarked(url)
        enabled = url.startswith(("http://", "https://")) and not url.startswith(START_URL)
        self.star_button.setEnabled(enabled)
        if bookmarked:
            self.star_button.setIcon(icon("star-filled", self._accent(), 16))
            self.star_button.setToolTip("Remove bookmark  (Ctrl+D)")
        else:
            self.star_button.setIcon(icon("star", "#8b93a7", 16))
            self.star_button.setToolTip("Bookmark this page  (Ctrl+D)")

    def _update_security_icon(self) -> None:
        tab = self.current_tab()
        url = QUrl(tab.url) if tab else QUrl()
        is_start = bool(tab and tab.url.startswith(START_URL))
        if is_start:
            self.security_icon.setPixmap(icon("search", "#8b93a7", 16).pixmap(16, 16))
            self.security_icon.setToolTip("Context start page")
            return
        secure = url.scheme() == "https"
        self.security_icon.setPixmap(
            icon("lock" if secure else "globe", self._accent() if secure else "#8b93a7", 16).pixmap(16, 16)
        )
        self.security_icon.setToolTip(
            "Connection is secure (HTTPS)" if secure else "Not a secure connection"
        )

    # ------------------------------------------------------------------
    # Navigation
    # ------------------------------------------------------------------
    def _tab_for_view(self, view: ContextView) -> Tab | None:
        for tab in self._tabs:
            if tab.view is view:
                return tab
        return None

    def start_search(self, view: ContextView, text: str) -> None:
        tab = self._tab_for_view(view)
        if tab is not None:
            self.switch_tab(self._tabs.index(tab))
        self.navigate(text, view=view)

    def start_open(self, view: ContextView, url: str) -> None:
        tab = self._tab_for_view(view)
        if tab is not None:
            self.switch_tab(self._tabs.index(tab))
        if url.startswith(("http://", "https://")):
            view.setUrl(QUrl(url))
            view.setFocus()

    def handle_start_navigation(self, view: ContextView, url: QUrl) -> bool:
        """Handle internal links from the Context start page.

        The start page is served from ``https://context.start/`` via setHtml.
        Its search box, quick links and settings shortcut navigate to special
        paths on that origin; this intercepts them so no network request is
        ever made or needed.
        """
        path = url.path().strip("/").lower()
        query = QUrlQuery(url)

        if path == "search":
            text = query.queryItemValue("q", QUrl.ComponentFormattingOption.FullyDecoded)
            if text:
                QTimer.singleShot(0, lambda v=view, t=text: self.start_search(v, t))
            return True
        if path == "open":
            target = query.queryItemValue("u", QUrl.ComponentFormattingOption.FullyDecoded)
            if target.startswith(("http://", "https://")):
                QTimer.singleShot(0, lambda v=view, u=target: self.start_open(v, u))
            return True
        if path == "settings":
            QTimer.singleShot(0, lambda: self.open_settings(0))
            return True
        if path == "newtab":
            QTimer.singleShot(0, lambda: self.new_tab())
            return True
        if not path:
            tab = self._tab_for_view(view)
            if tab is not None:
                QTimer.singleShot(0, lambda: self._load_start(tab))
            return True
        return False

    def resolve_input(self, text: str) -> QUrl:
        text = text.strip()
        if not text:
            return QUrl()
        if text in (START_URL, "context://start", "context://newtab"):
            return QUrl(START_URL)

        lowered = text.lower()
        if lowered.startswith(("http://", "https://", "file://", "about:", "view-source:")):
            return QUrl(text)
        if "://" in text or lowered.startswith(("mailto:", "tel:", "magnet:", "ftp:")):
            return QUrl(text)

        if " " not in text:
            head = text.split("/")[0]
            if (
                head.startswith("localhost")
                or head.startswith("127.")
                or head.startswith("[::1]")
            ):
                return QUrl("http://" + text)
            if "." in head:
                return QUrl("https://" + text)

            if ":" in head:
                explicit = QUrl(text)
                if explicit.isValid() and explicit.scheme():
                    return explicit

        template = SEARCH_ENGINES.get(
            str(self.settings.get("search_engine")), SEARCH_ENGINES["DuckDuckGo"]
        )
        return QUrl(template.format(q=quote(text, safe="")))

    def navigate(self, text: str, view: ContextView | None = None) -> None:
        tab = self._tab_for_view(view) if view is not None else self.current_tab()
        if tab is None:
            return
        url = self.resolve_input(text)
        if url.isEmpty() or not url.isValid():
            return
        if url.toString() == START_URL:
            self._load_start(tab)
            self.switch_tab(self._tabs.index(tab))
            return
        if url.scheme() in ("http", "https", "file", "about", "view-source"):
            tab.view.setUrl(url)
            tab.view.setFocus()
        else:
            QDesktopServices.openUrl(url)

    def _on_address_entered(self) -> None:
        text = self.address.text().strip()
        if not text:
            return
        tab = self.current_tab()
        if tab is None:
            return
        url = self.resolve_input(text)
        if not url.isEmpty() and url.scheme() not in (
            "http",
            "https",
            "file",
            "about",
            "view-source",
            "context",
        ):
            QDesktopServices.openUrl(url)
            self._sync_chrome()
            return
        self.navigate(text, tab.view)
        self.address.clearFocus()
        tab.view.setFocus()

    def focus_address(self) -> None:
        self.address.setFocus()
        self.address.selectAll()

    def go_back(self) -> None:
        tab = self.current_tab()
        if tab is not None and tab.view.history().canGoBack():
            tab.view.back()

    def go_forward(self) -> None:
        tab = self.current_tab()
        if tab is not None and tab.view.history().canGoForward():
            tab.view.forward()

    def reload_page(self) -> None:
        tab = self.current_tab()
        if tab is not None:
            tab.view.reload()

    def hard_reload(self) -> None:
        tab = self.current_tab()
        if tab is not None:
            tab.view.page().triggerAction(QWebEnginePage.WebAction.ReloadAndBypassCache)

    def go_home(self) -> None:
        tab = self.current_tab()
        if tab is None:
            return
        homepage = str(self.settings.get("homepage") or "").strip()
        if homepage:
            self.navigate(homepage, tab.view)
        else:
            self._load_start(tab)

    def zoom_in(self) -> None:
        tab = self.current_tab()
        if tab is not None:
            tab.view.set_zoom(tab.view.zoom + 0.1)
            self.toast.show_message(f"Zoom {round(tab.view.zoom * 100)}%", "search", self._accent())

    def zoom_out(self) -> None:
        tab = self.current_tab()
        if tab is not None:
            tab.view.set_zoom(tab.view.zoom - 0.1)
            self.toast.show_message(f"Zoom {round(tab.view.zoom * 100)}%", "search", self._accent())

    def zoom_reset(self) -> None:
        tab = self.current_tab()
        if tab is not None:
            tab.view.set_zoom(1.0)
            self.toast.show_message("Zoom reset to 100%", "search", self._accent())

    # ------------------------------------------------------------------
    # Find bar
    # ------------------------------------------------------------------
    def show_find_bar(self) -> None:
        if self.current_tab() is None:
            return
        self.find_bar.setVisible(True)
        self.find_input.setFocus()
        self.find_input.selectAll()
        if self.find_input.text():
            self._run_find()

    def hide_find_bar(self) -> None:
        self.find_bar.setVisible(False)
        tab = self.current_tab()
        if tab is not None:
            tab.view.findText("")
        self.find_count.setText("")
        tab = self.current_tab()
        if tab is not None:
            tab.view.setFocus()

    def _run_find(self, backward: bool = False) -> None:
        tab = self.current_tab()
        if tab is None or not self.find_bar.isVisible():
            return
        text = self.find_input.text()
        if not text:
            tab.view.findText("")
            self.find_count.setText("")
            return
        flags = QWebEnginePage.FindFlag(0)
        if backward:
            flags |= QWebEnginePage.FindFlag.FindBackward
        tab.view.findText(text, flags)

    # ------------------------------------------------------------------
    # Bookmarks and history
    # ------------------------------------------------------------------
    def toggle_bookmark(self) -> None:
        tab = self.current_tab()
        if (
            tab is None
            or not tab.url.startswith(("http://", "https://"))
            or tab.url.startswith(START_URL)
        ):
            self.toast.show_message("This page cannot be bookmarked", "info", self._accent())
            return
        added = self.bookmarks.toggle(tab.url, tab.title)
        self._update_star()
        self.toast.show_message(
            "Bookmarked this page" if added else "Bookmark removed",
            "bookmark-filled" if added else "bookmark",
            self._accent(),
        )

    def _truncate(self, text: str, length: int = 58) -> str:
        text = " ".join((text or "").split())
        return text if len(text) <= length else text[: length - 1] + "…"

    def _show_bookmarks_menu(self, anchor: QWidget) -> None:
        menu = QMenu(self)
        self._fill_bookmarks_menu(menu)
        self._popup(menu, anchor)

    def _fill_bookmarks_menu(self, menu: QMenu) -> None:
        if self.bookmarks.entries:
            for entry in self.bookmarks.entries[-25:]:
                action = menu.addAction(
                    icon("globe", "#8b93a7", 16), self._truncate(entry.get("title") or entry["url"])
                )
                action.triggered.connect(
                    lambda checked=False, url=entry["url"]: self.navigate(url)
                )
            menu.addSeparator()
        else:
            empty = menu.addAction("No bookmarks yet")
            empty.setEnabled(False)
            menu.addSeparator()
        current = self.current_tab()
        can_bookmark = bool(
            current
            and current.url.startswith(("http://", "https://"))
            and not current.url.startswith(START_URL)
        )
        toggle = menu.addAction(
            icon("star-filled" if can_bookmark and self.bookmarks.is_bookmarked(current.url) else "star", "#8b93a7", 16),
            "Bookmark this page",
        )
        toggle.setEnabled(can_bookmark)
        toggle.triggered.connect(self.toggle_bookmark)
        if self.bookmarks.entries:
            clear_action = menu.addAction("Remove all bookmarks…")
            clear_action.triggered.connect(self._clear_bookmarks)

    def _clear_bookmarks(self) -> None:
        if not self.bookmarks.entries:
            return
        answer = QMessageBox.question(
            self,
            "Remove bookmarks",
            "Remove all bookmarks? This cannot be undone.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer == QMessageBox.StandardButton.Yes:
            self.bookmarks.clear()
            self._update_star()
            self.toast.show_message("All bookmarks removed", "bookmark", self._accent())

    def _show_history_menu(self, anchor: QWidget) -> None:
        menu = QMenu(self)
        recent = self.history.recent(18)
        if recent:
            for entry in recent:
                action = menu.addAction(
                    icon("clock", "#8b93a7", 16), self._truncate(entry.get("title") or entry["url"])
                )
                action.triggered.connect(
                    lambda checked=False, url=entry["url"]: self.navigate(url)
                )
            menu.addSeparator()
            clear_action = menu.addAction(icon("trash", "#8b93a7", 16), "Clear history…")
            clear_action.triggered.connect(lambda: self.clear_history())
        else:
            empty = menu.addAction("No history yet")
            empty.setEnabled(False)
            menu.addSeparator()
            empty_settings = menu.addAction("Nothing is recorded while history is off")
            empty_settings.setEnabled(False)
        self._popup(menu, anchor)

    def clear_history(self, confirm: bool = True) -> bool:
        if not self.history.entries:
            self.toast.show_message("History is already empty", "history", self._accent())
            return True
        if confirm:
            answer = QMessageBox.question(
                self,
                "Clear history",
                "Remove all browsing history from this device?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if answer != QMessageBox.StandardButton.Yes:
                return False
        self.history.clear()
        self.refresh_start_pages()
        self.toast.show_message("Browsing history cleared", "history", self._accent())
        return True

    def clear_cookies(self) -> None:
        self.profile.cookieStore().deleteAllCookies()
        try:
            self.profile.clearAllVisitedLinks()
        except AttributeError:
            pass
        self.toast.show_message("Cookies and site data cleared", "shield", self._accent())

    def clear_cache(self) -> None:
        self.profile.clearHttpCache()
        self.toast.show_message("Cache cleared", "refresh", self._accent())

    def clear_all_data(self) -> None:
        self.history.clear()
        self.profile.cookieStore().deleteAllCookies()
        self.profile.clearHttpCache()
        try:
            self.profile.clearAllVisitedLinks()
        except AttributeError:
            pass
        self.refresh_start_pages()
        self.toast.show_message("All browsing data cleared", "trash", self._accent())

    # ------------------------------------------------------------------
    # Menus
    # ------------------------------------------------------------------
    def _popup(self, menu: QMenu, anchor: QWidget) -> None:
        menu.exec(anchor.mapToGlobal(QPoint(0, anchor.height() + 6)))

    def _show_main_menu(self) -> None:
        menu = QMenu(self)

        new_action = menu.addAction(icon("plus", DEFAULT_ICON_COLOR, 16), "New tab\tCtrl+T")
        new_action.triggered.connect(lambda: self.new_tab())

        reopen_action = menu.addAction(icon("refresh", DEFAULT_ICON_COLOR, 16), "Reopen closed tab\tCtrl+Shift+T")
        reopen_action.setEnabled(bool(self._closed_tabs))
        reopen_action.triggered.connect(self.reopen_closed_tab)

        menu.addSeparator()

        bookmarks_menu = menu.addMenu(icon("bookmark", DEFAULT_ICON_COLOR, 16), "Bookmarks")
        self._fill_bookmarks_menu(bookmarks_menu)

        history_menu = menu.addMenu(icon("history", DEFAULT_ICON_COLOR, 16), "History")
        recent = self.history.recent(14)
        if recent:
            for entry in recent:
                action = history_menu.addAction(self._truncate(entry.get("title") or entry["url"], 52))
                action.triggered.connect(
                    lambda checked=False, url=entry["url"]: self.navigate(url)
                )
            history_menu.addSeparator()
            history_menu.addAction("Clear history…", lambda: self.clear_history())
        else:
            empty = history_menu.addAction("No history yet")
            empty.setEnabled(False)

        downloads_action = menu.addAction(
            icon("download", DEFAULT_ICON_COLOR, 16), "Downloads folder\tCtrl+J"
        )
        downloads_action.triggered.connect(self.open_downloads_folder)

        menu.addSeparator()

        zoom_in_action = menu.addAction("Zoom in\tCtrl+=")
        zoom_in_action.triggered.connect(self.zoom_in)
        zoom_out_action = menu.addAction("Zoom out\tCtrl+-")
        zoom_out_action.triggered.connect(self.zoom_out)
        zoom_reset_action = menu.addAction("Reset zoom\tCtrl+0")
        zoom_reset_action.triggered.connect(self.zoom_reset)
        find_action = menu.addAction("Find in page\tCtrl+F")
        find_action.triggered.connect(self.show_find_bar)

        menu.addSeparator()

        settings_action = menu.addAction(icon("settings", DEFAULT_ICON_COLOR, 16), "Settings\tCtrl+,")
        settings_action.triggered.connect(lambda: self.open_settings(0))
        about_action = menu.addAction(icon("info", DEFAULT_ICON_COLOR, 16), "About Context")
        about_action.triggered.connect(lambda: self.open_settings(4))

        menu.addSeparator()
        quit_action = menu.addAction("Quit Context\tCtrl+Q")
        quit_action.triggered.connect(self.close)

        self._popup(menu, self.menu_button)

    def open_settings(self, page: int = 0) -> None:
        from .settings_ui import SettingsDialog

        dialog = SettingsDialog(self, initial_page=page)
        dialog.exec()

    # ------------------------------------------------------------------
    # Downloads
    # ------------------------------------------------------------------
    def _download_folder(self) -> Path:
        configured = str(self.settings.get("download_dir") or "").strip()
        if configured:
            folder = Path(configured)
        else:
            folder = Path(
                QStandardPaths.writableLocation(
                    QStandardPaths.StandardLocation.DownloadLocation
                )
            )
        try:
            folder.mkdir(parents=True, exist_ok=True)
        except OSError:
            pass
        return folder

    def open_downloads_folder(self) -> None:
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(self._download_folder())))

    def _on_download_requested(self, item: QWebEngineDownloadRequest) -> None:
        suggested = item.suggestedFileName() or "download"
        target = self._download_folder() / suggested
        path, _filter = QFileDialog.getSaveFileName(self, "Save file", str(target))
        if not path:
            item.cancel()
            return
        destination = Path(path)
        item.setDownloadDirectory(str(destination.parent))
        item.setDownloadFileName(destination.name)
        item.accept()
        self._downloads.append(item)
        self.toast.show_message(
            f"Downloading {destination.name}", "download", self._accent(), 2600
        )

        def finished() -> None:
            if item in self._downloads:
                self._downloads.remove(item)
            if item.state() == QWebEngineDownloadRequest.DownloadState.DownloadCompleted:
                self.toast.show_message(
                    f"Saved {destination.name}", "check", self._accent(), 3600
                )
            else:
                self.toast.show_message(
                    f"Download failed: {destination.name}", "info", "#ff5c3d", 4200
                )

        item.isFinishedChanged.connect(finished)

    # ------------------------------------------------------------------
    # Fullscreen, focus, data folders, close
    # ------------------------------------------------------------------
    def _chrome_hidden(self) -> bool:
        return self._focus_mode or self._browser_fullscreen or self._site_fullscreen

    def _update_chrome_visibility(self) -> None:
        hidden = self._chrome_hidden()
        layout = self._layout_name()
        self.titlebar.setVisible(not hidden)
        self.sidebar.setVisible((not hidden) and layout != "flow")
        self.toolbar.setVisible(not hidden)
        self.bottom_dock.setVisible((not hidden) and layout == "flow")

        if hidden:
            self.find_bar.hide()
            self.load_bar.hide()
            self.toast.hide()
            show_back = self._focus_mode and not self._site_fullscreen
            if show_back:
                self._position_focus_back()
                self.focus_layer.show()
                self.focus_layer.raise_()
            else:
                self.focus_layer.hide()
        else:
            self.load_bar.setVisible(self._load_in_progress)
            self.focus_layer.hide()
        self._position_handles()

    def _position_focus_back(self) -> None:
        # The focus button lives in its own tool window so it can sit above the
        # web view's native surface. Place that window at the window's top-left.
        self.focus_layer.move(self.mapToGlobal(QPoint(18, 18)))

    def _focus_back_pressed(self) -> None:
        tab = self.current_tab()
        # Clicking the overlay activates it on Windows; hand focus straight
        # back to the browser so Esc and typing keep working.
        self.raise_()
        self.activateWindow()
        if tab is not None and tab.view.history().canGoBack():
            tab.view.back()
            tab.view.setFocus()
        else:
            self.exit_focus_mode()

    def _update_focus_back_state(self) -> None:
        tab = self.current_tab()
        can_go_back = bool(tab is not None and tab.view.history().canGoBack())
        self.focus_back.setIcon(icon("back" if can_go_back else "restore", "#ffffff", 20))
        if can_go_back:
            self.focus_back.setToolTip("Back  (Esc leaves focus)")
        else:
            self.focus_back.setToolTip("Leave focus  (Esc)")
        if self.focus_layer.isVisible():
            self.focus_layer.raise_()

    def enter_focus_mode(self) -> None:
        if self._site_fullscreen or self._focus_mode or not self._focus_available():
            return
        if self._browser_fullscreen:
            self._browser_fullscreen = False
        else:
            self._pre_fullscreen_state = "max" if self.isMaximized() else "normal"
        self._focus_mode = True
        self.showFullScreen()
        self._position_focus_back()
        self._update_focus_back_state()
        self._update_chrome_visibility()
        self.focus_layer.raise_()
        tab = self.current_tab()
        if tab is not None:
            tab.view.setFocus()

    def exit_focus_mode(self) -> None:
        if not self._focus_mode:
            return
        self._focus_mode = False
        self.focus_layer.hide()
        if not self._browser_fullscreen and not self._site_fullscreen:
            self._restore_window_after_fullscreen()
        self._update_chrome_visibility()

    def _remember_window_state(self) -> None:
        self._pre_fullscreen_state = "max" if self.isMaximized() else "normal"

    def _restore_window_after_fullscreen(self) -> None:
        self.showNormal()
        if self._pre_fullscreen_state == "max":
            self.showMaximized()

    def _end_site_fullscreen(self) -> None:
        if not self._site_fullscreen:
            return
        self._site_fullscreen = False
        self._site_fullscreen_view = None
        if self._focus_mode or self._browser_fullscreen:
            self.showFullScreen()
        else:
            self._restore_window_after_fullscreen()
        self._update_chrome_visibility()

    def _on_fullscreen_requested(self, tab: Tab, request) -> None:
        """Let a page (for example a YouTube video) take the whole window."""
        request.accept()
        if request.toggleOn():
            if self._site_fullscreen:
                return
            if self.current_tab() is not tab and tab in self._tabs:
                self.switch_tab(self._tabs.index(tab))
            self._site_fullscreen = True
            self._site_fullscreen_view = tab.view
            if not self.isFullScreen():
                self._remember_window_state()
                self.showFullScreen()
            self._update_chrome_visibility()
            self.focus_layer.hide()
            if self.current_tab() is tab:
                tab.view.setFocus()
        else:
            self._end_site_fullscreen()

    def toggle_fullscreen(self) -> None:
        if self._site_fullscreen:
            return
        if self._focus_mode:
            self.exit_focus_mode()
            return
        if self._browser_fullscreen:
            self._browser_fullscreen = False
            self._restore_window_after_fullscreen()
            self._update_chrome_visibility()
            return
        self._remember_window_state()
        self._browser_fullscreen = True
        self.showFullScreen()
        self._update_chrome_visibility()

    def _escape(self) -> None:
        if self._site_fullscreen:
            return
        if self._focus_mode:
            self.exit_focus_mode()
            return
        if self._browser_fullscreen:
            self._browser_fullscreen = False
            self._restore_window_after_fullscreen()
            self._update_chrome_visibility()
            return
        if self.find_bar.isVisible():
            self.hide_find_bar()

    def open_data_folder(self) -> None:
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.data_dir)))

    def open_documentation(self) -> None:
        if self.docs_path.exists():
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.docs_path)))
        else:
            self.open_data_folder()

    def _startup(self) -> None:
        startup = str(self.settings.get("startup") or "newtab")
        restored = False
        if startup == "restore":
            session = self.settings.get("last_session", {}) or {}
            urls = [url for url in session.get("urls", []) if isinstance(url, str)]
            for url in urls:
                if url.startswith(("http://", "https://")):
                    self.new_tab(url, switch=False)
            if self._tabs:
                index = session.get("active", 0)
                try:
                    index = max(0, min(int(index), len(self._tabs) - 1))
                except (TypeError, ValueError):
                    index = 0
                self.tab_list.setCurrentRow(index)
                self._on_row_changed(index)
                restored = True

        if not restored:
            homepage = str(self.settings.get("homepage") or "").strip()
            if startup == "homepage" and homepage:
                self.new_tab(homepage)
            else:
                self.new_tab()

    def eventFilter(self, watched, event) -> bool:  # noqa: N802
        address = getattr(self, "address", None)
        find_input = getattr(self, "find_input", None)
        tab_list = getattr(self, "tab_list", None)
        if address is not None and watched is address:
            if event.type() == QEvent.Type.FocusIn:
                self._set_address_focus(True)
            elif event.type() == QEvent.Type.FocusOut:
                self._set_address_focus(False)
                tab = self.current_tab()
                if tab is not None and not tab.url.startswith(START_URL):
                    self.address.setText(tab.url)
        elif find_input is not None and watched is find_input and event.type() == QEvent.Type.KeyPress:
            if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                backward = bool(event.modifiers() & Qt.KeyboardModifier.ShiftModifier)
                self._run_find(backward=backward)
                return True
        elif tab_list is not None and watched is tab_list.viewport() and event.type() == QEvent.Type.Wheel:
            if self._inline_tabs():
                delta = event.angleDelta().y() or event.angleDelta().x()
                bar = tab_list.horizontalScrollBar()
                bar.setValue(bar.value() - delta)
                return True
        return super().eventFilter(watched, event)

    def _set_address_focus(self, focused: bool) -> None:
        self.address_chip.setProperty("focused", "true" if focused else "false")
        self.address_chip.style().unpolish(self.address_chip)
        self.address_chip.style().polish(self.address_chip)

    def closeEvent(self, event) -> None:  # noqa: N802
        self._closing = True
        self.focus_layer.hide()
        self._save_window_state()
        urls = [
            tab.url
            for tab in self._tabs
            if tab.url.startswith(("http://", "https://")) and not tab.url.startswith(START_URL)
        ]
        self.settings.set(
            "last_session",
            {"urls": urls, "active": max(0, self.tab_list.currentRow())},
        )
        for tab in list(self._tabs):
            tab.view.stop()
        super().closeEvent(event)
