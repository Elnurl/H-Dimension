"""Desktop login dialog used by SecureAnomalyDetectionTool."""

from __future__ import annotations

from PyQt5.QtCore import QPointF, Qt
from PyQt5.QtGui import QColor, QPainter
from PyQt5.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
)

# Login runs before the main stylesheet, so the splash palette is applied locally.
_LOGIN_DIALOG_QSS = """
QDialog {
    background-color: #0b0b0d;
}
QLabel#loginBrand {
    color: #f4f4f5;
    font-size: 15px;
    font-weight: 700;
    letter-spacing: 1px;
}
QLabel#loginSub {
    color: #9a9aa3;
    font-size: 10px;
    letter-spacing: 1px;
}
QLabel#loginFieldLabel {
    font-size: 12px;
    font-weight: 600;
    color: #d7d7dc;
}
QLineEdit {
    background-color: #16161a;
    border: 1px solid #3a3a42;
    border-radius: 4px;
    padding: 5px 8px;
    min-height: 26px;
    font-size: 13px;
    color: #f4f4f5;
    selection-background-color: #3a3a42;
}
QLineEdit:focus {
    border: 1px solid #d7d7dc;
}
QPushButton#loginPrimaryBtn {
    background-color: #e8e8ec;
    color: #0b0b0d;
    border: none;
    border-radius: 4px;
    font-weight: 700;
    font-size: 13px;
    min-height: 34px;
    padding: 6px 12px;
}
QPushButton#loginPrimaryBtn:hover {
    background-color: #ffffff;
}
QPushButton#loginPrimaryBtn:pressed {
    background-color: #c8c8ce;
}
QPushButton#loginCancelBtn {
    background-color: #2a2a30;
    color: #f4f4f5;
    border: 1px solid #3a3a42;
    border-radius: 4px;
    font-weight: 700;
    font-size: 13px;
    min-height: 34px;
    padding: 6px 12px;
}
QPushButton#loginCancelBtn:hover {
    background-color: #3a3a42;
}
QPushButton#loginCancelBtn:pressed {
    background-color: #1c1c22;
}
"""


class LoginDialog(QDialog):
    def __init__(self, user_manager, parent=None):
        super().__init__(parent)
        self.user_manager = user_manager
        self.authenticated = False
        self.username = None
        self.role = None
        self.auth_provider = "local"
        self._build_ui()

    def _build_ui(self) -> None:
        from app.ui.branding import load_product_logo, product_window_icon

        self.setWindowTitle("Login")
        icon = product_window_icon()
        if not icon.isNull():
            self.setWindowIcon(icon)
        self.setFixedSize(420, 500)
        self.setSizeGripEnabled(False)
        self.setStyleSheet(_LOGIN_DIALOG_QSS)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(36, 28, 36, 54)
        layout.setSpacing(4)

        logo = QLabel()
        logo.setAlignment(Qt.AlignCenter)
        pix = load_product_logo(light=True, width=118, height=118)
        if not pix.isNull():
            logo.setPixmap(pix)
            logo.setFixedHeight(pix.height() + 4)
        layout.addWidget(logo)

        brand = QLabel("H DIMENSION")
        brand.setObjectName("loginBrand")
        brand.setAlignment(Qt.AlignCenter)
        layout.addWidget(brand)
        layout.addSpacing(6)

        sub = QLabel("DIMENSIONAL COMPUTING")
        sub.setObjectName("loginSub")
        sub.setAlignment(Qt.AlignCenter)
        layout.addWidget(sub)

        layout.addSpacing(12)

        username_label = QLabel("Username:")
        username_label.setObjectName("loginFieldLabel")
        layout.addWidget(username_label)
        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("Enter username")
        layout.addWidget(self.username_input)

        layout.addSpacing(6)

        password_label = QLabel("Password:")
        password_label.setObjectName("loginFieldLabel")
        layout.addWidget(password_label)
        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("Enter password")
        self.password_input.setEchoMode(QLineEdit.Password)
        layout.addWidget(self.password_input)

        self.status_label = QLabel("")
        self.status_label.setWordWrap(True)
        self.status_label.setStyleSheet("color: #f0a0a0; font-size: 12px;")
        self.status_label.setAlignment(Qt.AlignCenter)
        self.status_label.setFixedHeight(18)
        layout.addWidget(self.status_label)

        layout.addSpacing(4)

        button_layout = QHBoxLayout()
        button_layout.setSpacing(10)
        exp = QSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

        self.login_button = QPushButton("Login")
        self.login_button.setObjectName("loginPrimaryBtn")
        self.login_button.setDefault(True)
        self.login_button.setAutoDefault(True)
        self.login_button.setSizePolicy(exp)
        self.login_button.clicked.connect(self.attempt_login)

        self.cancel_button = QPushButton("Cancel")
        self.cancel_button.setObjectName("loginCancelBtn")
        self.cancel_button.setAutoDefault(False)
        self.cancel_button.setSizePolicy(exp)
        self.cancel_button.clicked.connect(self.reject)

        button_layout.addWidget(self.login_button, 1)
        button_layout.addWidget(self.cancel_button, 1)
        layout.addLayout(button_layout)

    def paintEvent(self, event) -> None:  # noqa: N802
        from app.ui.splash_screen import paint_cube_cluster

        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.fillRect(self.rect(), QColor("#0b0b0d"))
        paint_cube_cluster(painter, origin=QPointF(14, 12), flip_x=False, flip_y=False, size=4.2)
        paint_cube_cluster(
            painter,
            origin=QPointF(self.width() - 14, self.height() - 10),
            flip_x=True,
            flip_y=True,
            size=4.2,
        )
        painter.end()

    def attempt_login(self):
        username = self.username_input.text().strip()
        password = self.password_input.text()

        if not username or not password:
            self.status_label.setText("Username and password required")
            return

        authenticated, role, message, require_password_change, auth_context = (
            self.user_manager.authenticate_user(username, password)
        )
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

    def _enforce_password_change(self, username):
        QMessageBox.information(
            self,
            "Password Update Required",
            "For security, you must set a new password before continuing.",
        )

        while True:
            new_password, ok = QInputDialog.getText(
                self,
                "Set New Password",
                "Enter a new strong password:",
                QLineEdit.Password,
            )
            if not ok:
                return False, "Password change is required to continue."

            confirm_password, ok_confirm = QInputDialog.getText(
                self,
                "Confirm Password",
                "Re-enter your new password:",
                QLineEdit.Password,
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

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key_Return, Qt.Key_Enter):
            self.attempt_login()
        else:
            super().keyPressEvent(event)
