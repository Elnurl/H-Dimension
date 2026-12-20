"""Matplotlib figure colors aligned with the desktop chrome."""

from __future__ import annotations

from app.ui.ui_theme import get_ui_theme_mode, tokens_for_mode


def apply_fusion_matplotlib(fig, ax=None) -> None:
    """Paint figure/axes to match the active UI theme."""
    pal = tokens_for_mode(get_ui_theme_mode())
    bg = pal["bg_surface"]
    panel = pal["bg_panel"]
    text = pal["text"]
    muted = pal["text_muted"]
    grid = pal["border"]

    fig.patch.set_facecolor(bg)
    axes = [ax] if ax is not None else list(fig.axes)
    for axis in axes:
        if axis is None:
            continue
        axis.set_facecolor(panel)
        axis.tick_params(colors=muted)
        for spine in axis.spines.values():
            spine.set_color(grid)
        axis.xaxis.label.set_color(text)
        axis.yaxis.label.set_color(text)
        axis.title.set_color(text)
        axis.grid(True, alpha=0.35, color=grid)