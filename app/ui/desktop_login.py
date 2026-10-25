"""Desktop login dialog used by SecureAnomalyDetectionTool."""

from __future__ import annotations

import time
from pathlib import Path

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QPixmap
from PyQt5.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)

from app.ui.login_dialog import load_azercosmos_logo

class LoginDialog(QDialog):
    def __init__(self, user_manager, parent=None):
        super().__init__(parent)
        self.user_manager = user_manager
        self.authenticated = False
        self.username = None
        self.role = None
        self.auth_provider = "local"
        
        self.setWindowTitle("SDA v4.0 — Sign In")
        self.setFixedSize(500, 450)
        self.setStyleSheet("""
            QDialog {
                background-color: white;
            }
            QLabel {
                color: #333;
                font-size: 14px;
                font-weight: bold;
            }
            QLineEdit {
                padding: 8px;
                border: 1px solid #ccc;
                border-radius: 4px;
                min-height: 30px;
                font-size: 14px;
            }
            QPushButton {
                background-color: #2196F3;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                min-width: 100px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #1976D2;
            }
        """)
        
        layout = QVBoxLayout(self)
        layout.setSpacing(8)  # Reduced spacing
        layout.setContentsMargins(20, 20, 20, 20)  # Reduced margins
        
        # Logo (bundled asset — do not depend on a Desktop path)
        logo_label = QLabel()
        logo_label.setAlignment(Qt.AlignCenter)
        try:
            from app.ui.login_dialog import load_azercosmos_logo

            logo_pixmap = load_azercosmos_logo(width=400, height=100)
        except Exception:
            logo_path = Path(__file__).resolve().parent / "app" / "ui" / "assets" / "azercosmos-logo.png"
            logo_pixmap = QPixmap(str(logo_path))
            if not logo_pixmap.isNull():
                logo_pixmap = logo_pixmap.scaled(400, 100, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        if not logo_pixmap.isNull():
            logo_label.setPixmap(logo_pixmap)
        else:
            logo_label.setText("Azercosmos")
            logo_label.setStyleSheet("font-size: 20px; font-weight: 700; color: #2f6fad;")
        layout.addWidget(logo_label)
        
        # Add some spacing
        layout.addSpacing(10)  # Reduced spacing
        
        # Username field
        username_label = QLabel("Username:")
        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("Enter username")
        layout.addWidget(username_label)
        layout.addWidget(self.username_input)
        
        # Password field
        password_label = QLabel("Password:")
        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("Enter password")
        self.password_input.setEchoMode(QLineEdit.Password)
        layout.addWidget(password_label)
        layout.addWidget(self.password_input)
        
        # Add some spacing
        layout.addSpacing(10)  # Reduced spacing
        
        # Buttons
        button_layout = QHBoxLayout()
        button_layout.setSpacing(10)  # Reduced spacing
        self.login_button = QPushButton("Login")
        self.login_button.clicked.connect(self.attempt_login)
        self.cancel_button = QPushButton("Cancel")
        self.cancel_button.clicked.connect(self.reject)
        self.cancel_button.setStyleSheet("""
            QPushButton {
                background-color: #757575;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #616161;
            }
        """)
        
        button_layout.addWidget(self.login_button)
        button_layout.addWidget(self.cancel_button)
        layout.addLayout(button_layout)
        
        # Status label
        self.status_label = QLabel("")
        self.status_label.setWordWrap(True)
        self.status_label.setStyleSheet("color: red; font-size: 14px; font-weight: bold;")
        self.status_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.status_label)
        
    def attempt_login(self):
        username = self.username_input.text()
        password = self.password_input.text()
        
        if not username or not password:
            self.status_label.setText("Username and password required")
            return
        
        authenticated, role, message, require_password_change, auth_context = self.user_manager.authenticate_user(username, password)
        if authenticated:
            if require_password_change:
                changed, change_msg = self._enforce_password_change(username)
                if not changed:
                    self.status_label.setText(change_msg)
                    return
            
            self.authenticated = True
            self.username = (auth_context or {}).get("resolved_username", username)
            self.role = role
            self.auth_provider = (auth_context or {}).get("auth_provider", "local")
            self.accept()
        else:
            self.status_label.setText(message or "Invalid username or password")
            # Slow down brute force attempts
            time.sleep(1)
    
    def _enforce_password_change(self, username):
        """Force user to set a new password before entering the app."""
        QMessageBox.information(
            self,
            "Password Update Required",
            "For security, you must set a new password before continuing."
        )
        
        while True:
            new_password, ok = QInputDialog.getText(
                self,
                "Set New Password",
                "Enter a new strong password:",
                QLineEdit.Password
            )
            if not ok:
                return False, "Password change is required to continue."
            
            confirm_password, ok_confirm = QInputDialog.getText(
                self,
                "Confirm Password",
                "Re-enter your new password:",
                QLineEdit.Password
            )
            if not ok_confirm:
                return False, "Password change is required to continue."
            
            if new_password != confirm_password:
                QMessageBox.warning(self, "Mismatch", "Passwords do not match. Please try again.")
                continue
            
            success, update_msg = self.user_manager.update_password(username, new_password)
            if success:
                QMessageBox.information(self, "Password Updated", "Password changed successfully.")
                return True, update_msg
            
            QMessageBox.warning(self, "Invalid Password", update_msg)
    
    # Add keyPressEvent to handle Enter key
    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Return or event.key() == Qt.Key_Enter:
            self.attempt_login()
        else:
            super().keyPressEvent(event)
