"""Dark theme, accent handling and the global stylesheet."""

from __future__ import annotations

from PySide6.QtGui import QColor


def rgba(hex_color: str, alpha: float | int) -> str:
    color = QColor(hex_color)
    a = alpha if isinstance(alpha, float) else alpha / 255.0
    return f"rgba({color.red()}, {color.green()}, {color.blue()}, {a:.3f})"


def mix(hex_color: str, other: str, amount: float) -> str:
    first, second = QColor(hex_color), QColor(other)
    return QColor(
        round(first.red() + (second.red() - first.red()) * amount),
        round(first.green() + (second.green() - first.green()) * amount),
        round(first.blue() + (second.blue() - first.blue()) * amount),
    ).name()


def accent_text(hex_color: str) -> str:
    color = QColor(hex_color)
    lum = (0.299 * color.red() + 0.587 * color.green() + 0.114 * color.blue()) / 255
    return "#07110d" if lum > 0.55 else "#ffffff"


def build_stylesheet(accent: str) -> str:
    tokens = {
        "__BG__": "#08090c",
        "__TITLEBAR__": "#0b0d11",
        "__SIDEBAR__": "#0c0f14",
        "__PANEL__": "#11141b",
        "__PANEL2__": "#151a22",
        "__FIELD__": "#151922",
        "__FIELD_FOCUS__": "#191e28",
        "__BORDER__": "#222833",
        "__BORDER_STRONG__": "#2c3442",
        "__TEXT__": "#e7ecf5",
        "__TEXT_DIM__": "#c2cada",
        "__MUTED__": "#8b93a7",
        "__MUTED2__": "#6f7788",
        "__HOVER__": "rgba(255, 255, 255, 0.055)",
        "__PRESS__": "rgba(255, 255, 255, 0.095)",
        "__SCROLL__": "rgba(255, 255, 255, 0.14)",
        "__SCROLL_HOVER__": "rgba(255, 255, 255, 0.26)",
        "__DANGER__": "#e5484d",
        "__ACCENT__": accent,
        "__ACCENT_TEXT__": accent_text(accent),
        "__ACCENT_DIM__": mix(accent, "#08090c", 0.55),
        "__ACCENT_06__": rgba(accent, 0.06),
        "__ACCENT_09__": rgba(accent, 0.09),
        "__ACCENT_12__": rgba(accent, 0.12),
        "__ACCENT_16__": rgba(accent, 0.16),
        "__ACCENT_22__": rgba(accent, 0.22),
        "__ACCENT_30__": rgba(accent, 0.30),
        "__ACCENT_40__": rgba(accent, 0.40),
        "__ACCENT_60__": rgba(accent, 0.60),
    }

    qss = r"""
* { outline: none; }

QWidget {
    color: __TEXT__;
    font-family: "Segoe UI Variable Text", "Segoe UI";
    font-size: 13px;
}

QWidget#Root { background: __BG__; }
QWidget#TitleBar { background: __TITLEBAR__; border-bottom: 1px solid __BORDER__; }
QWidget#Sidebar { background: __SIDEBAR__; border-right: 1px solid __BORDER__; }
QWidget#TitleTabs { background: transparent; }
QWidget#BottomDock { background: __TITLEBAR__; border-top: 1px solid __BORDER__; }
QWidget#Toolbar { background: __BG__; }
QWidget#ContentHost { background: __BG__; }

QToolButton#TopNewTab {
    background: __ACCENT_09__;
    border: 1px solid __ACCENT_30__;
    border-radius: 9px;
}
QToolButton#TopNewTab:hover { background: __ACCENT_16__; border-color: __ACCENT_40__; }

QToolButton#FocusButton {
    background: __ACCENT_09__;
    border: 1px solid __ACCENT_30__;
    border-radius: 10px;
    padding: 0;
}
QToolButton#FocusButton:hover { background: __ACCENT_16__; border-color: __ACCENT_40__; }

QToolButton#FocusBack {
    background: rgba(10, 12, 18, 0.74);
    border: 1px solid rgba(255, 255, 255, 0.20);
    border-radius: 21px;
}
QToolButton#FocusBack:hover {
    background: rgba(10, 12, 18, 0.92);
    border-color: rgba(255, 255, 255, 0.42);
}

QLabel#Brand {
    color: __TEXT__;
    font-family: "Bahnschrift SemiBold", "Bahnschrift", "Segoe UI";
    font-size: 15px;
    font-weight: 700;
}
QLabel#Author { color: __MUTED__; font-size: 11px; }
QLabel#RailVersion { color: __MUTED2__; font-size: 11px; }
QLabel#Hint { color: __MUTED__; font-size: 12px; }
QLabel#SectionTitle { color: __TEXT__; font-size: 15px; font-weight: 600; }
QLabel#PageTitle { color: __TEXT__; font-size: 21px; font-weight: 700; }
QLabel#PageSubtitle { color: __MUTED__; font-size: 12px; }
QLabel#CardTitle { color: __TEXT__; font-size: 13px; font-weight: 600; }
QLabel#AccentChip {
    color: __ACCENT__;
    background: __ACCENT_12__;
    border: 1px solid __ACCENT_30__;
    border-radius: 8px;
    padding: 2px 8px;
    font-size: 11px;
}

QToolButton#VersionChip {
    color: __MUTED__;
    background: __PANEL2__;
    border: 1px solid __BORDER__;
    border-radius: 8px;
    padding: 2px 8px;
    font-size: 11px;
}
QToolButton#VersionChip:hover { color: __TEXT__; border-color: __BORDER_STRONG__; }

/* Window controls */
QToolButton#WinButton {
    background: transparent;
    border: none;
    border-radius: 7px;
}
QToolButton#WinButton:hover { background: __HOVER__; }
QToolButton#WinClose:hover { background: __DANGER__; }

/* Toolbar */
QToolButton#ToolButton {
    background: transparent;
    border: none;
    border-radius: 9px;
}
QToolButton#ToolButton:hover { background: __HOVER__; }
QToolButton#ToolButton:pressed { background: __PRESS__; }
QToolButton#ToolButton:disabled { background: transparent; }

/* Address pill */
QFrame#AddressChip {
    background: __FIELD__;
    border: 1px solid __BORDER__;
    border-radius: 19px;
}
QFrame#AddressChip[focused="true"] {
    background: __FIELD_FOCUS__;
    border: 1px solid __ACCENT_60__;
}
QLineEdit#AddressInput {
    background: transparent;
    border: none;
    padding: 0;
    color: __TEXT__;
    font-size: 13px;
    selection-background-color: __ACCENT_40__;
    selection-color: #ffffff;
}
QLineEdit#AddressInput::placeholder { color: __MUTED2__; }

QToolButton#AddressStar {
    background: transparent;
    border: none;
    border-radius: 7px;
}
QToolButton#AddressStar:hover { background: __HOVER__; }

/* Sidebar */
QPushButton#NewTab {
    background: __ACCENT_09__;
    color: __ACCENT__;
    border: 1px solid __ACCENT_30__;
    border-radius: 10px;
    padding: 8px 12px;
    text-align: left;
    font-weight: 600;
    font-size: 12.5px;
}
QPushButton#NewTab:hover { background: __ACCENT_16__; border-color: __ACCENT_40__; }
QPushButton#NewTab:pressed { background: __ACCENT_22__; }

QListWidget#TabList {
    background: transparent;
    border: none;
    padding: 2px 0;
}
QListWidget#TabList::item {
    border-radius: 10px;
    margin: 2px 7px;
}
QListWidget#TabList::item:selected { background: __ACCENT_12__; }
QListWidget#TabList::item:hover:!selected { background: __HOVER__; }
QListWidget#TabList[inline="true"] { padding: 0 2px; }
QListWidget#TabList[inline="true"]::item { margin: 3px 2px; border-radius: 8px; }

QLabel#TabTitle { color: __TEXT_DIM__; font-size: 12.5px; }
QLabel#TabTitle[active="true"] { color: __TEXT__; font-weight: 600; }
QToolButton#TabClose {
    background: transparent;
    border: none;
    border-radius: 6px;
}
QToolButton#TabClose:hover { background: __PRESS__; }

QToolButton#RailButton {
    background: transparent;
    border: none;
    border-radius: 9px;
    padding: 8px 10px;
    color: __MUTED__;
    font-size: 12.5px;
}
QToolButton#RailButton:hover { background: __HOVER__; color: __TEXT__; }

QToolButton#DockButton {
    background: transparent;
    border: none;
    border-radius: 8px;
}
QToolButton#DockButton:hover { background: __HOVER__; }
QToolButton#DockButton:pressed { background: __PRESS__; }
QFrame#DockDivider { background: __BORDER__; border: none; }
QLabel#DockVersion { color: __MUTED2__; font-size: 11px; padding-right: 4px; }

/* Main buttons */
QPushButton {
    background: __FIELD__;
    color: __TEXT__;
    border: 1px solid __BORDER__;
    border-radius: 9px;
    padding: 8px 14px;
}
QPushButton:hover { background: __FIELD_FOCUS__; border-color: __BORDER_STRONG__; }
QPushButton:pressed { background: __PANEL2__; }
QPushButton:disabled { color: __MUTED2__; }

QPushButton#Primary {
    background: __ACCENT__;
    color: __ACCENT_TEXT__;
    border: 1px solid __ACCENT__;
    font-weight: 700;
}
QPushButton#Primary:hover { background: __ACCENT__; border-color: __ACCENT__; }
QPushButton#Primary:disabled {
    background: __FIELD__;
    border-color: __BORDER__;
    color: __MUTED2__;
}
QPushButton#Danger {
    color: #ff8b8e;
    background: rgba(229, 72, 77, 0.10);
    border: 1px solid rgba(229, 72, 77, 0.35);
}
QPushButton#Danger:hover { background: rgba(229, 72, 77, 0.18); }
QPushButton#Subtle {
    background: transparent;
    border: 1px solid transparent;
    color: __MUTED__;
}
QPushButton#Subtle:hover { background: __HOVER__; color: __TEXT__; }

/* Inputs */
QLineEdit {
    background: __FIELD__;
    border: 1px solid __BORDER__;
    border-radius: 8px;
    padding: 7px 10px;
    color: __TEXT__;
    selection-background-color: __ACCENT_40__;
    selection-color: #ffffff;
}
QLineEdit:focus { border-color: __ACCENT_60__; background: __FIELD_FOCUS__; }

QComboBox {
    background: __FIELD__;
    border: 1px solid __BORDER__;
    border-radius: 8px;
    padding: 6px 10px;
    min-height: 20px;
    color: __TEXT__;
}
QComboBox:hover { border-color: __BORDER_STRONG__; }
QComboBox:focus { border-color: __ACCENT_60__; }
QComboBox::drop-down { border: none; width: 24px; }
QComboBox QAbstractItemView {
    background: __PANEL__;
    border: 1px solid __BORDER_STRONG__;
    border-radius: 8px;
    padding: 4px;
    selection-background-color: __ACCENT_22__;
    selection-color: __TEXT__;
    outline: none;
}

QCheckBox { color: __TEXT_DIM__; spacing: 9px; }
QCheckBox::indicator {
    width: 18px;
    height: 18px;
    border-radius: 5px;
    border: 1px solid __BORDER_STRONG__;
    background: __FIELD__;
}
QCheckBox::indicator:hover { border-color: __MUTED2__; }
QCheckBox::indicator:checked {
    background: __ACCENT__;
    border-color: __ACCENT__;
}

/* Scroll bars */
QScrollBar:vertical {
    background: transparent;
    width: 10px;
    margin: 2px;
}
QScrollBar::handle:vertical {
    background: __SCROLL__;
    min-height: 28px;
    border-radius: 3px;
}
QScrollBar::handle:vertical:hover { background: __SCROLL_HOVER__; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }

QScrollBar:horizontal {
    background: transparent;
    height: 6px;
    margin: 0;
}
QScrollBar::handle:horizontal {
    background: __SCROLL__;
    min-width: 28px;
    border-radius: 3px;
}
QScrollBar::handle:horizontal:hover { background: __SCROLL_HOVER__; }
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal { background: transparent; }

/* Menus */
QMenu {
    background: __PANEL__;
    border: 1px solid __BORDER_STRONG__;
    border-radius: 10px;
    padding: 6px;
}
QMenu::item {
    color: __TEXT_DIM__;
    padding: 7px 26px 7px 30px;
    border-radius: 7px;
}
QMenu::item:selected { background: __ACCENT_16__; color: __TEXT__; }
QMenu::item:disabled { color: __MUTED2__; }
QMenu::separator { height: 1px; background: __BORDER__; margin: 5px 8px; }
QMenu::icon { left: 8px; }

QToolTip {
    background: #1a1f29;
    color: __TEXT_DIM__;
    border: 1px solid __BORDER_STRONG__;
    border-radius: 6px;
    padding: 5px 8px;
}

/* Load bar */
QProgressBar#LoadBar {
    background: transparent;
    border: none;
    border-radius: 0;
    max-height: 3px;
    min-height: 3px;
}
QProgressBar#LoadBar::chunk { background: __ACCENT__; border-radius: 1px; }

/* Find bar */
QWidget#FindBar {
    background: __TITLEBAR__;
    border-bottom: 1px solid __BORDER__;
}
QLineEdit#FindInput {
    background: __FIELD__;
    border: 1px solid __BORDER__;
    border-radius: 8px;
    padding: 5px 9px;
}
QLabel#FindCount { color: __MUTED__; font-size: 12px; }

/* Toast */
QFrame#Toast {
    background: #171c25;
    border: 1px solid __BORDER_STRONG__;
    border-radius: 11px;
}
QLabel#ToastText { color: __TEXT__; font-size: 12.5px; }

/* Download bubble */
QFrame#DownloadBubble {
    background: __PANEL__;
    border: 1px solid __BORDER_STRONG__;
    border-radius: 12px;
}

/* Settings */
QDialog { background: __PANEL__; }
QFrame#SettingsShell {
    background: __PANEL__;
    border: 1px solid __BORDER_STRONG__;
}
QWidget#SettingsShell { background: __PANEL__; }
QWidget#SettingsSidebar { background: __SIDEBAR__; border-right: 1px solid __BORDER__; }
QWidget#SettingsHeader { background: __PANEL__; border-bottom: 1px solid __BORDER__; }
QWidget#SettingsFooter { background: __PANEL__; border-top: 1px solid __BORDER__; }
QListWidget#SettingsNav {
    background: transparent;
    border: none;
    padding: 4px 2px;
}
QListWidget#SettingsNav::item {
    color: __MUTED__;
    padding: 9px 12px;
    border-radius: 9px;
    margin: 2px 8px;
}
QListWidget#SettingsNav::item:selected {
    background: __ACCENT_16__;
    color: __TEXT__;
}
QListWidget#SettingsNav::item:hover:!selected { background: __HOVER__; }

QFrame#Card {
    background: __PANEL2__;
    border: 1px solid __BORDER__;
    border-radius: 12px;
}
QFrame#LayoutCard {
    background: __FIELD__;
    border: 1px solid __BORDER__;
    border-radius: 12px;
}
QFrame#LayoutCard:hover { border-color: __BORDER_STRONG__; }
QFrame#LayoutCard[selected="true"] {
    background: __ACCENT_06__;
    border: 1px solid __ACCENT_60__;
}
QLabel#LayoutPreview { background: transparent; border: none; }
QLabel#LayoutTitle { color: __TEXT__; font-size: 14px; font-weight: 600; }
QFrame#Divider { background: __BORDER__; border: none; max-height: 1px; min-height: 1px; }
QScrollArea { background: transparent; border: none; }
QScrollArea > QWidget > QWidget { background: transparent; }

QLabel#AboutName { font-size: 27px; font-weight: 700; color: __TEXT__; }
QLabel#AboutTag { color: __MUTED__; font-size: 12.5px; }
QLabel#AboutBody { color: __TEXT_DIM__; font-size: 12.5px; }
QLabel#FieldLabel { color: __TEXT_DIM__; font-size: 12.5px; }
QLabel#ValueText { color: __MUTED__; font-size: 12px; }

QMessageBox { background: __PANEL__; }
QMessageBox QLabel { color: __TEXT__; }
"""

    for key, value in tokens.items():
        qss = qss.replace(key, value)
    return qss
