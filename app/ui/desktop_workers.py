"""Desktop background worker and model dialogs."""

from __future__ import annotations

import logging
import os

from PyQt5.QtCore import QThread, QTimer, pyqtSignal
from PyQt5.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from app.models.detectors import PROPHET_AVAILABLE, TENSORFLOW_AVAILABLE, AnomalyDetectionModel
from app.models.model_types import get_supported_model_names, to_internal_model_type
from app.security.pickle_safe import safe_pickle_load

logger = logging.getLogger("STDMS.UI.Workers")

class Worker(QThread):
    finished = pyqtSignal(bool, str, object)
    progress = pyqtSignal(int)
    log_chunk = pyqtSignal(str)
    
    def __init__(self, task, *args, **kwargs):
        super().__init__()
        self.task = task
        self.args = args
        self.kwargs = kwargs
        self._console_bridge = None
        if task == "train_model":
            from app.ui.training_console import TrainingConsoleBridge

            self._console_bridge = TrainingConsoleBridge()
            self._console_bridge.chunk.connect(self.log_chunk)
        
    def run(self):
        try:
            if self.task == "train_model":
                model = self.args[0]
                data = self.args[1]
                from app.ui.training_console import capture_stdout

                if self._console_bridge is not None:
                    with capture_stdout(self._console_bridge):
                        result, message = model.train(data, **self.kwargs)
                else:
                    result, message = model.train(data, **self.kwargs)
                self.finished.emit(result, message, model)
                
            elif self.task == "predict":
                model = self.args[0]
                data = self.args[1]
                scores, anomalies = model.predict(data)
                self.finished.emit(True, "Prediction completed", (scores, anomalies))
                
            elif self.task == "preprocess":
                processor = self.args[0]
                result, message = processor.preprocess_data(**self.kwargs)
                self.finished.emit(result, message, processor.preprocessed_data)
                
            elif self.task == "advanced_preprocess":
                processor = self.args[0]
                result, message = processor.advanced_preprocess_data(**self.kwargs)
                self.finished.emit(result, message, processor.preprocessed_data)
                
            elif self.task == "save_model":
                model = self.args[0]
                filepath = self.args[1]
                metadata = self.kwargs.get("metadata", {})
                result, message = model.save(filepath)
                
                # Save metadata if successful
                if result and "model_manager" in self.kwargs:
                    model_manager = self.kwargs["model_manager"]
                    model_manager.save_model_metadata(
                        os.path.basename(filepath),
                        model.model_type,
                        metadata.get("parameters", {}),
                        metadata.get("metrics", {}),
                        filepath
                    )
                    
                self.finished.emit(result, message, filepath)
                
            elif self.task == "load_model":
                filepath = self.args[0]
                result, message, model = self._load_model_blocking(filepath)
                self.finished.emit(result, message, model)
                
        except Exception as e:
            logger.error(f"Error in worker thread: {str(e)}")
            self.finished.emit(False, f"Error in worker thread: {str(e)}", None)
    
    def _load_model_blocking(self, file_name):
        """Load model in worker thread without GUI updates"""
        try:
            if not os.path.exists(file_name):
                return False, f"Model file not found: {file_name}", None
            
            # Check file extension to determine loading method
            file_ext = os.path.splitext(file_name)[1].lower()
            
            # Initialize model load status
            load_success = False
            error_message = ""
            model = None
            
            # Try the best loading approach for the file type
            if file_ext == '.pkl':
                # Standard pickle format - our primary approach
                try:
                    model, message = AnomalyDetectionModel.load(file_name)
                    if model:
                        load_success = True
                    else:
                        error_message = message
                except Exception as e:
                    logger.error(f"Primary load method failed: {str(e)}")
                    error_message = f"Error loading model: {str(e)}"
                    
                    # Fallback: try alternative pickle loading
                    try:
                        raw_model = safe_pickle_load(file_name)
                            
                        # Check if it's a dict with our expected structure
                        if isinstance(raw_model, dict) and "model_type" in raw_model and "model" in raw_model:
                            model = AnomalyDetectionModel(raw_model["model_type"])
                            model.model = raw_model["model"]
                            model.scaler = raw_model.get("scaler", None)
                            model.feature_columns = raw_model.get("feature_columns", None)
                            
                            load_success = True
                            logger.info("Model loaded using fallback method")
                        elif hasattr(raw_model, "predict"):
                            # Direct model object (like scikit-learn model)
                            model = AnomalyDetectionModel("custom")
                            model.model = raw_model
                            
                            # Try to determine model type from its class
                            if "IsolationForest" in str(raw_model.__class__):
                                model.model_type = "isolation_forest"
                            elif "LocalOutlierFactor" in str(raw_model.__class__):
                                model.model_type = "lof"
                                
                            load_success = True
                    except Exception as fallback_error:
                        logger.error(f"Fallback loading also failed: {str(fallback_error)}")
                        
            elif file_ext == '.h5':
                # TensorFlow/Keras model format
                try:
                    # Check if TensorFlow is available
                    import_error = None
                    try:
                        import tensorflow as tf
                    except ImportError as e:
                        import_error = e
                    
                    if import_error:
                        error_message = "TensorFlow is required to load .h5 models but is not installed."
                        logger.error(error_message)
                    else:
                        # Try to load the model
                        try:
                            # Check if there's a companion .pkl file with metadata
                            meta_file = file_name.replace('.h5', '.pkl')
                            if os.path.exists(meta_file):
                                # Load metadata first
                                with open(meta_file, 'rb') as f:
                                    model_data = safe_pickle_load(file_name)
                                    
                                model = AnomalyDetectionModel(model_data.get("model_type", "deep_learning"))
                                model.scaler = model_data.get("scaler")
                                model.feature_columns = model_data.get("feature_columns")
                                model.reconstruction_error_threshold = model_data.get("reconstruction_error_threshold")
                                
                                # Then load the actual model
                                model.model = tf.keras.models.load_model(file_name)
                            else:
                                # No metadata, load just the model
                                keras_model = tf.keras.models.load_model(file_name)
                                
                                model = AnomalyDetectionModel("deep_learning")
                                model.model = keras_model
                                
                            load_success = True
                            logger.info(f"Deep learning model loaded from {file_name}")
                        except Exception as tf_error:
                            error_message = f"Error loading TensorFlow model: {str(tf_error)}"
                            logger.error(error_message)
                except Exception as e:
                    error_message = f"Error loading .h5 model: {str(e)}"
                    logger.error(error_message)
                    
            elif file_ext == '.joblib':
                # Try to load with joblib
                try:
                    import joblib
                    model_object = joblib.load(file_name)
                    
                    # Handle different types of saved joblib objects
                    if isinstance(model_object, dict) and "model_type" in model_object:
                        # Our custom format
                        model = AnomalyDetectionModel(model_object.get("model_type", "isolation_forest"))
                        model.model = model_object.get("model")
                        model.feature_columns = model_object.get("feature_columns")
                        model.scaler = model_object.get("scaler")
                        
                        load_success = True
                    elif hasattr(model_object, "predict") and hasattr(model_object, "fit"):
                        # Direct scikit-learn model object
                        model = AnomalyDetectionModel()
                        model.model = model_object
                        
                        load_success = True
                except ImportError:
                    error_message = "joblib is required to load .joblib files but is not installed."
                    logger.error(error_message)
                except Exception as e:
                    error_message = f"Error loading joblib model: {str(e)}"
                    logger.error(error_message)
            else:
                error_message = f"Unsupported file format: {file_ext}"
                logger.error(error_message)
            
            if load_success:
                return True, f"Model successfully loaded from {file_name}", model
            else:
                return False, error_message or f"Failed to load model from {file_name}", None
                
        except Exception as e:
            logger.error(f"Unexpected error loading model: {str(e)}")
            return False, f"Unexpected error loading model: {str(e)}", None




class ModelLoadingDialog(QDialog):
    """Progress dialog for model loading operations"""
    
    def __init__(self, filepath, parent=None):
        super().__init__(parent)
        self.filepath = filepath
        self.worker = None
        self.model = None
        self.success = False
        self.message = ""
        
        self.setWindowTitle("Loading Model")
        self.setModal(True)
        self.setFixedSize(400, 150)
        
        # Set up UI
        layout = QVBoxLayout()
        
        # Info label
        self.info_label = QLabel(f"Loading model from:\n{os.path.basename(filepath)}")
        self.info_label.setWordWrap(True)
        layout.addWidget(self.info_label)
        
        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 0)  # Indeterminate progress
        layout.addWidget(self.progress_bar)
        
        # Status label
        self.status_label = QLabel("Initializing...")
        layout.addWidget(self.status_label)
        
        # Cancel button
        self.cancel_button = QPushButton("Cancel")
        self.cancel_button.clicked.connect(self.cancel_loading)
        layout.addWidget(self.cancel_button)
        
        self.setLayout(layout)
        
        # Start loading immediately
        QTimer.singleShot(100, self.start_loading)
    
    def start_loading(self):
        """Start the model loading in a separate thread"""
        self.status_label.setText("Loading model...")
        
        # Create and start worker thread
        self.worker = Worker("load_model", self.filepath)
        self.worker.finished.connect(self.on_loading_finished)
        self.worker.start()
    
    def on_loading_finished(self, success, message, model):
        """Handle completion of model loading"""
        self.success = success
        self.message = message
        self.model = model
        
        if success:
            self.status_label.setText("Model loaded successfully!")
            self.progress_bar.setRange(0, 100)
            self.progress_bar.setValue(100)
            QTimer.singleShot(500, self.accept)  # Close after brief delay
        else:
            self.status_label.setText(f"Failed: {message}")
            self.progress_bar.setRange(0, 100)
            self.progress_bar.setValue(0)
            self.cancel_button.setText("Close")
    
    def cancel_loading(self):
        """Cancel the loading operation"""
        if self.worker and self.worker.isRunning():
            self.worker.terminate()
            self.worker.wait()
        self.reject()
    
    def closeEvent(self, event):
        """Handle dialog close event"""
        if self.worker and self.worker.isRunning():
            self.worker.terminate()
            self.worker.wait()
        super().closeEvent(event)

class ModelParameterDialog(QDialog):
    """Dialog window for configuring parameters for multiple models"""
    def __init__(self, selected_models, parent=None):
        super().__init__(parent)
        self.selected_models = selected_models
        self.model_param_widgets = {}
        
        self.setWindowTitle("Configure Model Parameters")
        self.setMinimumSize(700, 600)
        self.setModal(True)
        
        # Main layout
        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(10)
        main_layout.setContentsMargins(15, 15, 15, 15)
        
        # Title
        title_label = QLabel(f"Configure Parameters for {len(selected_models)} Selected Model(s)")
        title_label.setStyleSheet("font-size: 16px; font-weight: bold; padding: 10px;")
        main_layout.addWidget(title_label)
        
        # Info label
        if len(selected_models) > 0:
            info_label = QLabel(f"Selected: {', '.join(selected_models)}")
            info_label.setStyleSheet("color: #666; font-style: italic; padding: 5px;")
            info_label.setWordWrap(True)
            main_layout.addWidget(info_label)
        
        # Scrollable area for parameters
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        
        scroll_widget = QWidget()
        self.params_layout = QVBoxLayout(scroll_widget)
        self.params_layout.setSpacing(10)
        
        # Create parameter sections for each model
        for model_name in selected_models:
            self._create_model_section(model_name)
        
        self.params_layout.addStretch()
        scroll_area.setWidget(scroll_widget)
        main_layout.addWidget(scroll_area)
        
        # Button box
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        # Reset to defaults button
        reset_button = QPushButton("Reset to Defaults")
        reset_button.clicked.connect(self.reset_to_defaults)
        reset_button.setMinimumWidth(120)
        button_layout.addWidget(reset_button)
        
        # Cancel button
        cancel_button = QPushButton("Cancel")
        cancel_button.clicked.connect(self.reject)
        cancel_button.setMinimumWidth(100)
        button_layout.addWidget(cancel_button)
        
        # OK button
        ok_button = QPushButton("OK")
        ok_button.clicked.connect(self.accept)
        ok_button.setDefault(True)
        ok_button.setMinimumWidth(100)
        ok_button.setStyleSheet("""
            QPushButton {
                background-color: #0078d4;
                color: white;
                font-weight: bold;
                padding: 8px 16px;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #1084d8;
            }
        """)
        button_layout.addWidget(ok_button)
        
        main_layout.addLayout(button_layout)
    
    def _create_model_section(self, model_name):
        """Create parameter section for a model"""
        model_type = to_internal_model_type(model_name)
        
        # Create group box
        group_box = QGroupBox(f"{model_name}")
        group_box.setCheckable(True)
        group_box.setChecked(True)
        group_box.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                font-size: 14px;
                border: 2px solid #ccc;
                border-radius: 8px;
                margin-top: 12px;
                padding-top: 12px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 15px;
                padding: 0 8px;
            }
        """)
        
        form_layout = QFormLayout()
        form_layout.setSpacing(12)
        form_layout.setContentsMargins(15, 20, 15, 15)
        
        # Create parameters
        param_widgets = self._create_model_parameters(model_type, model_name)
        
        for label_text, widget in param_widgets:
            label = QLabel(label_text)
            label.setStyleSheet("font-weight: normal; color: #333;")
            form_layout.addRow(label, widget)
        
        group_box.setLayout(form_layout)
        self.params_layout.addWidget(group_box)
        
        # Store widgets
        self.model_param_widgets[model_name] = param_widgets
    
    def _create_model_parameters(self, model_type, model_name):
        """Create parameter widgets for a model type"""
        param_widgets = []
        
        # Check for dependencies
        if model_type in ["autoencoder", "lstm", "gru"] and not TENSORFLOW_AVAILABLE:
            warning_label = QLabel("⚠️ TensorFlow not installed")
            warning_label.setStyleSheet("color: #d32f2f; font-weight: bold;")
            install_label = QLabel("Install: pip install tensorflow")
            install_label.setStyleSheet("color: #1976d2; font-style: italic;")
            param_widgets.append(("Warning:", warning_label))
            param_widgets.append(("", install_label))
            return param_widgets
        
        if model_type == "prophet" and not PROPHET_AVAILABLE:
            warning_label = QLabel("⚠️ Prophet not installed")
            warning_label.setStyleSheet("color: #d32f2f; font-weight: bold;")
            param_widgets.append(("Warning:", warning_label))
            return param_widgets
        
        # Create parameters based on model type
        if model_type == "isolation_forest":
            n_estimators = QSpinBox()
            n_estimators.setRange(10, 1000)
            n_estimators.setValue(100)
            n_estimators.setMinimumWidth(100)
            param_widgets.append(("Estimators:", n_estimators))
            
            contamination = QDoubleSpinBox()
            contamination.setRange(0.01, 0.5)
            contamination.setValue(0.1)
            contamination.setSingleStep(0.01)
            contamination.setMinimumWidth(100)
            param_widgets.append(("Contamination:", contamination))
            
        elif model_type == "local_outlier_factor":
            n_neighbors = QSpinBox()
            n_neighbors.setRange(1, 100)
            n_neighbors.setValue(20)
            n_neighbors.setMinimumWidth(100)
            param_widgets.append(("Neighbors:", n_neighbors))
            
            contamination = QDoubleSpinBox()
            contamination.setRange(0.01, 0.5)
            contamination.setValue(0.1)
            contamination.setSingleStep(0.01)
            contamination.setMinimumWidth(100)
            param_widgets.append(("Contamination:", contamination))
            
        elif model_type in ["autoencoder", "lstm", "gru"]:
            epochs = QSpinBox()
            epochs.setRange(1, 1000)
            epochs.setValue(50)
            epochs.setMinimumWidth(100)
            param_widgets.append(("Epochs:", epochs))
            
            batch_size = QSpinBox()
            batch_size.setRange(1, 1024)
            batch_size.setValue(32)
            batch_size.setMinimumWidth(100)
            param_widgets.append(("Batch Size:", batch_size))
            
            validation_split = QDoubleSpinBox()
            validation_split.setRange(0.01, 0.99)
            validation_split.setValue(0.2)
            validation_split.setSingleStep(0.01)
            validation_split.setMinimumWidth(100)
            param_widgets.append(("Validation Split:", validation_split))
            
            patience = QSpinBox()
            patience.setRange(1, 100)
            patience.setValue(5)
            patience.setMinimumWidth(100)
            param_widgets.append(("Patience:", patience))
            
            learning_rate = QDoubleSpinBox()
            learning_rate.setRange(0.0001, 1.0)
            learning_rate.setValue(0.001)
            learning_rate.setSingleStep(0.0001)
            learning_rate.setDecimals(4)
            learning_rate.setMinimumWidth(100)
            param_widgets.append(("Learning Rate:", learning_rate))
            
            if model_type in ["lstm", "gru"]:
                sequence_length = QSpinBox()
                sequence_length.setRange(1, 100)
                sequence_length.setValue(10)
                sequence_length.setMinimumWidth(100)
                param_widgets.append(("Sequence Length:", sequence_length))
                
        elif model_type == "xgboost":
            n_estimators = QSpinBox()
            n_estimators.setRange(10, 1000)
            n_estimators.setValue(100)
            n_estimators.setMinimumWidth(100)
            param_widgets.append(("Estimators:", n_estimators))
            
            max_depth = QSpinBox()
            max_depth.setRange(1, 20)
            max_depth.setValue(6)
            max_depth.setMinimumWidth(100)
            param_widgets.append(("Max Depth:", max_depth))
            
            learning_rate = QDoubleSpinBox()
            learning_rate.setRange(0.01, 1.0)
            learning_rate.setValue(0.1)
            learning_rate.setSingleStep(0.01)
            learning_rate.setMinimumWidth(100)
            param_widgets.append(("Learning Rate:", learning_rate))
            
            contamination = QDoubleSpinBox()
            contamination.setRange(0.01, 0.5)
            contamination.setValue(0.1)
            contamination.setSingleStep(0.01)
            contamination.setMinimumWidth(100)
            param_widgets.append(("Contamination:", contamination))
            
        elif model_type == "iqr_(interquartile_range)":
            iqr_factor = QDoubleSpinBox()
            iqr_factor.setRange(0.5, 5.0)
            iqr_factor.setValue(1.5)
            iqr_factor.setSingleStep(0.1)
            iqr_factor.setMinimumWidth(100)
            param_widgets.append(("IQR Factor:", iqr_factor))
            
        elif model_type == "z-score":
            threshold = QDoubleSpinBox()
            threshold.setRange(1.0, 5.0)
            threshold.setValue(3.0)
            threshold.setSingleStep(0.1)
            threshold.setMinimumWidth(100)
            param_widgets.append(("Threshold:", threshold))
            
        elif model_type == "prophet":
            yearly = QCheckBox()
            yearly.setChecked(True)
            param_widgets.append(("Yearly Seasonality:", yearly))
            
            weekly = QCheckBox()
            weekly.setChecked(True)
            param_widgets.append(("Weekly Seasonality:", weekly))
            
            daily = QCheckBox()
            daily.setChecked(True)
            param_widgets.append(("Daily Seasonality:", daily))
            
            changepoint = QDoubleSpinBox()
            changepoint.setRange(0.001, 1.0)
            changepoint.setValue(0.05)
            changepoint.setSingleStep(0.001)
            changepoint.setDecimals(3)
            changepoint.setMinimumWidth(100)
            param_widgets.append(("Changepoint Scale:", changepoint))
        
        # Default message for models without specific parameters
        if not param_widgets:
            default_label = QLabel("✓ Using default parameters")
            default_label.setStyleSheet("color: #4caf50; font-style: italic;")
            param_widgets.append(("Configuration:", default_label))
        
        return param_widgets
    
    def reset_to_defaults(self):
        """Reset all parameters to default values"""
        # Recreate all sections
        for i in reversed(range(self.params_layout.count())):
            widget = self.params_layout.itemAt(i).widget()
            if widget:
                widget.deleteLater()
        
        self.model_param_widgets = {}
        
        for model_name in self.selected_models:
            self._create_model_section(model_name)
        
        self.params_layout.addStretch()
    
    def get_parameter_values(self):
        """Extract parameter values from widgets and return as dictionary"""
        param_values = {}
        
        for model_name, widgets in self.model_param_widgets.items():
            model_type = to_internal_model_type(model_name)
            model_params = {}
            
            # Extract values based on widget type
            for label_text, widget in widgets:
                if isinstance(widget, QSpinBox) or isinstance(widget, QDoubleSpinBox):
                    # Extract numeric values
                    if "Estimators" in label_text:
                        model_params['n_estimators'] = widget.value()
                    elif "Neighbors" in label_text:
                        model_params['n_neighbors'] = widget.value()
                    elif "Contamination" in label_text:
                        model_params['contamination'] = widget.value()
                    elif "Epochs" in label_text:
                        model_params['epochs'] = widget.value()
                    elif "Batch Size" in label_text:
                        model_params['batch_size'] = widget.value()
                    elif "Validation" in label_text:
                        model_params['validation_split'] = widget.value()
                    elif "Patience" in label_text:
                        model_params['patience'] = widget.value()
                    elif "Learning Rate" in label_text:
                        model_params['learning_rate'] = widget.value()
                    elif "Sequence" in label_text:
                        model_params['sequence_length'] = widget.value()
                    elif "Max Depth" in label_text:
                        model_params['max_depth'] = widget.value()
                    elif "IQR Factor" in label_text:
                        model_params['iqr_factor'] = widget.value()
                    elif "Threshold" in label_text:
                        model_params['threshold'] = widget.value()
                    elif "Changepoint" in label_text:
                        model_params['changepoint_prior_scale'] = widget.value()
                elif isinstance(widget, QCheckBox):
                    # Extract boolean values
                    if "Yearly" in label_text:
                        model_params['yearly_seasonality'] = widget.isChecked()
                    elif "Weekly" in label_text:
                        model_params['weekly_seasonality'] = widget.isChecked()
                    elif "Daily" in label_text:
                        model_params['daily_seasonality'] = widget.isChecked()
            
            param_values[model_name] = model_params
        
        return param_values
    
    def accept(self):
        """Override accept to extract values before dialog closes"""
        # Extract values before widgets are destroyed
        self.parameter_values = self.get_parameter_values()
        super().accept()

    @staticmethod
    def extract_parameters_from_widgets(model_name, widgets):
        """Extract parameter dict from a list of (label, widget) pairs."""
        helper = ModelParameterDialog([model_name])
        helper.model_param_widgets = {model_name: widgets}
        return helper.get_parameter_values().get(model_name, {})


class AddModelDialog(QDialog):
    """Add a model with live configuration for the selected model type."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Add New Model")
        self.setMinimumSize(540, 520)
        self.model_param_widgets = []
        self.selected_model_name = None
        self._param_builder = ModelParameterDialog([], self)

        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        layout.setContentsMargins(12, 12, 12, 12)

        type_row = QHBoxLayout()
        type_row.addWidget(QLabel("Model Type:"))
        self.model_combo = QComboBox()
        self.model_combo.addItems(get_supported_model_names())
        self.model_combo.currentTextChanged.connect(self._on_model_changed)
        type_row.addWidget(self.model_combo, 1)
        layout.addLayout(type_row)

        self.config_group = QGroupBox("Model Configuration")
        config_layout = QVBoxLayout(self.config_group)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        self.params_container = QWidget()
        self.params_form = QFormLayout(self.params_container)
        self.params_form.setSpacing(10)
        self.params_form.setContentsMargins(10, 10, 10, 10)
        scroll.setWidget(self.params_container)
        config_layout.addWidget(scroll)
        layout.addWidget(self.config_group, 1)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        ok_btn = QPushButton("Add Model")
        ok_btn.setDefault(True)
        ok_btn.clicked.connect(self.accept)
        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)
        btn_row.addWidget(ok_btn)
        btn_row.addWidget(cancel_btn)
        layout.addLayout(btn_row)

        self._on_model_changed(self.model_combo.currentText())

    def _clear_params_form(self):
        while self.params_form.rowCount() > 0:
            label_item, field_item = self.params_form.takeRow(0)
            for layout_item in (label_item, field_item):
                if layout_item is None:
                    continue
                widget = layout_item.widget()
                if widget is not None:
                    widget.deleteLater()

    def _on_model_changed(self, model_name):
        self.selected_model_name = model_name
        self._clear_params_form()
        model_type = to_internal_model_type(model_name)
        self.model_param_widgets = self._param_builder._create_model_parameters(model_type, model_name)
        for label_text, widget in self.model_param_widgets:
            label = QLabel(label_text) if label_text else None
            if label is not None:
                label.setStyleSheet("font-weight: normal; color: #333;")
                self.params_form.addRow(label, widget)
            else:
                self.params_form.addRow(widget)
        self.config_group.setTitle(f"Model Configuration — {model_name}")

    def get_model_parameters(self):
        if not self.selected_model_name:
            return {}
        return ModelParameterDialog.extract_parameters_from_widgets(
            self.selected_model_name, self.model_param_widgets
        )
