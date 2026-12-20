"""Desktop UI theme: light SDA vs Fusion dark — persist + apply."""

from __future__ import annotations

import json
from pathlib import Path

from PyQt5.QtGui import QColor, QPalette
from PyQt5.QtWidgets import QApplication, QWidget

from app.ui.app_stylesheet import (
    build_fusion_dark_stylesheet,
    build_sda_light_stylesheet,
    ops_nav_stylesheet,
    yamcs_nav_stylesheet,
)
from app.ui.design_tokens import FUSION_DARK, SDA_LIGHT

THEME_LIGHT = "light"
THEME_DARK = "dark"
THEME_LABELS = {
    THEME_LIGHT: "Light",
    THEME_DARK: "Dark (Fusion workspace)",
}

_current_mode = THEME_LIGHT


def get_ui_theme_mode() -> str:
    return _current_mode


def tokens_for_mode(mode: str) -> dict:
    return FUSION_DARK if mode == THEME_DARK else SDA_LIGHT


def theme_config_path(data_dir: str | Path) -> Path:
    return Path(data_dir) / "ui_theme.json"


def load_ui_theme(data_dir: str | Path) -> str:
    path = theme_config_path(data_dir)
    try:
        if path.is_file():
            raw = json.loads(path.read_text(encoding="utf-8"))
            mode = str(raw.get("mode", THEME_LIGHT)).strip().lower()
            if mode in (THEME_LIGHT, THEME_DARK):
                return mode
    except (OSError, json.JSONDecodeError, TypeError, ValueError):
        pass
    return THEME_LIGHT


def save_ui_theme(data_dir: str | Path, mode: str) -> None:
    path = theme_config_path(data_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    mode = THEME_DARK if mode == THEME_DARK else THEME_LIGHT
    path.write_text(json.dumps({"mode": mode}, indent=2), encoding="utf-8")


def apply_desktop_theme(
    app: QApplication,
    mode: str,
    *,
    main_window: QWidget | None = None,
) -> None:
    global _current_mode
    mode = THEME_DARK if mode == THEME_DARK else THEME_LIGHT
    _current_mode = mode

    qss = (
        build_fusion_dark_stylesheet()
        if mode == THEME_DARK
        else build_sda_light_stylesheet()
    )
    app.setStyleSheet(qss)

    if main_window is not None:
        nav = getattr(main_window, "ops_nav", None)
        if nav is not None and hasattr(nav, "apply_theme"):
            nav.apply_theme(mode)

        for sidebar in main_window.findChildren(QWidget):
            if sidebar.objectName() == "yamcsSidebar":
                sidebar.setStyleSheet(yamcs_nav_stylesheet(mode))

        t = tokens_for_mode(mode)
        chat = getattr(main_window, "agent_view_text", None)
        if chat is not None:
            pal = chat.palette()
            pal.setColor(QPalette.Base, QColor(t["bg_input"]))
            pal.setColor(QPalette.Text, QColor(t["text"]))
            chat.setPalette(pal)
            chat.setStyleSheet(
                f"QTextBrowser#agentChatBrowser {{ background-color: {t['bg_input']}; color: {t['text']}; }}"
            )
            if hasattr(main_window, "_render_agent_chat_view"):
                main_window._render_agent_chat_view()
        _retheme_plots(main_window)

    app.processEvents()


def _retheme_plots(root: QWidget) -> None:
    try:
        from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg
    except Exception:
        return
    from app.ui.mpl_theme import apply_fusion_matplotlib

    bg = tokens_for_mode(get_ui_theme_mode())["bg_surface"]
    for canvas in root.findChildren(FigureCanvasQTAgg):
        apply_fusion_matplotlib(canvas.figure)
        canvas.setStyleSheet(f"background-color: {bg};")
        canvas.draw_idle()


def mode_from_combo_label(label: str) -> str:
    if "dark" in (label or "").lower() or "fusion" in (label or "").lower():
        return THEME_DARK
    return THEME_LIGHT