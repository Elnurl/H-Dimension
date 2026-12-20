"""Resizable dialogs and flexible widgets (no tiny fixed boxes)."""

from __future__ import annotations

from PyQt5.QtWidgets import QDialog, QSizePolicy, QWidget


def configure_resizable_dialog(
    dialog: QDialog,
    *,
    min_width: int = 480,
    min_height: int = 400,
    default_width: int | None = None,
    default_height: int | None = None,
) -> None:
    dialog.setMinimumSize(min_width, min_height)
    if default_width and default_height:
        dialog.resize(default_width, default_height)
    dialog.setSizeGripEnabled(True)


def expand_vertical(widget: QWidget, *, min_height: int = 80) -> None:
    """Let a control grow with the window instead of a low max height."""
    widget.setMinimumHeight(min_height)
    widget.setMaximumHeight(16777215)
    widget.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Expanding)