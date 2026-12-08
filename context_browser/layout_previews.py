"""Hand-drawn layout mock-ups for the Layouts settings page.

These are painted illustrations, not screenshots: tiny stylised browser
windows that show where the tabs, side rail, toolbar and bottom dock sit in
each layout. They follow the current accent colour.
"""

from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QPixmap

# Design canvas. Everything below is drawn in this coordinate space and then
# scaled to the requested preview size, so the artwork stays crisp.
DESIGN_W = 440.0
DESIGN_H = 260.0

_BG = "#08090c"
_WINDOW = "#0b0d11"
_PANEL = "#0c0f14"
_FIELD = "#151922"
_FIELD_2 = "#11141b"
_BORDER = "#222833"
_BORDER_STRONG = "#2c3442"
_TEXT = "#e7ecf5"
_MUTED = "#6f7788"
_DIM = "#8b93a7"


def _color(value: str, alpha: float | None = None) -> QColor:
    color = QColor(value)
    if alpha is not None:
        color.setAlphaF(max(0.0, min(1.0, alpha)))
    return color


def _fill(
    painter: QPainter,
    rect: QRectF,
    color: str,
    radius: float = 0.0,
    alpha: float | None = None,
) -> None:
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(_color(color, alpha))
    painter.drawRoundedRect(rect, radius, radius)


def _stroke(
    painter: QPainter,
    rect: QRectF,
    color: str,
    radius: float = 0.0,
    width: float = 1.0,
    alpha: float | None = None,
) -> None:
    painter.setBrush(Qt.BrushStyle.NoBrush)
    pen = QPen(_color(color, alpha))
    pen.setWidthF(width)
    painter.setPen(pen)
    painter.drawRoundedRect(rect, radius, radius)


def _bar(
    painter: QPainter,
    x: float,
    y: float,
    w: float,
    h: float,
    color: str,
    alpha: float | None = None,
) -> None:
    _fill(painter, QRectF(x, y, w, h), color, h / 2.0, alpha)


def _line(
    painter: QPainter,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    color: str,
    width: float = 1.3,
    alpha: float | None = None,
) -> None:
    pen = QPen(_color(color, alpha))
    pen.setWidthF(width)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawLine(QPointF(x1, y1), QPointF(x2, y2))


def _glyph(painter: QPainter, name: str, cx: float, cy: float, color: str, size: float = 9.0) -> None:
    """Draw one tiny toolbar glyph centred on (cx, cy)."""
    half = size / 2.0
    pen = QPen(_color(color))
    pen.setWidthF(1.25)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)

    if name == "plus":
        painter.drawLine(QPointF(cx - half, cy), QPointF(cx + half, cy))
        painter.drawLine(QPointF(cx, cy - half), QPointF(cx, cy + half))
    elif name == "back":
        path = QPainterPath()
        path.moveTo(cx + half * 0.45, cy - half)
        path.lineTo(cx - half * 0.45, cy)
        path.lineTo(cx + half * 0.45, cy + half)
        painter.drawPath(path)
    elif name == "forward":
        path = QPainterPath()
        path.moveTo(cx - half * 0.45, cy - half)
        path.lineTo(cx + half * 0.45, cy)
        path.lineTo(cx - half * 0.45, cy + half)
        painter.drawPath(path)
    elif name == "bookmark":
        path = QPainterPath()
        path.moveTo(cx - half * 0.55, cy - half)
        path.lineTo(cx + half * 0.55, cy - half)
        path.lineTo(cx + half * 0.55, cy + half)
        path.lineTo(cx, cy + half * 0.35)
        path.lineTo(cx - half * 0.55, cy + half)
        path.closeSubpath()
        painter.drawPath(path)
    elif name == "clock":
        painter.drawEllipse(QRectF(cx - half * 0.75, cy - half * 0.75, size * 0.75, size * 0.75))
        painter.drawLine(QPointF(cx, cy - half * 0.45), QPointF(cx, cy))
        painter.drawLine(QPointF(cx, cy), QPointF(cx + half * 0.45, cy))
    elif name == "download":
        painter.drawLine(QPointF(cx, cy - half), QPointF(cx, cy + half * 0.55))
        painter.drawLine(QPointF(cx - half * 0.45, cy + half * 0.1), QPointF(cx, cy + half * 0.55))
        painter.drawLine(QPointF(cx + half * 0.45, cy + half * 0.1), QPointF(cx, cy + half * 0.55))
        painter.drawLine(QPointF(cx - half * 0.75, cy + half), QPointF(cx + half * 0.75, cy + half))
    elif name == "settings":
        for offset in (-0.45, 0.0, 0.45):
            y = cy + half * offset
            painter.drawLine(QPointF(cx - half, y), QPointF(cx + half * 0.3, y))
            painter.drawEllipse(QRectF(cx + half * 0.3 - 1.4, y - 1.4, 2.8, 2.8))
    elif name == "focus":
        painter.drawLine(QPointF(cx - half, cy - half), QPointF(cx - half * 0.45, cy - half))
        painter.drawLine(QPointF(cx - half, cy - half), QPointF(cx - half, cy - half * 0.45))
        painter.drawLine(QPointF(cx + half, cy + half), QPointF(cx + half * 0.45, cy + half))
        painter.drawLine(QPointF(cx + half, cy + half), QPointF(cx + half, cy + half * 0.45))
        painter.drawLine(QPointF(cx + half, cy - half), QPointF(cx + half * 0.45, cy - half))
        painter.drawLine(QPointF(cx + half, cy - half), QPointF(cx + half, cy - half * 0.45))
        painter.drawLine(QPointF(cx - half, cy + half), QPointF(cx - half * 0.45, cy + half))
        painter.drawLine(QPointF(cx - half, cy + half), QPointF(cx - half, cy + half * 0.45))
    elif name == "star":
        path = QPainterPath()
        for index in range(10):
            radius = half if index % 2 == 0 else half * 0.45
            angle = -math.pi / 2 + index * math.pi / 5
            x = cx + math.cos(angle) * radius
            y = cy + math.sin(angle) * radius
            if index == 0:
                path.moveTo(x, y)
            else:
                path.lineTo(x, y)
        path.closeSubpath()
        painter.drawPath(path)


def _window_controls(painter: QPainter, top: float, height: float) -> None:
    size = 14.0
    gap = 8.0
    start = 434.0 - 16.0 - (size * 3 + gap * 2)
    y = top + height / 2.0 - size / 2.0
    for index in range(3):
        x = start + index * (size + gap)
        _fill(painter, QRectF(x, y, size, size), _TEXT, 4.0, 0.03)
        if index == 0:
            _line(painter, x + 3.5, y + size / 2, x + size - 3.5, y + size / 2, _DIM, 1.2)
        elif index == 1:
            _stroke(painter, QRectF(x + 3.5, y + 3.5, size - 7, size - 7), _DIM, 1.5, 1.2)
        else:
            _line(painter, x + 4, y + 4, x + size - 4, y + size - 4, _DIM, 1.2)
            _line(painter, x + size - 4, y + 4, x + 4, y + size - 4, _DIM, 1.2)


def _inline_tabs(painter: QPainter, top: float, height: float, accent: str) -> None:
    widths = [58.0, 52.0, 46.0]
    x = 88.0
    y = top + height / 2.0 - 13.0
    for index, width in enumerate(widths):
        active = index == 0
        rect = QRectF(x, y, width, 26)
        _fill(painter, rect, accent if active else _FIELD, 8.0, 0.14 if active else 1.0)
        _stroke(
            painter,
            rect,
            accent if active else _BORDER,
            8.0,
            1.0,
            0.55 if active else 1.0,
        )
        _fill(
            painter,
            QRectF(x + 8, y + 10, 6, 6),
            accent if active else _MUTED,
            3.0,
            1.0 if active else 0.8,
        )
        _bar(
            painter,
            x + 19,
            y + 11,
            width - 28,
            4,
            _TEXT if active else _MUTED,
            0.9 if active else 0.6,
        )
        x += width + 5.0

    plus = QRectF(x + 2, y + 3, 20, 20)
    _fill(painter, plus, _FIELD, 6.0)
    _stroke(painter, plus, _BORDER, 6.0)
    _line(painter, plus.center().x() - 4, plus.center().y(), plus.center().x() + 4, plus.center().y(), accent, 1.4)
    _line(painter, plus.center().x(), plus.center().y() - 4, plus.center().x(), plus.center().y() + 4, accent, 1.4)


def _draw_default_sidebar(painter: QPainter, top: float, bottom: float, accent: str) -> None:
    x = 18.0
    width = 94.0
    pill = QRectF(x, top + 12, width, 28)
    _fill(painter, pill, accent, 8.0, 0.12)
    _stroke(painter, pill, accent, 8.0, 1.0, 0.35)
    _glyph(painter, "plus", x + 13, pill.center().y(), accent, 8.0)
    _bar(painter, x + 25, pill.center().y() - 2, 48, 4, accent, 0.85)

    row_top = top + 52
    for index in range(3):
        rect = QRectF(14, row_top, 102, 30)
        active = index == 0
        if active:
            _fill(painter, rect, accent, 7.0, 0.16)
        _fill(
            painter,
            QRectF(rect.x() + 9, rect.y() + 11, 7, 7),
            accent if active else _DIM,
            3.5,
            1.0 if active else 0.65,
        )
        _bar(
            painter,
            rect.x() + 22,
            rect.y() + 13,
            56 if index != 1 else 44,
            4,
            _TEXT if active else _DIM,
            0.9 if active else 0.55,
        )
        if active:
            _glyph(painter, "plus", rect.x() + 92, rect.center().y(), _MUTED, 6.0)
        row_top += 35

    tools = ["bookmark", "clock", "download", "settings"]
    y = bottom - 34
    for name in reversed(tools):
        _glyph(painter, name, 27, y, _MUTED, 9.0)
        _bar(painter, 38, y - 2, 52, 4, _MUTED, 0.5)
        y -= 27
    _bar(painter, 52, bottom - 12, 30, 4, _MUTED, 0.35)


def _draw_studio_sidebar(painter: QPainter, top: float, bottom: float, accent: str) -> None:
    focus = QRectF(15, top + 10, 26, 26)
    _fill(painter, focus, accent, 8.0, 0.12)
    _stroke(painter, focus, accent, 8.0, 1.0, 0.4)
    _glyph(painter, "focus", focus.center().x(), focus.center().y(), accent, 11.0)

    # The utilities sit at the bottom of the rail, not under the focus button.
    tools = ["bookmark", "clock", "download", "settings"]
    y = bottom - 34
    for name in reversed(tools):
        _glyph(painter, name, 28, y, _MUTED, 9.0)
        y -= 32


def _draw_page(painter: QPainter, x: float, top: float, bottom: float, accent: str) -> None:
    width = 434.0 - x
    hero_h = 54.0
    hero = QRectF(x + 18, top + 14, width - 36, hero_h)
    _fill(painter, hero, _FIELD_2, 10.0)
    _stroke(painter, hero, _BORDER, 10.0)
    _fill(painter, QRectF(hero.x() + 14, hero.y() + 15, 3, 24), accent, 1.5, 0.9)
    _bar(painter, hero.x() + 27, hero.y() + 14, 88, 7, _TEXT, 0.9)
    _bar(painter, hero.x() + 27, hero.y() + 27, 126, 4, _MUTED, 0.6)
    search = QRectF(hero.x() + 14, hero.y() + 38, hero.width() - 28, 0)
    # A tiny search pill inside the hero, when there is room for one.
    if hero.height() >= 50:
        search.setHeight(14)
        _fill(painter, search, _FIELD, 7.0)
        _stroke(painter, search, _BORDER, 7.0)
        _glyph(painter, "focus", search.x() + 9, search.center().y(), _MUTED, 6.0)
        _bar(painter, search.x() + 18, search.center().y() - 2, min(86, search.width() - 28), 4, _MUTED, 0.45)

    quick_top = hero.y() + hero.height() + 14
    if bottom - quick_top > 30:
        for index in range(4):
            tile = QRectF(x + 18 + index * 43, quick_top, 32, 30)
            _fill(painter, tile, _FIELD_2, 7.0)
            _stroke(painter, tile, _BORDER, 7.0)
            _fill(
                painter,
                QRectF(tile.center().x() - 3, tile.center().y() - 3, 6, 6),
                accent if index == 0 else _MUTED,
                3.0,
                0.9 if index == 0 else 0.55,
            )

    recents_top = quick_top + 40
    if bottom - recents_top > 24:
        for index in range(2):
            y = recents_top + index * 17
            _fill(painter, QRectF(x + 19, y, 6, 6), _MUTED, 3.0, 0.55)
            _bar(painter, x + 31, y + 1, min(150, width - 60), 4, _DIM, 0.45)


def _draw_flow_dock(painter: QPainter, top: float, accent: str) -> None:
    _fill(painter, QRectF(6, top, 428, 34), _WINDOW)
    _line(painter, 6, top, 434, top, _BORDER, 1.0)
    _glyph(painter, "plus", 24, top + 17, accent, 10.0)
    _line(painter, 42, top + 10, 42, top + 24, _BORDER, 1.0)
    for index, name in enumerate(["bookmark", "clock", "download", "focus", "settings"]):
        _glyph(painter, name, 60 + index * 34, top + 17, _MUTED, 9.0)
    _bar(painter, 358, top + 15, 54, 4, _MUTED, 0.35)


def _draw(painter: QPainter, layout: str, accent: str) -> None:
    inline = layout in ("studio", "flow")
    tb_h = 48.0 if inline else 40.0
    top = 6.0
    body_top = top + tb_h
    bottom = 254.0
    body_h = bottom - body_top

    window = QRectF(6, 6, 428, 248)
    path = QPainterPath()
    path.addRoundedRect(window, 14, 14)
    painter.save()
    painter.setClipPath(path)

    _fill(painter, window, _WINDOW, 14.0)
    _line(painter, 6, body_top, 434, body_top, _BORDER, 1.0)

    # Brand.
    _fill(painter, QRectF(18, top + tb_h / 2 - 6, 12, 12), accent, 3.5)
    _bar(painter, 37, top + tb_h / 2 - 3, 38, 6, _DIM, 0.8)
    if not inline:
        _bar(painter, 82, top + tb_h / 2 - 2, 26, 4, _MUTED, 0.45)

    if inline:
        _inline_tabs(painter, top, tb_h, accent)
    _window_controls(painter, top, tb_h)

    sidebar_w = {"default": 118.0, "studio": 44.0, "flow": 0.0}.get(layout, 118.0)
    if sidebar_w:
        _fill(painter, QRectF(6, body_top, sidebar_w, body_h), _PANEL)
        _line(painter, 6 + sidebar_w, body_top, 6 + sidebar_w, bottom, _BORDER, 1.0)
        if layout == "default":
            _draw_default_sidebar(painter, body_top, bottom, accent)
        else:
            _draw_studio_sidebar(painter, body_top, bottom, accent)

    content_x = 6.0 + sidebar_w
    content_w = 434.0 - content_x
    _fill(painter, QRectF(content_x, body_top, content_w, body_h), _BG)

    toolbar_h = 38.0
    _line(painter, content_x, body_top + toolbar_h, 434, body_top + toolbar_h, _BORDER, 1.0)
    _glyph(painter, "back", content_x + 14, body_top + 19, _DIM, 9.0)
    _glyph(painter, "forward", content_x + 30, body_top + 19, _MUTED, 9.0)
    address = QRectF(content_x + 46, body_top + 9, content_w - 46 - 38, 20)
    _fill(painter, address, _FIELD, 10.0)
    _stroke(painter, address, _BORDER, 10.0)
    _fill(painter, QRectF(address.x() + 10, address.center().y() - 3, 6, 6), accent, 3.0, 0.9)
    _bar(painter, address.x() + 22, address.center().y() - 2, min(96, address.width() - 50), 4, _MUTED, 0.5)
    _glyph(painter, "star", address.right() - 13, address.center().y(), _MUTED, 8.0)
    for index in range(3):
        _fill(painter, QRectF(434 - 24 + index * 5, body_top + 17, 3, 3), _DIM, 1.5, 0.75)

    page_top = body_top + toolbar_h
    page_bottom = bottom - (34.0 if layout == "flow" else 0.0)
    _draw_page(painter, content_x, page_top, page_bottom, accent)

    if layout == "flow":
        _draw_flow_dock(painter, page_bottom, accent)

    painter.restore()
    _stroke(painter, window, _BORDER_STRONG, 14.0, 1.0, 0.9)


def layout_preview(
    layout: str,
    accent: str,
    width: int = 200,
    height: int = 118,
) -> QPixmap:
    """Return a crisp, custom mock-up of ``layout`` tinted with ``accent``."""
    ratio = 2.0
    pixmap = QPixmap(max(1, int(width * ratio)), max(1, int(height * ratio)))
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
    painter.scale((width * ratio) / DESIGN_W, (height * ratio) / DESIGN_H)
    _draw(painter, layout, accent)
    painter.end()

    pixmap.setDevicePixelRatio(ratio)
    return pixmap
