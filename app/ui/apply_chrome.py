"""Apply Fusion-like native Qt chrome at startup."""

from __future__ import annotations

from PyQt5.QtWidgets import QApplication

from app.ui.ui_theme import THEME_LIGHT, apply_desktop_theme, load_ui_theme


def enable_high_dpi() -> None:
    try:
        from PyQt5.QtCore import Qt

        QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
        QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    except Exception:
        pass


def apply_fusion_chrome(app: QApplication, *, data_dir: str | None = None) -> str:
    """Fusion Qt style + persisted light/dark global QSS. Returns active mode."""
    app.setStyle("Fusion")
    base_font = app.font()
    if base_font.pointSize() > 0 and base_font.pointSize() > 9:
        base_font.setPointSize(9)
        app.setFont(base_font)
    mode = load_ui_theme(data_dir) if data_dir else THEME_LIGHT
    apply_desktop_theme(app, mode)
    return mode