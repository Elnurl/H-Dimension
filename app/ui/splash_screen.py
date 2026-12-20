"""Animated launch splash. Cube motion loops until startup loading finishes."""

from __future__ import annotations

import time
from pathlib import Path

from PyQt5.QtCore import QEventLoop, QPointF, QRect, QRectF, Qt, QTimer
from PyQt5.QtGui import (
    QColor,
    QFont,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QPolygonF,
)
from PyQt5.QtWidgets import QApplication, QWidget

_FRAME_DIR = Path(__file__).resolve().parent / "assets" / "splash_cubes"
_WIDTH = 720
_HEIGHT = 560
_FRAME_MS = 42
DEFAULT_MIN_VISIBLE_MS = 4500

_BG = QColor("#0b0b0d")
_TEXT = QColor("#f4f4f5")
_MUTED = QColor("#9a9aa3")
_TRACK = QColor("#2a2a30")
_FILL = QColor("#d7d7dc")
_CUBE_TOP = QColor("#f2f2f4")
_CUBE_LEFT = QColor("#c8c8ce")
_CUBE_RIGHT = QColor("#9a9aa2")
_CUBE_EDGE = QColor("#6e6e76")


def current_splash() -> "SDASplashScreen | None":
    app = QApplication.instance()
    splash = getattr(app, "_dimension_splash", None) if app is not None else None
    return splash if isinstance(splash, SDASplashScreen) else None


def pulse_splash(progress: int | None = None) -> None:
    splash = current_splash()
    if splash is None or not splash.isVisible():
        return
    if progress is not None:
        splash.set_progress(progress)
    splash.pump()


class SDASplashScreen(QWidget):
    """Dark splash matching the H DIMENSION launch card."""

    def __init__(self, *, min_visible_ms: int = DEFAULT_MIN_VISIBLE_MS) -> None:
        super().__init__()
        self._min_visible_ms = max(800, int(min_visible_ms))
        self._shown_at: float | None = None
        self._finish_pending: QWidget | None = None
        self._progress = 0
        self._frames = self._load_frames()
        self._frame_index = 0

        self.setWindowFlags(
            Qt.FramelessWindowHint | Qt.SplashScreen | Qt.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setFixedSize(_WIDTH, _HEIGHT)
        self._center_on_screen()

        self._anim = QTimer(self)
        self._anim.setInterval(_FRAME_MS)
        self._anim.timeout.connect(self._advance_frame)
        self._anim.start()

    @staticmethod
    def _load_frames() -> list[QPixmap]:
        if not _FRAME_DIR.is_dir():
            return []
        frames: list[QPixmap] = []
        for path in sorted(_FRAME_DIR.glob("cube_*.png")):
            pix = QPixmap(str(path))
            if not pix.isNull():
                frames.append(pix)
        return frames

    def _center_on_screen(self) -> None:
        screen = QApplication.primaryScreen()
        if screen is None:
            return
        geo = screen.availableGeometry()
        self.move(
            geo.x() + (geo.width() - self.width()) // 2,
            geo.y() + (geo.height() - self.height()) // 2,
        )

    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        if self._shown_at is None:
            self._shown_at = time.monotonic()
        if not self._anim.isActive():
            self._anim.start()
        self.raise_()

    def hideEvent(self, event) -> None:  # noqa: N802
        super().hideEvent(event)

    def ensure_visible(self) -> None:
        self.show()
        self.raise_()
        self.pump()

    def pump(self) -> None:
        app = QApplication.instance()
        if app is not None:
            app.processEvents()

    def log(self, text: str) -> None:
        del text
        self.pump()

    def set_progress(self, value: int, message: str | None = None) -> None:
        del message
        self._progress = max(0, min(100, int(value)))
        self.update()
        self.pump()

    def hide_for_login(self) -> None:
        self.hide()
        self.pump()

    def hold(self, min_ms: int = DEFAULT_MIN_VISIBLE_MS, progress_to: int = 40) -> None:
        """Keep the splash on screen long enough for the cube cycle to be seen."""
        self.ensure_visible()
        started = time.monotonic()
        start_progress = self._progress
        target = max(start_progress, min(100, int(progress_to)))
        loop = QEventLoop()

        def _tick() -> None:
            elapsed = int((time.monotonic() - started) * 1000)
            frac = min(1.0, elapsed / max(1, int(min_ms)))
            self.set_progress(start_progress + int((target - start_progress) * frac))
            if elapsed >= int(min_ms):
                loop.quit()
                return
            QTimer.singleShot(40, _tick)

        QTimer.singleShot(40, _tick)
        loop.exec_()

    def resume_loading(self) -> None:
        self._shown_at = time.monotonic()
        self._center_on_screen()
        self.ensure_visible()

    def _advance_frame(self) -> None:
        if not self._frames:
            return
        self._frame_index = (self._frame_index + 1) % len(self._frames)
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)

        card = QPainterPath()
        card.addRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), 22, 22)
        painter.fillPath(card, _BG)
        painter.setPen(QPen(QColor("#1c1c22"), 1))
        painter.drawPath(card)
        painter.setClipPath(card)

        paint_cube_cluster(painter, origin=QPointF(42, 24), flip_x=False, flip_y=False)
        paint_cube_cluster(
            painter,
            origin=QPointF(self.width() - 42, self.height() - 24),
            flip_x=True,
            flip_y=True,
        )
        self._paint_logo(painter)
        self._paint_titles(painter)
        self._paint_footer(painter)
        painter.end()

    def _paint_logo(self, painter: QPainter) -> None:
        if not self._frames:
            return
        frame = self._frames[self._frame_index]
        target = 330
        scaled = frame.scaled(target, target, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        x = (self.width() - scaled.width()) // 2
        painter.drawPixmap(x, 18, scaled)

    def _paint_titles(self, painter: QPainter) -> None:
        painter.setPen(_TEXT)
        title = QFont("Segoe UI", 16, QFont.DemiBold)
        title.setLetterSpacing(QFont.AbsoluteSpacing, 1.8)
        painter.setFont(title)
        painter.drawText(QRect(40, 352, self.width() - 80, 26), Qt.AlignHCenter | Qt.AlignVCenter, "H DIMENSION")

        painter.setPen(_MUTED)
        sub = QFont("Segoe UI", 8)
        sub.setLetterSpacing(QFont.AbsoluteSpacing, 1.1)
        painter.setFont(sub)
        painter.drawText(
            QRect(40, 392, self.width() - 80, 16),
            Qt.AlignHCenter | Qt.AlignVCenter,
            "DIMENSIONAL COMPUTING",
        )

    def _paint_footer(self, painter: QPainter) -> None:
        painter.setPen(_TEXT)
        painter.setFont(QFont("Segoe UI", 9))
        painter.drawText(QRect(36, self.height() - 78, 80, 24), Qt.AlignLeft | Qt.AlignVCenter, "v. 1.0")

        bar_w = 280
        bar_h = 16
        bar_x = (self.width() - bar_w) // 2
        bar_y = self.height() - 74
        track = QRectF(bar_x, bar_y, bar_w, bar_h)
        painter.setPen(QPen(QColor("#3a3a42"), 1))
        painter.setBrush(_TRACK)
        painter.drawRoundedRect(track, 4, 4)

        inset = 3
        inner_w = bar_w - inset * 2
        fill_w = int(inner_w * self._progress / 100)
        if fill_w > 0:
            painter.setPen(Qt.NoPen)
            painter.setBrush(_FILL)
            painter.drawRoundedRect(QRectF(bar_x + inset, bar_y + inset, fill_w, bar_h - inset * 2), 2, 2)

        # Segment ticks, matching the launch card.
        painter.setPen(QPen(QColor(11, 11, 13, 160), 1))
        segments = 18
        for i in range(1, segments):
            x = bar_x + inset + int(inner_w * i / segments)
            painter.drawLine(x, bar_y + 3, x, bar_y + bar_h - 3)

        painter.setPen(_MUTED)
        painter.setFont(QFont("Segoe UI", 8))
        painter.drawText(
            QRect(bar_x, bar_y + bar_h + 6, bar_w, 18),
            Qt.AlignHCenter | Qt.AlignVCenter,
            "Loading...",
        )

    def dismiss(self) -> None:
        """Keep the splash up for its minimum time, then close it before login."""
        self.set_progress(100)
        loop = QEventLoop()

        def _wait_tick() -> None:
            elapsed = 0
            if self._shown_at is not None:
                elapsed = int((time.monotonic() - self._shown_at) * 1000)
            if elapsed >= self._min_visible_ms:
                loop.quit()
                return
            QTimer.singleShot(40, _wait_tick)

        QTimer.singleShot(40, _wait_tick)
        loop.exec_()
        self.hide()
        self.close()
        self.pump()

    def finish(self, main_window: QWidget | None = None) -> None:
        self._finish_pending = main_window
        self.set_progress(100)
        elapsed = 0
        if self._shown_at is not None:
            elapsed = int((time.monotonic() - self._shown_at) * 1000)
        remain = self._min_visible_ms - elapsed
        if remain > 0:
            QTimer.singleShot(remain, self._do_finish)
        else:
            self._do_finish()

    def _do_finish(self) -> None:
        window = self._finish_pending
        self._finish_pending = None
        self._anim.stop()
        self.close()
        app = QApplication.instance()
        if app is not None:
            app._dimension_splash = None
        if window is not None:
            window.show()
            window.raise_()
            window.activateWindow()


def paint_cube_cluster(
    painter: QPainter,
    *,
    origin: QPointF,
    flip_x: bool,
    flip_y: bool,
    size: float = 6.4,
) -> None:
        cells = [
            (0, 0, 245), (1, 0, 230), (2, 0, 205), (3, 0, 170), (4, 0, 120),
            (0, 1, 230), (1, 1, 210), (2, 1, 180), (3, 1, 140), (5, 0, 70),
            (0, 2, 210), (1, 2, 185), (2, 2, 150), (3, 2, 105),
            (0, 3, 185), (1, 3, 150), (2, 3, 110), (4, 2, 60),
            (0, 4, 155), (1, 4, 115), (2, 4, 75),
            (0, 5, 120), (1, 5, 80),
            (3, 4, 48), (6, 1, 42),
        ]
        sx = -1 if flip_x else 1
        sy = -1 if flip_y else 1
        step_x = size * 2.35
        step_y = size * 1.28
        ordered = sorted(cells, key=lambda item: (item[0] + item[1], item[1]))
        for col, row, alpha in ordered:
            cx = origin.x() + sx * (22 + 5 * step_x + (col - row) * step_x)
            cy = origin.y() + sy * (18 + (col + row) * step_y)
            _draw_cube(painter, cx, cy, size, alpha)


def _draw_cube(painter: QPainter, cx: float, cy: float, size: float, alpha: int) -> None:
        half_w = size
        half_h = size * 0.55
        depth = size * 1.05
        top = QPolygonF([
            QPointF(cx, cy - half_h),
            QPointF(cx + half_w, cy),
            QPointF(cx, cy + half_h),
            QPointF(cx - half_w, cy),
        ])
        left = QPolygonF([
            QPointF(cx - half_w, cy),
            QPointF(cx, cy + half_h),
            QPointF(cx, cy + half_h + depth),
            QPointF(cx - half_w, cy + depth),
        ])
        right = QPolygonF([
            QPointF(cx + half_w, cy),
            QPointF(cx, cy + half_h),
            QPointF(cx, cy + half_h + depth),
            QPointF(cx + half_w, cy + depth),
        ])
        for poly, base in ((left, _CUBE_LEFT), (right, _CUBE_RIGHT), (top, _CUBE_TOP)):
            fill = QColor(base)
            fill.setAlpha(alpha)
            edge = QColor(_CUBE_EDGE)
            edge.setAlpha(min(255, alpha + 20))
            painter.setBrush(fill)
            painter.setPen(QPen(edge, 0.8))
            painter.drawPolygon(poly)

