"""Desktop ThemeManager (stylesheet dicts used by SecureAnomalyDetectionTool)."""

from __future__ import annotations

class ThemeManager:
    """Manages light and dark themes for the application"""
    
    def __init__(self):
        self.current_theme = "light"  # Default theme
        
    def get_light_theme(self):
        """Returns light theme stylesheet"""
        return {
            "main_window": """
                QMainWindow {
                    background-color: #ffffff;
                    color: #333333;
                }
                QTabWidget::pane {
                    border: 1px solid #cccccc;
                    background-color: #ffffff;
                }
                QTabBar::tab {
                    background-color: #f0f0f0;
                    color: #333333;
                    padding: 8px 12px;
                    border: 1px solid #cccccc;
                    border-bottom: none;
                    margin-right: 2px;
                }
                QTabBar::tab:selected {
                    background-color: #ffffff;
                    border-bottom: 1px solid #ffffff;
                }
                QTabBar::tab:hover {
                    background-color: #e0e0e0;
                }
            """,
            
            "groupbox": """
                QGroupBox {
                    font-weight: bold;
                    border: 2px solid #cccccc;
                    border-radius: 8px;
                    margin-top: 1ex;
                    background-color: #fafafa;
                    color: #333333;
                }
                QGroupBox::title {
                    subcontrol-origin: margin;
                    left: 10px;
                    padding: 0 5px 0 5px;
                    color: #2196F3;
                }
            """,
            
            "button_primary": """
                QPushButton {
                    background-color: #2196F3;
                    color: white;
                    border: none;
                    padding: 8px 16px;
                    border-radius: 4px;
                    font-weight: bold;
                    min-width: 80px;
                }
                QPushButton:hover {
                    background-color: #1976D2;
                }
                QPushButton:pressed {
                    background-color: #1565C0;
                }
                QPushButton:disabled {
                    background-color: #cccccc;
                    color: #666666;
                }
            """,
            
            "button_secondary": """
                QPushButton {
                    background-color: #f5f5f5;
                    color: #333333;
                    border: 1px solid #cccccc;
                    padding: 8px 16px;
                    border-radius: 4px;
                    font-weight: bold;
                    min-width: 80px;
                }
                QPushButton:hover {
                    background-color: #e0e0e0;
                    border-color: #999999;
                }
                QPushButton:pressed {
                    background-color: #d0d0d0;
                }
            """,
            
            "button_danger": """
                QPushButton {
                    background-color: #f44336;
                    color: white;
                    border: none;
                    padding: 8px 16px;
                    border-radius: 4px;
                    font-weight: bold;
                    min-width: 80px;
                }
                QPushButton:hover {
                    background-color: #d32f2f;
                }
                QPushButton:pressed {
                    background-color: #c62828;
                }
            """,
            
            "input": """
                QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox {
                    padding: 8px;
                    border: 1px solid #cccccc;
                    border-radius: 4px;
                    background-color: #ffffff;
                    color: #333333;
                    selection-background-color: #2196F3;
                }
                QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus {
                    border-color: #2196F3;
                }
            """,
            
            "table": """
                QTableWidget {
                    background-color: #ffffff;
                    alternate-background-color: #f5f5f5;
                    color: #333333;
                    gridline-color: #e0e0e0;
                    border: 1px solid #cccccc;
                }
                QTableWidget::item {
                    padding: 8px;
                    border-bottom: 1px solid #e0e0e0;
                }
                QTableWidget::item:selected {
                    background-color: #2196F3;
                    color: white;
                }
                QHeaderView::section {
                    background-color: #f0f0f0;
                    color: #333333;
                    padding: 8px;
                    border: 1px solid #cccccc;
                    font-weight: bold;
                }
            """,
            
            "statusbar": """
                QStatusBar {
                    background-color: #f0f0f0;
                    color: #333333;
                    border-top: 1px solid #cccccc;
                }
            """,
            
            "toolbar": """
                QToolBar {
                    spacing: 10px;
                    padding: 5px;
                    background-color: #f8f9fa;
                    border-bottom: 1px solid #dee2e6;
                }
                QToolButton {
                    background-color: #ffffff;
                    color: #333333;
                    border: 1px solid #cccccc;
                    padding: 8px 15px;
                    border-radius: 4px;
                    font-weight: bold;
                }
                QToolButton:hover {
                    background-color: #e0e0e0;
                    border-color: #999999;
                }
                QToolButton:pressed {
                    background-color: #d0d0d0;
                }
            """
        }
    
    def get_dark_theme(self):
        """Returns dark theme stylesheet"""
        return {
            "main_window": """
                QMainWindow {
                    background-color: #2b2b2b;
                    color: #ffffff;
                }
                QTabWidget::pane {
                    border: 1px solid #555555;
                    background-color: #2b2b2b;
                }
                QTabBar::tab {
                    background-color: #404040;
                    color: #ffffff;
                    padding: 8px 12px;
                    border: 1px solid #555555;
                    border-bottom: none;
                    margin-right: 2px;
                }
                QTabBar::tab:selected {
                    background-color: #2b2b2b;
                    border-bottom: 1px solid #2b2b2b;
                }
                QTabBar::tab:hover {
                    background-color: #505050;
                }
            """,
            
            "groupbox": """
                QGroupBox {
                    font-weight: bold;
                    border: 2px solid #555555;
                    border-radius: 8px;
                    margin-top: 1ex;
                    background-color: #353535;
                    color: #ffffff;
                }
                QGroupBox::title {
                    subcontrol-origin: margin;
                    left: 10px;
                    padding: 0 5px 0 5px;
                    color: #64B5F6;
                }
            """,
            
            "button_primary": """
                QPushButton {
                    background-color: #1976D2;
                    color: white;
                    border: none;
                    padding: 8px 16px;
                    border-radius: 4px;
                    font-weight: bold;
                    min-width: 80px;
                }
                QPushButton:hover {
                    background-color: #1565C0;
                }
                QPushButton:pressed {
                    background-color: #0D47A1;
                }
                QPushButton:disabled {
                    background-color: #555555;
                    color: #888888;
                }
            """,
            
            "button_secondary": """
                QPushButton {
                    background-color: #404040;
                    color: #ffffff;
                    border: 1px solid #666666;
                    padding: 8px 16px;
                    border-radius: 4px;
                    font-weight: bold;
                    min-width: 80px;
                }
                QPushButton:hover {
                    background-color: #505050;
                    border-color: #888888;
                }
                QPushButton:pressed {
                    background-color: #606060;
                }
            """,
            
            "button_danger": """
                QPushButton {
                    background-color: #d32f2f;
                    color: white;
                    border: none;
                    padding: 8px 16px;
                    border-radius: 4px;
                    font-weight: bold;
                    min-width: 80px;
                }
                QPushButton:hover {
                    background-color: #c62828;
                }
                QPushButton:pressed {
                    background-color: #b71c1c;
                }
            """,
            
            "input": """
                QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox {
                    padding: 8px;
                    border: 1px solid #666666;
                    border-radius: 4px;
                    background-color: #404040;
                    color: #ffffff;
                    selection-background-color: #1976D2;
                }
                QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus {
                    border-color: #64B5F6;
                }
                QComboBox::drop-down {
                    background-color: #404040;
                    border: none;
                }
                QComboBox::down-arrow {
                    color: #ffffff;
                }
            """,
            
            "table": """
                QTableWidget {
                    background-color: #2b2b2b;
                    alternate-background-color: #353535;
                    color: #ffffff;
                    gridline-color: #555555;
                    border: 1px solid #666666;
                }
                QTableWidget::item {
                    padding: 8px;
                    border-bottom: 1px solid #555555;
                }
                QTableWidget::item:selected {
                    background-color: #1976D2;
                    color: white;
                }
                QHeaderView::section {
                    background-color: #404040;
                    color: #ffffff;
                    padding: 8px;
                    border: 1px solid #666666;
                    font-weight: bold;
                }
            """,
            
            "statusbar": """
                QStatusBar {
                    background-color: #404040;
                    color: #ffffff;
                    border-top: 1px solid #666666;
                }
            """,
            
            "toolbar": """
                QToolBar {
                    spacing: 10px;
                    padding: 5px;
                    background-color: #353535;
                    border-bottom: 1px solid #666666;
                }
                QToolButton {
                    background-color: #404040;
                    color: #ffffff;
                    border: 1px solid #666666;
                    padding: 8px 15px;
                    border-radius: 4px;
                    font-weight: bold;
                }
                QToolButton:hover {
                    background-color: #505050;
                    border-color: #888888;
                }
                QToolButton:pressed {
                    background-color: #606060;
                }
            """
        }
    
    def get_current_theme(self):
        """Returns the current theme styles"""
        if self.current_theme == "dark":
            return self.get_dark_theme()
        else:
            return self.get_light_theme()
    
    def switch_theme(self):
        """Switch between light and dark themes"""
        self.current_theme = "dark" if self.current_theme == "light" else "light"
        return self.current_theme
