"""Single global QSS built from design tokens."""

from __future__ import annotations

from app.ui.design_tokens import FUSION_DARK, SDA_LIGHT


def _app_stylesheet(t: dict) -> str:
    return f"""
    QWidget {{
        color: {t["text"]};
        font-size: 10px;
    }}
    QMainWindow, QDialog {{
        background-color: {t["bg_app"]};
    }}
    QScrollArea {{
        background-color: transparent;
        border: none;
    }}
    QScrollArea > QWidget > QWidget {{
        background-color: transparent;
    }}
    QLabel {{
        background: transparent;
    }}
    QGroupBox {{
        font-weight: 600;
        font-size: 10px;
        border: 1px solid {t["border"]};
        border-radius: {t["radius_md"]};
        margin-top: 4px;
        padding: 4px 6px 6px 6px;
        background-color: {t["bg_surface"]};
    }}
    QGroupBox::title {{
        subcontrol-origin: margin;
        left: 10px;
        padding: 0 6px;
        color: {t["accent"]};
    }}
    QLineEdit, QTextEdit, QPlainTextEdit, QSpinBox, QDoubleSpinBox, QComboBox {{
        padding: {t["padding_md"]};
        border: 1px solid {t["border"]};
        border-radius: {t["radius_sm"]};
        background-color: {t["bg_input"]};
        color: {t["text"]};
        selection-background-color: {t["accent"]};
        min-height: 18px;
    }}
    QTextEdit, QPlainTextEdit {{
        max-height: none;
        min-height: 48px;
    }}
    QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus,
    QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus {{
        border-color: {t["border_focus"]};
    }}
    QComboBox QAbstractItemView {{
        background-color: {t["bg_elevated"]};
        color: {t["text"]};
        selection-background-color: {t["accent"]};
        border: 1px solid {t["border"]};
    }}
    QPushButton {{
        background-color: {t["bg_elevated"]};
        color: {t["text"]};
        border: 1px solid {t["border"]};
        padding: 3px 8px;
        border-radius: {t["radius_sm"]};
        min-height: 18px;
        max-height: 26px;
        font-size: 10px;
    }}
    QPushButton:hover {{
        background-color: {t["bg_panel"]};
        border-color: {t["text_muted"]};
    }}
    QPushButton:pressed {{
        background-color: {t["bg_input"]};
    }}
    QPushButton:disabled {{
        color: {t["text_muted"]};
        border-color: {t["border"]};
    }}
    QPushButton[primary="true"], QPushButton#primaryBtn {{
        background-color: {t["accent"]};
        color: #ffffff;
        border: none;
        font-weight: 600;
    }}
    QPushButton[primary="true"]:hover, QPushButton#primaryBtn:hover {{
        background-color: {t["accent_hover"]};
    }}
    QPushButton[primary="true"]:pressed, QPushButton#primaryBtn:pressed {{
        background-color: {t["accent_pressed"]};
    }}
    QPushButton[danger="true"] {{
        background-color: {t["danger"]};
        color: #ffffff;
        border: none;
    }}
    QPushButton[danger="true"]:hover {{
        background-color: {t["danger_hover"]};
    }}
    QPushButton#successBtn {{
        background-color: {t["success"]};
        color: #ffffff;
        border: none;
        font-weight: 600;
    }}
    QPushButton#successBtn:hover {{
        background-color: #1b5e20;
    }}
    QTableWidget, QTableView {{
        background-color: {t["bg_surface"]};
        alternate-background-color: {t["bg_panel"]};
        color: {t["text"]};
        gridline-color: {t["border"]};
        border: 1px solid {t["border"]};
        border-radius: {t["radius_sm"]};
    }}
    QTableWidget::item, QTableView::item {{
        color: {t["text"]};
        padding: 3px 6px;
    }}
    QTableWidget::item:selected, QTableView::item:selected {{
        background-color: {t["accent"]};
        color: #ffffff;
    }}
    QHeaderView::section {{
        background-color: {t["bg_elevated"]};
        color: {t["text"]};
        padding: 4px 6px;
        border: none;
        border-right: 1px solid {t["border"]};
        border-bottom: 1px solid {t["border"]};
        font-weight: 600;
        font-size: 11px;
    }}
    QTabWidget::pane {{
        border: 1px solid {t["border"]};
        background-color: {t["bg_app"]};
        border-radius: {t["radius_sm"]};
        top: -1px;
    }}
    QTabBar::tab {{
        background-color: {t["bg_panel"]};
        color: {t["text_muted"]};
        padding: 5px 10px;
        font-size: 11px;
        border: 1px solid {t["border"]};
        border-bottom: none;
        margin-right: 2px;
        border-top-left-radius: {t["radius_sm"]};
        border-top-right-radius: {t["radius_sm"]};
    }}
    QTabBar::tab:selected {{
        background-color: {t["bg_surface"]};
        color: {t["text"]};
        border-bottom: 1px solid {t["bg_surface"]};
    }}
    QTabBar::tab:hover:!selected {{
        background-color: {t["bg_elevated"]};
        color: {t["text"]};
    }}
    QStatusBar {{
        background-color: {t["bg_panel"]};
        color: {t["text_muted"]};
        border-top: 1px solid {t["border"]};
    }}
    QToolBar {{
        background-color: {t["bg_surface"]};
        border-bottom: 1px solid {t["border"]};
        spacing: 6px;
        padding: 4px;
    }}
    QSplitter::handle {{
        background-color: {t["border"]};
    }}
    QSplitter::handle:horizontal {{
        width: 4px;
        margin: 0 1px;
    }}
    QSplitter::handle:vertical {{
        height: 4px;
        margin: 1px 0;
    }}
    QSplitter::handle:hover {{
        background-color: {t["accent"]};
    }}
    QListWidget {{
        background-color: {t["bg_surface"]};
        border: 1px solid {t["border"]};
        border-radius: {t["radius_sm"]};
    }}
    QListWidget::item:selected {{
        background-color: {t["accent"]};
    }}
    QCheckBox, QRadioButton {{
        spacing: 6px;
    }}
    QProgressBar {{
        border: 1px solid {t["border"]};
        border-radius: {t["radius_sm"]};
        text-align: center;
        background-color: {t["bg_input"]};
    }}
    QProgressBar::chunk {{
        background-color: {t["accent"]};
        border-radius: 3px;
    }}
    QFrame#homeCard {{
        background-color: {t["bg_surface"]};
        border: 1px solid {t["border"]};
        border-radius: {t["radius_md"]};
    }}
    QTabWidget#homeSubTabs::pane {{
        border: none;
        border-top: 1px solid {t["border"]};
        background: {t["bg_app"]};
        top: 0px;
        padding: 4px;
    }}
    QTabWidget#homeSubTabs QTabBar::tab {{
        background: transparent;
        color: {t["text_muted"]};
        padding: 5px 10px 4px 10px;
        border: none;
        border-bottom: 2px solid transparent;
        font-size: 11px;
    }}
    QTabWidget#homeSubTabs QTabBar::tab:selected {{
        color: {t["text"]};
        font-weight: 700;
        border-bottom: 3px solid {t["accent"]};
    }}
    QTabWidget#homeSubTabs QTabBar::tab:hover:!selected {{
        color: {t["text"]};
    }}
    QTextBrowser#agentChatBrowser {{
        background-color: {t["bg_input"]};
        color: {t["text"]};
        border: 1px solid {t["border"]};
        border-radius: {t["radius_md"]};
        padding: 6px;
    }}
    QTextBrowser#agentChatBrowser QScrollBar:vertical {{
        background: {t["bg_panel"]};
        width: 8px;
        margin: 0;
    }}
    QTextBrowser#agentChatBrowser QScrollBar::handle:vertical {{
        background: {t["border"]};
        min-height: 24px;
        border-radius: 4px;
    }}
    QListWidget#agentSessionList {{
        background-color: {t["bg_input"]};
        alternate-background-color: {t["bg_panel"]};
        color: {t["text"]};
        border: 1px solid {t["border"]};
        border-radius: {t["radius_sm"]};
    }}
    QListWidget#agentSessionList::item {{
        padding: 4px 6px;
    }}
    QListWidget#agentSessionList::item:selected {{
        background-color: {t["accent"]};
        color: #ffffff;
    }}
    QLabel#agentLlmStatus {{
        padding: 2px 8px;
        border-radius: 8px;
        font-size: 10px;
        font-weight: 600;
        max-height: 24px;
    }}
    QLineEdit#agentChatInput {{
        padding: 6px 10px;
        font-size: 12px;
        min-height: 28px;
    }}
    QPushButton#agentChatAttach {{
        font-size: 14px;
        font-weight: 700;
        min-width: 36px;
        max-width: 40px;
        min-height: 28px;
        color: {t["accent"]};
    }}
    QPushButton#agentChatSend {{
        min-width: 64px;
        min-height: 28px;
        font-weight: 600;
        background-color: {t["accent"]};
        color: #ffffff;
        border: none;
    }}
    QPushButton#agentChatSend:hover {{
        background-color: {t["accent_hover"]};
    }}
    QPushButton#logoutBtn {{
        background-color: transparent;
        color: {t["danger"]};
        border: 1px solid {t["danger"]};
    }}
    QPushButton#logoutBtn:hover {{
        background-color: {t["bg_elevated"]};
    }}
    QLabel.mutedCaption {{
        color: {t["text_muted"]};
        font-size: 11px;
    }}
    QLabel#mllmSummary {{
        color: {t["text"]};
        background: {t["bg_panel"]};
        padding: 8px 10px;
        border-radius: {t["radius_md"]};
        font-size: 12px;
        border: 1px solid {t["border"]};
    }}
    QLabel#pendingActionsCaption {{
        color: {t["text_muted"]};
        font-size: 11px;
    }}
    """


def build_sda_light_stylesheet() -> str:
    return _app_stylesheet(SDA_LIGHT)


def build_fusion_dark_stylesheet() -> str:
    return _app_stylesheet(FUSION_DARK)


def build_app_stylesheet() -> str:
    """Default desktop chrome (classic white SDA)."""
    return build_sda_light_stylesheet()


def yamcs_nav_stylesheet(mode: str = "light") -> str:
    t = FUSION_DARK if mode == "dark" else SDA_LIGHT
    sel_bg = t["bg_input"] if mode == "dark" else "#e3f2fd"
    sel_fg = "#ffffff" if mode == "dark" else t["accent"]
    hover_bg = t["bg_elevated"]
    return f"""
#yamcsSidebar {{
    background: {t["bg_panel"]};
    border-right: 1px solid {t["border"]};
}}
#yamcsNavSearch {{
    background: {t["bg_input"]};
    border: 1px solid {t["border"]};
    border-radius: 4px;
    padding: 2px 6px;
    margin: 2px 2px 4px 2px;
    color: {t["text"]};
    font-size: 10px;
    min-height: 20px;
    max-height: 24px;
}}
#yamcsNavList {{
    background: transparent;
    border: none;
    outline: none;
    color: {t["text"]};
    font-size: 10px;
}}
#yamcsNavList::item {{
    padding: 4px 6px;
    border-radius: 4px;
    margin: 1px 2px;
    color: {t["text"]};
}}
#yamcsNavList::item:selected {{
    background: {sel_bg};
    color: {sel_fg};
}}
#yamcsNavList::item:hover {{
    background: {hover_bg};
}}
"""


def fusion_nav_stylesheet() -> str:
    return ops_nav_stylesheet("light")


def ops_nav_stylesheet(mode: str = "light") -> str:
    """Left ops sidebar."""
    t = FUSION_DARK if mode == "dark" else SDA_LIGHT
    sel_bg = t["bg_input"] if mode == "dark" else "#e3f2fd"
    sel_fg = "#ffffff" if mode == "dark" else t["accent"]
    return f"""
    QWidget#opsNav, QFrame#opsNavInner {{
        background-color: {t["bg_panel"]};
        color: {t["text"]};
        border-right: 1px solid {t["border"]};
    }}
    QLabel#opsLogo {{
        background: transparent;
        padding: 0 0 4px 0;
        max-height: 32px;
    }}
    QPushButton#opsNavBtn {{
        text-align: left;
        padding: 4px 6px;
        border: none;
        border-radius: {t["radius_sm"]};
        background: transparent;
        color: {t["text"]};
        font-size: 10px;
        min-height: 20px;
        max-height: 24px;
    }}
    QPushButton#opsNavBtn:hover {{
        background: {t["bg_elevated"]};
    }}
    QPushButton#opsNavBtn:checked {{
        background: {sel_bg};
        color: {sel_fg};
        font-weight: 600;
    }}
    QPushButton#opsNewBtn {{
        text-align: left;
        padding: 3px 6px;
        border: none;
        border-radius: {t["radius_sm"]};
        background: transparent;
        color: {t["text_muted"]};
        font-size: 10px;
        min-height: 18px;
    }}
    QPushButton#opsNewBtn:hover {{
        background: {t["bg_elevated"]};
        color: {t["text"]};
    }}
    QListWidget#opsTabList {{
        background: {t["bg_panel"]};
        border: none;
        color: {t["text"]};
        outline: none;
        font-size: 11px;
    }}
    QListWidget#opsTabList::item {{
        padding: 3px 6px;
        border-radius: {t["radius_sm"]};
    }}
    QListWidget#opsTabList::item:hover {{
        background: {t["bg_elevated"]};
    }}
    QListWidget#opsTabList::item:selected {{
        background: {sel_bg};
        color: {sel_fg};
    }}
    QLabel#opsUser {{
        color: {t["text_muted"]};
        font-size: 10px;
        padding: 6px 4px 4px 4px;
    }}
    """