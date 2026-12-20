"""Navigation shell for the custom monitoring tab (Yamcs-style sidebar + icons)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QSizePolicy,
    QSplitter,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from app.ui.nav_icons import CUSTOM_TAB_NAV_ENTRIES, nav_icon, nav_icon_size

if TYPE_CHECKING:
    from app.tabs.custom_tab.widget import CustomMonitoringTab

def _filter_nav_list(nav_list: QListWidget, text: str) -> None:
    needle = text.strip().lower()
    for row in range(nav_list.count()):
        item = nav_list.item(row)
        if item is None:
            continue
        item.setHidden(bool(needle) and needle not in item.text().lower())


def build_nav_shell(tab: CustomMonitoringTab, root_layout: QHBoxLayout) -> None:
    """Create icon sidebar and stacked pages on *tab* (draggable split)."""
    splitter = QSplitter(Qt.Horizontal)
    splitter.setChildrenCollapsible(False)
    splitter.setHandleWidth(4)

    nav_widget = QWidget()
    nav_widget.setObjectName("yamcsSidebar")
    nav_widget.setMinimumWidth(132)
    nav_layout = QVBoxLayout(nav_widget)
    nav_layout.setContentsMargins(4, 6, 4, 6)
    nav_layout.setSpacing(2)

    search = QLineEdit()
    search.setObjectName("yamcsNavSearch")
    search.setPlaceholderText("Search sections")
    search.setClearButtonEnabled(True)
    nav_layout.addWidget(search)

    tab.custom_nav_list = QListWidget()
    tab.custom_nav_list.setObjectName("yamcsNavList")
    tab.custom_nav_list.setIconSize(nav_icon_size())
    tab.custom_nav_list.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
    for label, icon_key in CUSTOM_TAB_NAV_ENTRIES:
        item = QListWidgetItem(nav_icon(tab, icon_key), label)
        item.setSizeHint(item.sizeHint())
        tab.custom_nav_list.addItem(item)

    search.textChanged.connect(lambda text: _filter_nav_list(tab.custom_nav_list, text))
    nav_layout.addWidget(tab.custom_nav_list, 1)
    from app.ui.ui_theme import get_ui_theme_mode
    from app.ui.app_stylesheet import yamcs_nav_stylesheet

    nav_widget.setStyleSheet(yamcs_nav_stylesheet(get_ui_theme_mode()))

    tab.custom_pages = QStackedWidget()
    tab.custom_pages.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
    splitter.addWidget(nav_widget)
    splitter.addWidget(tab.custom_pages)
    splitter.setStretchFactor(0, 0)
    splitter.setStretchFactor(1, 1)
    splitter.setSizes([220, 900])
    tab._section_splitter = splitter
    root_layout.addWidget(splitter, 1)


def connect_nav_pages(tab: CustomMonitoringTab) -> None:
    """Wire nav list to stacked widget after all pages are registered."""
    tab.custom_nav_list.currentRowChanged.connect(tab.custom_pages.setCurrentIndex)
    tab.custom_nav_list.setCurrentRow(0)
