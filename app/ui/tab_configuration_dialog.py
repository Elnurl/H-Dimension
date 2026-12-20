"""Create/edit monitoring-tab dialog used by the desktop shell."""

from __future__ import annotations

import datetime
import os
import uuid
from pathlib import Path

import numpy as np
import pandas as pd
from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QAction,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QMessageBox,
    QPushButton,
    QToolButton,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from app.alerts.email_policy import is_deliverable_alert_email
from app.models.model_types import (
    catalog_display_name,
    format_model_catalog_label,
    get_supported_model_names,
)

class TabConfigurationDialog(QDialog):
    """Dialog for configuring a new custom monitoring tab"""
    
    def __init__(self, parent=None, existing_config=None):
        super().__init__(parent)
        self.existing_config = existing_config
        self.config = None
        self.initUI()
    
    def initUI(self):
        """Initialize the configuration dialog UI"""
        self.setWindowTitle("Configure Monitoring Tab" if not self.existing_config else "Edit Monitoring Tab")
        self.setMinimumSize(560, 520)
        self.resize(620, 760)

        dialog_layout = QVBoxLayout(self)
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        content_widget = QWidget()
        layout = QVBoxLayout(content_widget)

        # Tab Title
        title_group = QGroupBox("Tab Information")
        title_layout = QVBoxLayout()
        title_input_layout = QHBoxLayout()
        title_input_layout.addWidget(QLabel("Tab Title:"))
        self.title_input = QLineEdit()
        if self.existing_config:
            self.title_input.setText(self.existing_config.get('title', ''))
        else:
            self.title_input.setPlaceholderText("e.g., EPS Data Monitoring and Health")
        title_input_layout.addWidget(self.title_input)
        title_layout.addLayout(title_input_layout)
        title_group.setLayout(title_layout)
        layout.addWidget(title_group)

        # Data Source
        source_group = QGroupBox("Data Source")
        source_layout = QVBoxLayout()
        source_path_layout = QHBoxLayout()
        source_path_layout.addWidget(QLabel("Data Folder:"))
        self.data_folder_input = QLineEdit()
        self.data_folder_input.setReadOnly(True)
        if self.existing_config:
            self.data_folder_input.setText(self.existing_config.get('data_folder', ''))
        browse_folder_btn = QPushButton("Browse...")
        browse_folder_btn.clicked.connect(self.browse_data_folder)
        source_path_layout.addWidget(self.data_folder_input)
        self.browse_folder_btn = browse_folder_btn
        source_path_layout.addWidget(self.browse_folder_btn)
        source_layout.addLayout(source_path_layout)

        file_type_row = QHBoxLayout()
        file_type_row.addWidget(QLabel("File Type:"))
        self.file_type_combo = QComboBox()
        self.file_type_combo.addItems(["CSV", "JSON"])
        if self.existing_config:
            ft = self.existing_config.get("data_file_type", "CSV")
            idx = self.file_type_combo.findText(ft)
            if idx >= 0:
                self.file_type_combo.setCurrentIndex(idx)
        file_type_row.addWidget(self.file_type_combo)
        file_type_row.addStretch()
        source_layout.addLayout(file_type_row)
        self.file_type_combo.currentTextChanged.connect(lambda _t: self._refresh_feature_checklist())

        dataset_mode_row = QHBoxLayout()
        dataset_mode_row.addWidget(QLabel("Dataset Window:"))
        self.dataset_mode_combo = QComboBox()
        self.dataset_mode_combo.addItems([
            "Full Latest File",
            "Daily",
            "Weekly",
            "Monthly",
        ])
        if self.existing_config:
            dm = self.existing_config.get("dataset_mode", "Full Latest File")
            idx = self.dataset_mode_combo.findText(dm)
            if idx >= 0:
                self.dataset_mode_combo.setCurrentIndex(idx)
        dataset_mode_row.addWidget(self.dataset_mode_combo)
        dataset_mode_row.addStretch()
        source_layout.addLayout(dataset_mode_row)

        source_layout.addWidget(QLabel("Telemetry Features (optional — unchecked = use all numeric):"))
        self.features_list = QListWidget()
        self.features_list.setMaximumHeight(120)
        self.features_list.setSelectionMode(QAbstractItemView.NoSelection)
        source_layout.addWidget(self.features_list)
        if self.existing_config and self.existing_config.get("data_folder"):
            self._refresh_feature_checklist()

        source_group.setLayout(source_layout)
        layout.addWidget(source_group)

        # Input Mode / Stream Connector
        input_mode_group = QGroupBox("Input Mode")
        input_mode_layout = QVBoxLayout()

        self.active_device_monitoring_checkbox = QCheckBox(
            "Active Device Monitoring (Serial ingestion)"
        )
        if self.existing_config:
            self.active_device_monitoring_checkbox.setChecked(
                bool(self.existing_config.get("active_device_monitoring_enabled", False))
            )
        input_mode_layout.addWidget(self.active_device_monitoring_checkbox)

        input_mode_row = QHBoxLayout()
        input_mode_row.addWidget(QLabel("Source Type:"))
        self.input_mode_combo = QComboBox()
        self.input_mode_combo.addItems(["CSV Polling", "MQTT Stream", "OPC-UA Stream"])
        if self.existing_config:
            configured_mode = self.existing_config.get("input_mode", "CSV Polling")
            mode_idx = self.input_mode_combo.findText(configured_mode)
            if mode_idx >= 0:
                self.input_mode_combo.setCurrentIndex(mode_idx)
        input_mode_row.addWidget(self.input_mode_combo)
        input_mode_row.addStretch()
        input_mode_layout.addLayout(input_mode_row)

        self.stream_settings_widget = QWidget()
        stream_form = QFormLayout(self.stream_settings_widget)

        self.mqtt_broker_input = QLineEdit()
        self.mqtt_broker_input.setPlaceholderText("e.g., localhost")
        self.mqtt_port_input = QSpinBox()
        self.mqtt_port_input.setRange(1, 65535)
        self.mqtt_port_input.setValue(1883)
        self.mqtt_topic_input = QLineEdit()
        self.mqtt_topic_input.setPlaceholderText("e.g., telemetry/satellite/eps")

        self.opcua_endpoint_input = QLineEdit()
        self.opcua_endpoint_input.setPlaceholderText("e.g., opc.tcp://127.0.0.1:4840")
        self.opcua_nodes_input = QLineEdit()
        self.opcua_nodes_input.setPlaceholderText("e.g., ns=2;i=2,ns=2;i=3")

        if self.existing_config:
            self.mqtt_broker_input.setText(self.existing_config.get("mqtt_broker", ""))
            self.mqtt_port_input.setValue(int(self.existing_config.get("mqtt_port", 1883)))
            self.mqtt_topic_input.setText(self.existing_config.get("mqtt_topic", ""))
            self.opcua_endpoint_input.setText(self.existing_config.get("opcua_endpoint", ""))
            self.opcua_nodes_input.setText(self.existing_config.get("opcua_nodes", ""))

        stream_form.addRow("MQTT Broker:", self.mqtt_broker_input)
        stream_form.addRow("MQTT Port:", self.mqtt_port_input)
        stream_form.addRow("MQTT Topic:", self.mqtt_topic_input)
        stream_form.addRow("OPC-UA Endpoint:", self.opcua_endpoint_input)
        stream_form.addRow("OPC-UA Nodes:", self.opcua_nodes_input)
        input_mode_layout.addWidget(self.stream_settings_widget)

        self.serial_settings_widget = QWidget()
        serial_form = QFormLayout(self.serial_settings_widget)
        self.serial_port_input = QLineEdit()
        self.serial_port_input.setPlaceholderText("e.g., COM3 or /dev/ttyUSB0")
        self.serial_baud_spin = QSpinBox()
        self.serial_baud_spin.setRange(1200, 2000000)
        self.serial_baud_spin.setValue(115200)
        self.serial_delimiter_input = QLineEdit(",")
        self.serial_delimiter_input.setMaxLength(2)
        self.serial_fields_input = QLineEdit()
        self.serial_fields_input.setPlaceholderText("e.g., ch1,ch2,temp,pressure")
        if self.existing_config:
            self.serial_port_input.setText(self.existing_config.get("serial_port", ""))
            self.serial_baud_spin.setValue(int(self.existing_config.get("serial_baudrate", 115200)))
            self.serial_delimiter_input.setText(self.existing_config.get("serial_delimiter", ","))
            self.serial_fields_input.setText(",".join(self.existing_config.get("serial_fields", [])))
        serial_form.addRow("Serial Port:", self.serial_port_input)
        serial_form.addRow("Baudrate:", self.serial_baud_spin)
        serial_form.addRow("Delimiter:", self.serial_delimiter_input)
        serial_form.addRow("Field names:", self.serial_fields_input)
        input_mode_layout.addWidget(self.serial_settings_widget)

        input_mode_group.setLayout(input_mode_layout)
        layout.addWidget(input_mode_group)
        self.input_mode_combo.currentTextChanged.connect(self._on_input_mode_changed)
        self.active_device_monitoring_checkbox.toggled.connect(self._on_device_monitoring_toggled)
        self._on_input_mode_changed(self.input_mode_combo.currentText())
        self._on_device_monitoring_toggled(self.active_device_monitoring_checkbox.isChecked())

        # Subsystem Grouping
        subsystem_group = QGroupBox("Subsystem Grouping (Optional)")
        subsystem_layout = QVBoxLayout()

        subsystem_name_layout = QHBoxLayout()
        subsystem_name_layout.addWidget(QLabel("Subsystem Name:"))
        self.subsystem_name_input = QLineEdit()
        if self.existing_config:
            self.subsystem_name_input.setText(self.existing_config.get('subsystem_name', '') or '')
        self.subsystem_name_input.setPlaceholderText("e.g., EPS, Power System, Thermal Control")
        subsystem_name_layout.addWidget(self.subsystem_name_input)
        subsystem_layout.addLayout(subsystem_name_layout)

        subsystem_group.setLayout(subsystem_layout)
        layout.addWidget(subsystem_group)

        # Model Configuration - Multi-model selection
        model_group = QGroupBox("Model Configuration")
        model_layout = QVBoxLayout()

        selection_controls_layout = QHBoxLayout()
        selection_controls_layout.addWidget(QLabel("Model Selection:"))
        select_all_models_btn = QPushButton("Select All")
        clear_models_btn = QPushButton("Clear")
        select_all_models_btn.clicked.connect(self._select_all_initial_models)
        clear_models_btn.clicked.connect(self._clear_all_initial_models)
        selection_controls_layout.addWidget(select_all_models_btn)
        selection_controls_layout.addWidget(clear_models_btn)
        selection_controls_layout.addStretch()
        model_layout.addLayout(selection_controls_layout)

        self.model_multi_list = QListWidget()
        self.model_multi_list.setMaximumHeight(180)
        self.model_multi_list.setSelectionMode(QAbstractItemView.NoSelection)
        available_models = get_supported_model_names()
        existing_model_names = []
        if self.existing_config:
            existing_model_names = [m.get("model_type") for m in self.existing_config.get("models", []) if m.get("model_type")]

        for model_name in available_models:
            item = QListWidgetItem(format_model_catalog_label(model_name))
            item.setData(Qt.UserRole, model_name)
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            checked = bool(existing_model_names and model_name in existing_model_names)
            item.setCheckState(Qt.Checked if checked else Qt.Unchecked)
            self.model_multi_list.addItem(item)
        model_layout.addWidget(self.model_multi_list)

        model_selection_layout = QHBoxLayout()
        model_selection_layout.addWidget(QLabel("Primary Model:"))
        self.model_combo = QComboBox()
        self.model_combo.addItems(available_models)
        if self.existing_config:
            models_list = self.existing_config.get('models', [])
            if models_list and len(models_list) > 0:
                model_name = models_list[0].get('model_type', 'Isolation Forest')
            else:
                model_name = self.existing_config.get('model_type', 'Isolation Forest')
            index = self.model_combo.findText(model_name)
            if index >= 0:
                self.model_combo.setCurrentIndex(index)
        model_selection_layout.addWidget(self.model_combo)
        model_selection_layout.addStretch()
        model_layout.addLayout(model_selection_layout)

        params_scroll = QScrollArea()
        params_scroll.setWidgetResizable(True)
        params_scroll.setMaximumHeight(200)
        params_widget = QWidget()
        self.params_layout = QFormLayout(params_widget)
        self.params_layout.setSpacing(5)
        params_scroll.setWidget(params_widget)
        model_layout.addWidget(params_scroll)
        self.params_widgets = {}

        self.model_combo.currentTextChanged.connect(self.update_model_parameters)
        self.model_multi_list.itemChanged.connect(self._on_model_selection_changed)
        self._sync_primary_model_combo_with_selection()
        self.update_model_parameters()

        model_group.setLayout(model_layout)
        layout.addWidget(model_group)

        # Monitoring Schedule
        schedule_group = QGroupBox("Monitoring Schedule")
        schedule_layout = QVBoxLayout()

        schedule_type_layout = QHBoxLayout()
        schedule_type_layout.addWidget(QLabel("Schedule Type:"))
        self.schedule_type_combo = QComboBox()
        self.schedule_type_combo.addItems(["Continuous", "On-Demand", "Scheduled"])
        if self.existing_config:
            schedule_type = self.existing_config.get('schedule_type', 'Continuous')
            idx = self.schedule_type_combo.findText(schedule_type)
            if idx >= 0:
                self.schedule_type_combo.setCurrentIndex(idx)
        schedule_type_layout.addWidget(self.schedule_type_combo)
        schedule_type_layout.addStretch()
        schedule_layout.addLayout(schedule_type_layout)

        self.interval_widget = QWidget()
        interval_layout = QHBoxLayout(self.interval_widget)
        interval_layout.setContentsMargins(0, 0, 0, 0)
        interval_layout.addWidget(QLabel("Check Interval:"))

        self.interval_hours = QSpinBox()
        self.interval_hours.setRange(0, 23)
        self.interval_hours.setSuffix(" h")
        if self.existing_config:
            interval_ms = self.existing_config.get('interval_ms', 300000) // 3600000
            self.interval_hours.setValue(interval_ms)

        self.interval_minutes = QSpinBox()
        self.interval_minutes.setRange(0, 59)
        self.interval_minutes.setSuffix(" m")
        if self.existing_config:
            interval_ms = self.existing_config.get('interval_ms', 300000)
            remaining_minutes = (interval_ms // 60000) % 60
            self.interval_minutes.setValue(remaining_minutes)

        self.interval_seconds = QSpinBox()
        self.interval_seconds.setRange(0, 59)
        self.interval_seconds.setSuffix(" s")
        if self.existing_config:
            interval_ms = self.existing_config.get('interval_ms', 300000)
            remaining_seconds = (interval_ms // 1000) % 60
            self.interval_seconds.setValue(remaining_seconds)
        else:
            self.interval_minutes.setValue(5)

        interval_layout.addWidget(self.interval_hours)
        interval_layout.addWidget(self.interval_minutes)
        interval_layout.addWidget(self.interval_seconds)
        interval_layout.addStretch()
        schedule_layout.addWidget(self.interval_widget)

        self.utc_schedule_widget = QWidget()
        utc_layout = QHBoxLayout(self.utc_schedule_widget)
        utc_layout.setContentsMargins(0, 0, 0, 0)
        utc_layout.addWidget(QLabel("Run At (UTC):"))

        self.utc_hour_spin = QSpinBox()
        self.utc_hour_spin.setRange(0, 23)
        self.utc_hour_spin.setSuffix(" h")
        self.utc_minute_spin = QSpinBox()
        self.utc_minute_spin.setRange(0, 59)
        self.utc_minute_spin.setSuffix(" m")

        if self.existing_config:
            self.utc_hour_spin.setValue(int(self.existing_config.get("schedule_utc_hour", 0)))
            self.utc_minute_spin.setValue(int(self.existing_config.get("schedule_utc_minute", 0)))
        else:
            self.utc_hour_spin.setValue(0)
            self.utc_minute_spin.setValue(0)

        utc_layout.addWidget(self.utc_hour_spin)
        utc_layout.addWidget(self.utc_minute_spin)
        utc_layout.addStretch()
        schedule_layout.addWidget(self.utc_schedule_widget)

        self.schedule_type_combo.currentTextChanged.connect(self._on_schedule_type_changed)
        self._on_schedule_type_changed(self.schedule_type_combo.currentText())

        schedule_group.setLayout(schedule_layout)
        layout.addWidget(schedule_group)

        # Operational limits
        ops_group = QGroupBox("Operational Settings")
        ops_layout = QFormLayout()
        self.max_training_rows_spin = QSpinBox()
        self.max_training_rows_spin.setRange(1000, 2000000)
        self.max_training_rows_spin.setSingleStep(10000)
        self.max_training_rows_spin.setValue(
            int(self.existing_config.get("max_training_rows", 100000)) if self.existing_config else 100000
        )
        self.monitoring_window_spin = QSpinBox()
        self.monitoring_window_spin.setRange(50, 500000)
        self.monitoring_window_spin.setSingleStep(100)
        self.monitoring_window_spin.setValue(
            int(self.existing_config.get("monitoring_window_rows", 500)) if self.existing_config else 500
        )
        ops_layout.addRow("Max rows for training:", self.max_training_rows_spin)
        ops_layout.addRow("Monitoring window (latest rows):", self.monitoring_window_spin)
        ops_group.setLayout(ops_layout)
        layout.addWidget(ops_group)

        # Mission Modes (FSM)
        from app.models.fsm import DEFAULT_MISSION_MODES, ensure_fsm_fields

        mission_group = QGroupBox("Mission Modes")
        mission_layout = QVBoxLayout()
        mission_hint = QLabel(
            "Threshold scale widens (e.g. eclipse 1.5) or tightens (safe_mode 0.5) "
            "OBS / fusion anomaly limits for the active operating regime."
        )
        mission_hint.setWordWrap(True)
        mission_layout.addWidget(mission_hint)

        cfg_for_modes = ensure_fsm_fields(dict(self.existing_config or {}))
        saved_modes = {
            str(m.get("name", "")).lower(): m for m in (cfg_for_modes.get("mission_modes") or [])
        }
        self.mission_mode_scale_spins = {}
        for default_mode in DEFAULT_MISSION_MODES:
            name = default_mode["name"]
            saved = saved_modes.get(name, default_mode)
            row = QHBoxLayout()
            row.addWidget(QLabel(f"{name.title()}:"))
            spin = QDoubleSpinBox()
            spin.setRange(0.1, 5.0)
            spin.setSingleStep(0.1)
            spin.setDecimals(2)
            try:
                spin.setValue(float(saved.get("threshold_scale", default_mode["threshold_scale"])))
            except (TypeError, ValueError):
                spin.setValue(float(default_mode["threshold_scale"]))
            spin.setToolTip(str(saved.get("description") or default_mode.get("description") or ""))
            self.mission_mode_scale_spins[name] = spin
            row.addWidget(QLabel("threshold_scale"))
            row.addWidget(spin)
            row.addStretch()
            mission_layout.addLayout(row)

        current_row = QHBoxLayout()
        current_row.addWidget(QLabel("Current mode:"))
        self.current_mission_mode_combo = QComboBox()
        for default_mode in DEFAULT_MISSION_MODES:
            self.current_mission_mode_combo.addItem(default_mode["name"])
        current_name = str(cfg_for_modes.get("current_mission_mode") or "nominal")
        idx = self.current_mission_mode_combo.findText(current_name)
        if idx >= 0:
            self.current_mission_mode_combo.setCurrentIndex(idx)
        current_row.addWidget(self.current_mission_mode_combo)
        current_row.addStretch()
        mission_layout.addLayout(current_row)
        mission_group.setLayout(mission_layout)
        layout.addWidget(mission_group)

        # Email Alert Settings
        email_alert_group = QGroupBox("Email Alert Configuration")
        email_alert_layout = QVBoxLayout()

        self.email_alert_checkbox = QCheckBox("Enable Email Alerts for This Tab")
        self.email_alert_checkbox.setToolTip(
            "OFF by default (MVP). When ON, alert content can leave this machine via SMTP. "
            "Use only on approved networks."
        )
        if self.existing_config:
            self.email_alert_checkbox.setChecked(self.existing_config.get('email_alerts_enabled', False))
        email_egress_hint = QLabel(
            "Note: enabling email alerts can send telemetry summaries off this PC (SMTP egress)."
        )
        email_egress_hint.setWordWrap(True)
        email_egress_hint.setStyleSheet("color: #6b7280; font-size: 11px;")
        email_alert_layout.addWidget(self.email_alert_checkbox)
        email_alert_layout.addWidget(email_egress_hint)

        recipient_layout = QHBoxLayout()
        recipient_layout.addWidget(QLabel("Alert Recipient Emails:"))
        self.alert_email_dropdown_btn = QToolButton()
        self.alert_email_dropdown_btn.setText("Select Recipients")
        self.alert_email_dropdown_btn.setPopupMode(QToolButton.InstantPopup)
        self.alert_email_dropdown_btn.setToolButtonStyle(Qt.ToolButtonTextOnly)
        self.alert_email_dropdown_menu = QMenu(self)
        self.alert_email_dropdown_btn.setMenu(self.alert_email_dropdown_menu)
        recipient_layout.addWidget(self.alert_email_dropdown_btn)
        self.alert_email_selected_label = QLabel("No recipient selected")
        self.alert_email_selected_label.setWordWrap(True)
        recipient_layout.addWidget(self.alert_email_selected_label, 1)
        email_alert_layout.addLayout(recipient_layout)

        self.selected_alert_emails = []
        self._refresh_alert_email_dropdown()

        email_alert_group.setLayout(email_alert_layout)
        layout.addWidget(email_alert_group)

        scroll_area.setWidget(content_widget)
        dialog_layout.addWidget(scroll_area, 1)

        button_layout = QHBoxLayout()
        button_layout.addStretch()
        ok_button = QPushButton("OK")
        ok_button.clicked.connect(self.accept_config)
        cancel_button = QPushButton("Cancel")
        cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(ok_button)
        button_layout.addWidget(cancel_button)
        dialog_layout.addLayout(button_layout)
    
    def browse_data_folder(self):
        """Browse for data folder"""
        folder = QFileDialog.getExistingDirectory(self, "Select Data Folder")
        if folder:
            self.data_folder_input.setText(folder)
            self._refresh_feature_checklist()

    def _refresh_feature_checklist(self):
        """Populate optional per-tab feature checklist from latest data file."""
        self.features_list.clear()
        folder = self.data_folder_input.text().strip()
        if not folder or not os.path.isdir(folder):
            return
        ext = ".csv" if self.file_type_combo.currentText() == "CSV" else ".json"
        files = list(Path(folder).glob(f"*{ext}"))
        if not files:
            return
        latest = max(files, key=os.path.getmtime)
        try:
            if ext == ".csv":
                sample = pd.read_csv(latest, nrows=200)
            else:
                sample = pd.read_json(latest)
                if isinstance(sample, list):
                    sample = pd.DataFrame(sample)
        except Exception:
            return
        from app.models.feature_policy import is_excluded_ml_feature

        saved = set(self.existing_config.get("selected_features", []) if self.existing_config else [])
        use_saved = bool(saved)
        for col in sample.select_dtypes(include=[np.number]).columns:
            if is_excluded_ml_feature(col):
                continue
            item = QListWidgetItem(str(col))
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            checked = (col in saved) if use_saved else True
            item.setCheckState(Qt.Checked if checked else Qt.Unchecked)
            self.features_list.addItem(item)

    def _on_input_mode_changed(self, mode_text):
        """Toggle stream settings visibility by source mode."""
        if hasattr(self, "active_device_monitoring_checkbox") and self.active_device_monitoring_checkbox.isChecked():
            self.stream_settings_widget.setVisible(False)
            return
        is_csv = mode_text == "CSV Polling"
        self.data_folder_input.setEnabled(is_csv)
        self.stream_settings_widget.setVisible(not is_csv)

    def _on_device_monitoring_toggled(self, enabled):
        """Switch between active serial ingestion and passive file monitoring."""
        self.serial_settings_widget.setVisible(bool(enabled))
        self.input_mode_combo.setEnabled(False)
        self.data_folder_input.setEnabled(not bool(enabled))
        if hasattr(self, "browse_folder_btn"):
            self.browse_folder_btn.setEnabled(not bool(enabled))
        self.file_type_combo.setEnabled(not bool(enabled))
        self.dataset_mode_combo.setEnabled(not bool(enabled))
        self.features_list.setEnabled(not bool(enabled))
        self.input_mode_combo.setCurrentText("CSV Polling")
        self.stream_settings_widget.setVisible(False)

    def _on_schedule_type_changed(self, schedule_type):
        """Adapt schedule controls by mode."""
        self.interval_widget.setVisible(schedule_type == "Continuous")
        self.utc_schedule_widget.setVisible(schedule_type == "Scheduled")

    def _get_registered_user_emails(self):
        """Collect registered user emails from UserManager for dropdown."""
        emails = []
        user_manager = getattr(self.parent(), "user_manager", None)
        if user_manager and hasattr(user_manager, "users"):
            for _username, user_data in (user_manager.users or {}).items():
                email = str(user_data.get("email", "")).strip()
                if is_deliverable_alert_email(email):
                    emails.append(email)
        # Unique sorted
        return sorted(set(emails), key=lambda e: e.lower())

    def _update_alert_email_selection_label(self):
        if not self.selected_alert_emails:
            self.alert_email_selected_label.setText("No recipient selected")
            return
        preview = ", ".join(self.selected_alert_emails[:3])
        if len(self.selected_alert_emails) > 3:
            preview += f" (+{len(self.selected_alert_emails) - 3} more)"
        self.alert_email_selected_label.setText(preview)

    def _on_alert_email_action_toggled(self, checked):
        action = self.sender()
        if action is None:
            return
        email = action.data()
        if not email:
            return
        if checked and email not in self.selected_alert_emails:
            self.selected_alert_emails.append(email)
        elif (not checked) and email in self.selected_alert_emails:
            self.selected_alert_emails.remove(email)
        self._update_alert_email_selection_label()

    def _refresh_alert_email_dropdown(self):
        """Build recipient dropdown with registered emails and multi-selection."""
        self.alert_email_dropdown_menu.clear()
        registered_emails = self._get_registered_user_emails()

        # Preload saved values when editing existing config.
        if self.existing_config and not self.selected_alert_emails:
            saved_list = self.existing_config.get("alert_recipient_emails", [])
            if not saved_list:
                raw = str(self.existing_config.get("alert_recipient_email", "")).strip()
                saved_list = [e.strip() for e in raw.split(",") if e.strip()]
            self.selected_alert_emails = list(saved_list)

        if not registered_emails:
            placeholder = QAction("No registered user emails", self)
            placeholder.setEnabled(False)
            self.alert_email_dropdown_menu.addAction(placeholder)
            self._update_alert_email_selection_label()
            return

        for email in registered_emails:
            action = QAction(email, self)
            action.setCheckable(True)
            action.setData(email)
            action.setChecked(email in self.selected_alert_emails)
            action.toggled.connect(self._on_alert_email_action_toggled)
            self.alert_email_dropdown_menu.addAction(action)

        self._update_alert_email_selection_label()

    def _selected_model_names(self):
        """Return checked model names from the multi-select list."""
        names = []
        for i in range(self.model_multi_list.count()):
            item = self.model_multi_list.item(i)
            if item.checkState() == Qt.Checked:
                stored = item.data(Qt.UserRole)
                names.append(catalog_display_name(stored or item.text()))
        return names

    def _select_all_initial_models(self):
        for i in range(self.model_multi_list.count()):
            self.model_multi_list.item(i).setCheckState(Qt.Checked)

    def _clear_all_initial_models(self):
        for i in range(self.model_multi_list.count()):
            self.model_multi_list.item(i).setCheckState(Qt.Unchecked)

    def _sync_primary_model_combo_with_selection(self):
        """Keep primary model combo aligned with selected models."""
        selected = self._selected_model_names()
        current = self.model_combo.currentText()

        self.model_combo.blockSignals(True)
        self.model_combo.clear()
        if selected:
            self.model_combo.addItems(selected)
            if current in selected:
                self.model_combo.setCurrentText(current)
            else:
                self.model_combo.setCurrentIndex(0)
        else:
            self.model_combo.addItems(get_supported_model_names())
            if current:
                idx = self.model_combo.findText(current)
                if idx >= 0:
                    self.model_combo.setCurrentIndex(idx)
        self.model_combo.blockSignals(False)

    def _on_model_selection_changed(self, _item):
        self._sync_primary_model_combo_with_selection()
        self.update_model_parameters()

    def update_model_parameters(self):
        """Update model parameter inputs based on selected model"""
        while self.params_layout.rowCount() > 0:
            self.params_layout.removeRow(0)
        self.params_widgets.clear()

        model_type = self.model_combo.currentText()

        existing_params = {}
        if self.existing_config:
            existing_params = self.existing_config.get('model_parameters', {})

        if model_type in ["Isolation Forest", "Enhanced Isolation Forest"]:
            n_estimators = QSpinBox()
            n_estimators.setRange(10, 1000)
            n_estimators.setValue(existing_params.get('n_estimators', 100))
            self.params_layout.addRow("Number of Estimators:", n_estimators)
            self.params_widgets['n_estimators'] = n_estimators

            contamination = QDoubleSpinBox()
            contamination.setRange(0.01, 0.5)
            contamination.setSingleStep(0.01)
            contamination.setValue(existing_params.get('contamination', 0.1))
            contamination.setDecimals(2)
            self.params_layout.addRow("Contamination:", contamination)
            self.params_widgets['contamination'] = contamination

        elif model_type in ["LSTM", "GRU", "Autoencoder"]:
            epochs = QSpinBox()
            epochs.setRange(1, 500)
            epochs.setValue(existing_params.get('epochs', 50))
            self.params_layout.addRow("Epochs:", epochs)
            self.params_widgets['epochs'] = epochs

            batch_size = QSpinBox()
            batch_size.setRange(8, 256)
            batch_size.setValue(existing_params.get('batch_size', 32))
            self.params_layout.addRow("Batch Size:", batch_size)
            self.params_widgets['batch_size'] = batch_size

            if model_type in ["LSTM", "GRU"]:
                lstm_units = QSpinBox()
                lstm_units.setRange(16, 256)
                lstm_units.setValue(existing_params.get('lstm_units', 64))
                self.params_layout.addRow("LSTM/GRU Units:", lstm_units)
                self.params_widgets['lstm_units'] = lstm_units

                seq_length = QSpinBox()
                seq_length.setRange(5, 100)
                seq_length.setValue(existing_params.get('sequence_length', 10))
                self.params_layout.addRow("Sequence Length:", seq_length)
                self.params_widgets['sequence_length'] = seq_length

        elif model_type in ["XGBoost", "XGBoost RUL"]:
            n_estimators = QSpinBox()
            n_estimators.setRange(10, 1000)
            n_estimators.setValue(existing_params.get('n_estimators', 100))
            self.params_layout.addRow("Number of Estimators:", n_estimators)
            self.params_widgets['n_estimators'] = n_estimators

            max_depth = QSpinBox()
            max_depth.setRange(1, 20)
            max_depth.setValue(existing_params.get('max_depth', 6))
            self.params_layout.addRow("Max Depth:", max_depth)
            self.params_widgets['max_depth'] = max_depth

            learning_rate = QDoubleSpinBox()
            learning_rate.setRange(0.01, 1.0)
            learning_rate.setSingleStep(0.01)
            learning_rate.setValue(existing_params.get('learning_rate', 0.1))
            learning_rate.setDecimals(2)
            self.params_layout.addRow("Learning Rate:", learning_rate)
            self.params_widgets['learning_rate'] = learning_rate

        elif model_type in ["Random Forest", "Random Forest RUL"]:
            n_estimators = QSpinBox()
            n_estimators.setRange(10, 1000)
            n_estimators.setValue(existing_params.get('n_estimators', 200))
            self.params_layout.addRow("Number of Trees:", n_estimators)
            self.params_widgets['n_estimators'] = n_estimators

            contamination = QDoubleSpinBox()
            contamination.setRange(0.01, 0.5)
            contamination.setSingleStep(0.01)
            contamination.setValue(existing_params.get('contamination', 0.1))
            contamination.setDecimals(2)
            self.params_layout.addRow("Contamination:", contamination)
            self.params_widgets['contamination'] = contamination

        elif model_type == "One-Class SVM":
            nu = QDoubleSpinBox()
            nu.setRange(0.001, 0.5)
            nu.setSingleStep(0.01)
            nu.setValue(existing_params.get('nu', 0.05))
            nu.setDecimals(3)
            self.params_layout.addRow("Nu:", nu)
            self.params_widgets['nu'] = nu

        elif model_type == "IQR (Interquartile Range)":
            iqr_factor = QDoubleSpinBox()
            iqr_factor.setRange(0.5, 5.0)
            iqr_factor.setSingleStep(0.1)
            iqr_factor.setValue(existing_params.get('iqr_factor', 1.5))
            iqr_factor.setDecimals(1)
            self.params_layout.addRow("IQR Factor:", iqr_factor)
            self.params_widgets['iqr_factor'] = iqr_factor

        elif model_type == "Z-Score":
            z_threshold = QDoubleSpinBox()
            z_threshold.setRange(1.0, 5.0)
            z_threshold.setSingleStep(0.1)
            z_threshold.setValue(existing_params.get('z_threshold', 3.0))
            z_threshold.setDecimals(1)
            self.params_layout.addRow("Z-Score Threshold:", z_threshold)
            self.params_widgets['z_threshold'] = z_threshold

        elif model_type == "Local Outlier Factor":
            n_neighbors = QSpinBox()
            n_neighbors.setRange(5, 100)
            n_neighbors.setValue(existing_params.get('n_neighbors', 20))
            self.params_layout.addRow("N Neighbors:", n_neighbors)
            self.params_widgets['n_neighbors'] = n_neighbors

            contamination = QDoubleSpinBox()
            contamination.setRange(0.01, 0.5)
            contamination.setSingleStep(0.01)
            contamination.setValue(existing_params.get('contamination', 0.1))
            contamination.setDecimals(2)
            self.params_layout.addRow("Contamination:", contamination)
            self.params_widgets['contamination'] = contamination

    def accept_config(self):
        """Accept and save configuration"""
        title = self.title_input.text().strip()
        if not title:
            QMessageBox.warning(self, "Validation Error", "Please enter a tab title.")
            return
        
        data_folder = self.data_folder_input.text().strip()
        input_mode = "CSV Polling"
        active_device_monitoring_enabled = self.active_device_monitoring_checkbox.isChecked()
        if not active_device_monitoring_enabled and input_mode == "CSV Polling":
            if not data_folder:
                QMessageBox.warning(self, "Validation Error", "Please select a data folder.")
                return
            if not os.path.exists(data_folder):
                QMessageBox.warning(self, "Validation Error", "Selected data folder does not exist.")
                return
        elif not active_device_monitoring_enabled:
            # Keep a stable fallback path for stream tabs.
            if not data_folder:
                data_folder = self.existing_config.get("data_folder", "") if self.existing_config else ""
        else:
            if not self.serial_port_input.text().strip():
                QMessageBox.warning(self, "Validation Error", "Please set Serial Port for active device monitoring.")
                return
        
        selected_models = self._selected_model_names()
        if not selected_models:
            QMessageBox.warning(self, "Validation Error", "Please select at least one model.")
            return

        primary_model = self.model_combo.currentText() if self.model_combo.currentText() else selected_models[0]
        if primary_model not in selected_models:
            primary_model = selected_models[0]

        model_params = {}
        for param_name, widget in self.params_widgets.items():
            if isinstance(widget, QSpinBox):
                model_params[param_name] = widget.value()
            elif isinstance(widget, QDoubleSpinBox):
                model_params[param_name] = widget.value()
        
        schedule_type = self.schedule_type_combo.currentText()

        # Calculate interval in milliseconds (used only for continuous mode)
        interval_ms = (self.interval_hours.value() * 3600000 +
                       self.interval_minutes.value() * 60000 +
                       self.interval_seconds.value() * 1000)

        if schedule_type == "Continuous" and interval_ms == 0:
            QMessageBox.warning(
                self,
                "Validation Error",
                "Please set a valid interval for Continuous monitoring (greater than 0)."
            )
            return

        # On-Demand and Scheduled modes do not use interval execution.
        if schedule_type in ("On-Demand", "Scheduled"):
            interval_ms = 0
        
        # Validate email alert settings if enabled
        email_alerts_enabled = self.email_alert_checkbox.isChecked()
        alert_recipients = [e.strip() for e in self.selected_alert_emails if str(e).strip()]
        
        if email_alerts_enabled and not alert_recipients:
            QMessageBox.warning(self, "Validation Error", 
                              "Please select at least one alert recipient when email alerts are enabled.")
            return
        
        # Build models list (support multiple initial models)
        subsystem_name = self.subsystem_name_input.text().strip()

        existing_by_type = {}
        if self.existing_config and 'models' in self.existing_config:
            for existing_model in self.existing_config.get('models', []):
                m_type = existing_model.get('model_type')
                if m_type:
                    existing_by_type[m_type] = existing_model

        models_list = []
        for model_name in selected_models:
            existing_model = existing_by_type.get(model_name, {})
            model_entry = {
                'model_type': model_name,
                'model_parameters': model_params.copy() if model_name == primary_model else existing_model.get('model_parameters', {}),
                'model_id': existing_model.get('model_id', str(uuid.uuid4()))
            }
            models_list.append(model_entry)

        from app.models.feature_policy import filter_ml_feature_names

        selected_features = []
        for i in range(self.features_list.count()):
            item = self.features_list.item(i)
            if item.checkState() == Qt.Checked:
                selected_features.append(item.text())
        selected_features = filter_ml_feature_names(selected_features)
        
        self.config = {
            'title': title,
            'data_folder': data_folder,
            'data_file_type': self.file_type_combo.currentText(),
            'dataset_mode': self.dataset_mode_combo.currentText(),
            'selected_features': selected_features,
            'input_mode': input_mode,
            'active_device_monitoring_enabled': active_device_monitoring_enabled,
            'serial_port': self.serial_port_input.text().strip(),
            'serial_baudrate': int(self.serial_baud_spin.value()),
            'serial_delimiter': (self.serial_delimiter_input.text() or ",")[:1],
            'serial_fields': [f.strip() for f in self.serial_fields_input.text().split(",") if f.strip()],
            'mqtt_broker': self.mqtt_broker_input.text().strip(),
            'mqtt_port': int(self.mqtt_port_input.value()),
            'mqtt_topic': self.mqtt_topic_input.text().strip(),
            'opcua_endpoint': self.opcua_endpoint_input.text().strip(),
            'opcua_nodes': self.opcua_nodes_input.text().strip(),
            'subsystem_name': subsystem_name if subsystem_name else None,
            'model_type': primary_model,  # Keep for backward compatibility
            'model_parameters': model_params,  # Keep for backward compatibility
            'models': models_list,  # New: list of multiple models
            'schedule_type': schedule_type,
            'interval_ms': interval_ms,
            'schedule_utc_hour': int(self.utc_hour_spin.value()),
            'schedule_utc_minute': int(self.utc_minute_spin.value()),
            'max_training_rows': int(self.max_training_rows_spin.value()),
            'monitoring_window_rows': int(self.monitoring_window_spin.value()),
            'email_alerts_enabled': email_alerts_enabled,
            'alert_recipient_email': ", ".join(alert_recipients) if email_alerts_enabled else '',
            'alert_recipient_emails': alert_recipients if email_alerts_enabled else [],
            'created_at': datetime.datetime.now().isoformat() if not self.existing_config else self.existing_config.get('created_at'),
            'updated_at': datetime.datetime.now().isoformat()
        }

        from app.models.fsm import DEFAULT_MISSION_MODES, ensure_fsm_fields

        mission_modes = []
        for default_mode in DEFAULT_MISSION_MODES:
            name = default_mode["name"]
            spin = self.mission_mode_scale_spins.get(name)
            scale = float(spin.value()) if spin is not None else float(default_mode["threshold_scale"])
            mission_modes.append(
                {
                    "name": name,
                    "threshold_scale": scale,
                    "expected_deviation_multiplier": scale,
                    "description": default_mode.get("description", ""),
                    "expected_patterns": {},
                }
            )
        self.config["mission_modes"] = mission_modes
        self.config["current_mission_mode"] = self.current_mission_mode_combo.currentText()
        ensure_fsm_fields(self.config)

        self.accept()
