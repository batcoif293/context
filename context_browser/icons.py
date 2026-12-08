"""Vector icons and the Context brand mark, drawn at runtime."""

from __future__ import annotations

from functools import lru_cache

from PySide6.QtCore import QByteArray, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QIcon,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
)
from PySide6.QtSvg import QSvgRenderer

DEFAULT_ICON_COLOR = "#c9d2e3"
MUTED_ICON_COLOR = "#8b93a7"

_SVG = {
    "back": '<path d="M15 5l-7 7 7 7"/>',
    "forward": '<path d="M9 5l7 7-7 7"/>',
    "reload": '<path d="M21 12a9 9 0 1 1-3-6.7"/><path d="M21 3v6h-6"/>',
    "home": '<path d="M3 11.3 12 4l9 7.3"/><path d="M5 10v10h14V10"/>',
    "plus": '<path d="M12 5v14"/><path d="M5 12h14"/>',
    "close": '<path d="M6 6l12 12"/><path d="M18 6 6 18"/>',
    "star": '<path d="M12 3.6l2.5 5.1 5.6.8-4.1 4 .9 5.6-4.9-2.7-4.9 2.7.9-5.6-4.1-4 5.6-.8z"/>',
    "star-filled": (
        '<path d="M12 3.6l2.5 5.1 5.6.8-4.1 4 .9 5.6-4.9-2.7-4.9 2.7.9-5.6-4.1-4 5.6-.8z" '
        'fill="{color}" stroke="{color}"/>'
    ),
    "menu": (
        '<circle cx="5" cy="12" r="1.7" fill="{color}" stroke="none"/>'
        '<circle cx="12" cy="12" r="1.7" fill="{color}" stroke="none"/>'
        '<circle cx="19" cy="12" r="1.7" fill="{color}" stroke="none"/>'
    ),
    "settings": (
        '<path d="M4 7h8"/><path d="M18 7h2"/><circle cx="15" cy="7" r="2"/>'
        '<path d="M4 17h4"/><path d="M14 17h6"/><circle cx="11" cy="17" r="2"/>'
    ),
    "history": (
        '<path d="M3.5 12a8.5 8.5 0 1 0 2.6-6.1"/><path d="M3 4v4.6h4.6"/>'
        '<path d="M12 8v4.6l3 1.8"/>'
    ),
    "bookmark": '<path d="M6 4h12v17l-6-4.2L6 21z"/>',
    "bookmark-filled": (
        '<path d="M6 4h12v17l-6-4.2L6 21z" fill="{color}" stroke="{color}"/>'
    ),
    "search": '<circle cx="11" cy="11" r="6.5"/><path d="M16.2 16.2 21 21"/>',
    "lock": (
        '<rect x="5" y="10" width="14" height="10" rx="2"/>'
        '<path d="M8 10V7a4 4 0 0 1 8 0v3"/>'
    ),
    "globe": (
        '<circle cx="12" cy="12" r="8.5"/><path d="M3.5 12h17"/>'
        '<path d="M12 3.5c2.8 3.5 2.8 13.5 0 17"/>'
        '<path d="M12 3.5c-2.8 3.5-2.8 13.5 0 17"/>'
    ),
    "download": (
        '<path d="M12 4v11"/><path d="M7.5 10.5 12 15l4.5-4.5"/>'
        '<path d="M5 20h14"/>'
    ),
    "folder": (
        '<path d="M3.5 7.5a2 2 0 0 1 2-2h4l2 2.5h7a2 2 0 0 1 2 2V18a2 2 0 0 1-2 2h-13a2 2 0 0 1-2-2z"/>'
    ),
    "minimize": '<path d="M5 12h14"/>',
    "maximize": '<rect x="5" y="5" width="14" height="14" rx="1.5"/>',
    "restore": (
        '<rect x="8" y="8" width="12" height="12" rx="1.5"/>'
        '<path d="M16 8V4H4v12h4"/>'
    ),
    "chevron-down": '<path d="M6 9l6 6 6-6"/>',
    "trash": (
        '<path d="M4 7h16"/><path d="M10 11v6"/><path d="M14 11v6"/>'
        '<path d="M6 7l1 13h10l1-13"/><path d="M9 7V4h6v3"/>'
    ),
    "info": '<circle cx="12" cy="12" r="8.5"/><path d="M12 11v5.5"/><circle cx="12" cy="7.6" r="1" fill="{color}" stroke="none"/>',
    "external": (
        '<path d="M14 4h6v6"/><path d="M20 4 11 13"/>'
        '<path d="M20 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V5a1 1 0 0 1 1-1h5"/>'
    ),
    "palette": (
        '<path d="M12 3.5a8.5 8.5 0 0 0 0 17c1.7 0 2.2-1.1 1.4-2.2-.8-1.2.1-2.8 1.7-2.8H18a3 3 0 0 0 3-3c0-5-4-9-9-9z"/>'
        '<circle cx="8" cy="10" r="1" fill="{color}" stroke="none"/>'
        '<circle cx="12" cy="7.8" r="1" fill="{color}" stroke="none"/>'
        '<circle cx="16" cy="10" r="1" fill="{color}" stroke="none"/>'
    ),
    "shield": (
        '<path d="M12 3l7 2.8v5.4c0 4.3-2.9 7.6-7 9.3-4.1-1.7-7-5-7-9.3V5.8z"/>'
    ),
    "check": '<path d="M5 12.5 9.5 17 19 7"/>',
    "clock": '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/>',
    "eye": (
        '<path d="M2.8 12S6 6.5 12 6.5 21.2 12 21.2 12 18 17.5 12 17.5 2.8 12 2.8 12z"/>'
        '<circle cx="12" cy="12" r="2.6"/>'
    ),
    "up": '<path d="M6 14l6-6 6 6"/>',
    "down": '<path d="M6 10l6 6 6-6"/>',
    "focus": (
        '<path d="M9 4H4v5"/><path d="M15 4h5v5"/>'
        '<path d="M20 15v5h-5"/><path d="M9 20H4v-5"/>'
    ),
    "collapse": (
        '<path d="M9 4v5H4"/><path d="M15 4v5h5"/>'
        '<path d="M20 15h-5v5"/><path d="M4 15h5v5"/>'
    ),
    "layout": (
        '<rect x="3.5" y="4.5" width="7" height="15" rx="1.6"/>'
        '<rect x="13.5" y="4.5" width="7" height="6" rx="1.6"/>'
        '<rect x="13.5" y="13.5" width="7" height="6" rx="1.6"/>'
    ),
    "refresh": '<path d="M21 12a9 9 0 1 1-3-6.7"/><path d="M21 3v6h-6"/>',
}


@lru_cache(maxsize=256)
def icon(name: str, color: str = DEFAULT_ICON_COLOR, size: int = 20) -> QIcon:
    """Render one of the built-in stroke icons to a crisp QIcon."""
    body = _SVG.get(name, _SVG["globe"]).replace("{color}", color)
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" '
        'fill="none" stroke="' + color + '" stroke-width="1.8" '
        'stroke-linecap="round" stroke-linejoin="round">' + body + "</svg>"
    )
    scale = 2
    pixmap = QPixmap(size * scale, size * scale)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    QSvgRenderer(QByteArray(svg.encode("utf-8"))).render(
        painter, QRectF(0, 0, size * scale, size * scale)
    )
    painter.end()
    pixmap.setDevicePixelRatio(scale)
    return QIcon(pixmap)


@lru_cache(maxsize=16)
def brand_pixmap(size: int = 24, accent: str = "#00e6a8") -> QPixmap:
    """The Context scan-frame mark: four accent corners around a dot."""
    scale = 2
    pixmap = QPixmap(size * scale, size * scale)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.scale(scale, scale)

    radius = size * 0.24
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#10141b"))
    painter.drawRoundedRect(QRectF(0, 0, size, size), radius, radius)

    accent_color = QColor(accent)
    pen = QPen(accent_color)
    pen.setWidthF(max(1.4, size * 0.072))
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)

    m = size * 0.235
    length = size * 0.195
    path = QPainterPath()
    # top-left
    path.moveTo(m, m + length)
    path.lineTo(m, m)
    path.lineTo(m + length, m)
    # top-right
    path.moveTo(size - m - length, m)
    path.lineTo(size - m, m)
    path.lineTo(size - m, m + length)
    # bottom-left
    path.moveTo(m, size - m - length)
    path.lineTo(m, size - m)
    path.lineTo(m + length, size - m)
    # bottom-right
    path.moveTo(size - m - length, size - m)
    path.lineTo(size - m, size - m)
    path.lineTo(size - m, size - m - length)
    painter.drawPath(path)

    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(accent_color)
    dot = size * 0.105
    painter.drawEllipse(QRectF(size / 2 - dot, size / 2 - dot, dot * 2, dot * 2))
    painter.end()
    pixmap.setDevicePixelRatio(scale)
    return pixmap


def brand_icon(accent: str = "#00e6a8") -> QIcon:
    return QIcon(brand_pixmap(128, accent))


@lru_cache(maxsize=64)
def letter_icon(text: str, accent: str = "#00e6a8", size: int = 18) -> QIcon:
    """Fallback favicon: an accent-tinted tile with the site's initial."""
    scale = 2
    pixmap = QPixmap(size * scale, size * scale)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.scale(scale, scale)

    base = QColor(accent)
    fill = QColor(base)
    fill.setAlpha(38)
    stroke = QColor(base)
    stroke.setAlpha(90)
    painter.setPen(QPen(stroke, 1))
    painter.setBrush(fill)
    painter.drawRoundedRect(QRectF(0.5, 0.5, size - 1, size - 1), size * 0.3, size * 0.3)

    letter = (text or "?").strip()[:1].upper() or "?"
    font = QFont("Segoe UI")
    font.setPixelSize(int(size * 0.58))
    font.setWeight(QFont.Weight.Bold)
    painter.setFont(font)
    painter.setPen(base)
    painter.drawText(QRectF(0, 0, size, size), Qt.AlignmentFlag.AlignCenter, letter)
    painter.end()
    pixmap.setDevicePixelRatio(scale)
    return QIcon(pixmap)
