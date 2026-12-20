"""Product branding for dimension."""

from __future__ import annotations

from pathlib import Path

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QIcon, QPixmap

PRODUCT_NAME = "dimension"

_ASSETS = Path(__file__).resolve().parent / "assets"
LOGO_PATH = _ASSETS / "h-dimension-logo.png"
LOGO_LIGHT_PATH = _ASSETS / "h-dimension-logo-light.png"


def load_product_logo(*, light: bool = False, width: int = 160, height: int = 160) -> QPixmap:
    path = LOGO_LIGHT_PATH if light else LOGO_PATH
    pix = QPixmap(str(path))
    if pix.isNull():
        return pix
    return pix.scaled(width, height, Qt.KeepAspectRatio, Qt.SmoothTransformation)


def product_window_icon() -> QIcon:
    pix = QPixmap(str(LOGO_PATH))
    if pix.isNull():
        return QIcon()
    return QIcon(pix)
