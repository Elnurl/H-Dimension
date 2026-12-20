"""Desktop email send / admin settings mix-in."""

from __future__ import annotations

import datetime
import logging
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from app.alerts.email_policy import is_deliverable_alert_email as _is_deliverable_alert_email
from app.monitoring.observability import OBSERVABILITY
from app.security.smtp_secrets import resolve_email_config, save_email_config

logger = logging.getLogger("SecureAnomalyDetection")


class EmailMixin:
    def send_multi_channel_email_alert(self, channel_results, total_anomalies):
        """Send email alert for multi-channel anomaly detection results"""
        alert_span = OBSERVABILITY.start_span(
            "alerts.send_multi_channel_email",
            {"channels": len(channel_results), "total_anomalies": int(total_anomalies)}
        ) if OBSERVABILITY else None
        
        try:
            email_config = self._resolve_email_config()
            config_error = self._get_email_config_error(email_config)
            if config_error:
                logger.warning(f"Multi-channel email alert skipped: {config_error}")
                if OBSERVABILITY:
                    OBSERVABILITY.inc_counter("alerts_sent_total", labels={"channel": "email", "status": "skipped"})
                    OBSERVABILITY.end_span(alert_span, status="error", attributes={"reason": "config_missing"})
                return
            
            sent_count = 0
            for username, user_data in self.user_manager.users.items():
                to_email = str(user_data.get("email", "")).strip()
                if not _is_deliverable_alert_email(to_email):
                    continue

                timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                    
                # Create detailed report
                body = f"""
Multi-Channel Anomaly Detection Report


Detection Time: {timestamp}
Total Anomalies: {total_anomalies}
Channels Monitored: {len(channel_results)}

Channel Details:
"""
                    
                for channel_name, results in channel_results.items():
                    body += f"""
- {channel_name}:
  * Anomalies: {results['anomalies']}
  * Total Records: {results['total_records']}
  * Anomaly Rate: {results['anomaly_rate']:.2f}%
"""
                    
                body += f"""
This is an automated alert from the Multi-Channel Telemetry Monitoring Tool.
Alert sent to user: {username} ({user_data["role"]})
"""
                self._send_email_via_config(
                    to_email,
                    "Multi-Channel Anomaly Detection Report",
                    body,
                    email_config
                )
                sent_count += 1
                    
                logger.info(f"Multi-channel detection report email sent to {to_email}")
            
            if OBSERVABILITY:
                OBSERVABILITY.inc_counter("alerts_sent_total", sent_count, labels={"channel": "email", "status": "success"})
                OBSERVABILITY.end_span(alert_span, status="ok", attributes={"emails_sent": sent_count})
            
        except Exception as e:
            logger.error(f"Error sending multi-channel email alert: {str(e)}")
            if OBSERVABILITY:
                OBSERVABILITY.inc_counter("alerts_sent_total", labels={"channel": "email", "status": "error"})
                OBSERVABILITY.end_span(alert_span, status="error", error=e)

    def _send_email_alert(self, result):
        """Send email alert for health monitoring (placeholder)"""
        # This would integrate with the existing email system
        # For now, just log that an email would be sent
        logger.info(f"Email alert would be sent for model {result['model_name']} with status {result['status']}")

    def load_email_config(self):
        """Load email configuration (password from env / keyring / legacy file)."""
        from app.security.smtp_secrets import resolve_email_config

        return resolve_email_config(getattr(self, "email_config_file", None))
    
    def _resolve_email_config(self):
        """Resolve email config: env > OS keyring > local file."""
        from app.security.smtp_secrets import resolve_email_config

        extra = self.email_config if isinstance(getattr(self, "email_config", None), dict) else None
        return resolve_email_config(getattr(self, "email_config_file", None), extra=extra)
    
    def _get_email_config_error(self, config):
        """Return missing-field message or None."""
        required = ['smtp_server', 'smtp_username', 'smtp_password', 'from_email']
        missing = [field for field in required if not config.get(field)]
        if missing:
            return (
                "Missing email settings: "
                + ", ".join(missing)
                + ". Configure Administration > Email or set MONITOR_SMTP_* environment variables."
            )
        return None
    
    def _send_email_via_config(self, to_email, subject, body, config):
        """Send a plaintext email using the provided SMTP config."""
        msg = MIMEMultipart()
        msg['From'] = config['from_email']
        msg['To'] = to_email
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'plain'))
        
        server = smtplib.SMTP(config['smtp_server'], config.get('smtp_port', 587))
        server.starttls()
        server.login(config['smtp_username'], config['smtp_password'])
        server.send_message(msg)
        server.quit()
    
    def save_email_configuration(self):
        """Save email configuration to file"""
        try:
            config = {
                'smtp_server': self.smtp_server_input.text().strip(),
                'smtp_port': self.smtp_port_input.value(),
                'smtp_username': self.smtp_username_input.text().strip(),
                'smtp_password': self.smtp_password_input.text().strip(),
                'from_email': self.from_email_input.text().strip()
            }
            
            # Validate
            if not all([config['smtp_server'], config['smtp_username'], config['from_email']]):
                self.email_status_label.setText("Error: SMTP Server, Username, and From Email are required")
                self.email_status_label.setStyleSheet("color: red;")
                return
            
            from app.security.smtp_secrets import save_email_config

            self.email_config = save_email_config(self.email_config_file, config)
            backend = self.email_config.get("password_backend") or "missing"
            if backend == "env_required":
                self.email_status_label.setText(
                    "Saved without password on disk. Set MONITOR_SMTP_PASSWORD or OS keyring "
                    "(SMTP can send data off this PC when alerts are enabled)."
                )
                self.email_status_label.setStyleSheet("color: #ed6c02;")
            else:
                self.email_status_label.setText(
                    f"Email configuration saved ({backend}). Password is not stored in the JSON file. "
                    "SMTP egress only when alerts are enabled."
                )
                self.email_status_label.setStyleSheet("color: green;")
            logger.info("Email configuration saved (password_backend=%s)", backend)
            
        except Exception as e:
            logger.error(f"Error saving email config: {str(e)}")
            self.email_status_label.setText(f"Error saving configuration: {str(e)}")
            self.email_status_label.setStyleSheet("color: red;")
    
    def test_email_configuration(self):
        """Test email configuration by sending a test email"""
        try:
            config = self._resolve_email_config()
            config.update({
                'smtp_server': self.smtp_server_input.text().strip() or config.get('smtp_server'),
                'smtp_port': self.smtp_port_input.value() or config.get('smtp_port', 587),
                'smtp_username': self.smtp_username_input.text().strip() or config.get('smtp_username'),
                'smtp_password': self.smtp_password_input.text().strip() or config.get('smtp_password'),
                'from_email': self.from_email_input.text().strip() or config.get('from_email')
            })
            
            config_error = self._get_email_config_error(config)
            if config_error:
                self.email_status_label.setText(f"Error: {config_error}")
                self.email_status_label.setStyleSheet("color: red;")
                return
            
            test_recipient = config['smtp_username']  # Send to self
            subject = "Test Email from Monitoring System"
            body = "This is a test email from dimension.\n\nIf you received this, your email configuration is working correctly."
            self._send_email_via_config(test_recipient, subject, body, config)
            
            self.email_status_label.setText(f"Test email sent successfully to {test_recipient}!")
            self.email_status_label.setStyleSheet("color: green;")
            
        except Exception as e:
            logger.error(f"Error testing email: {str(e)}")
            self.email_status_label.setText(f"Error sending test email: {str(e)}")
            self.email_status_label.setStyleSheet("color: red;")

    def send_email_alert(self, num_anomalies, anomaly_data):
        """Send email alert to all users with detection report"""
        alert_span = OBSERVABILITY.start_span(
            "alerts.send_detection_email",
            {"num_anomalies": int(num_anomalies)}
        ) if OBSERVABILITY else None
        
        try:
            email_config = self._resolve_email_config()
            config_error = self._get_email_config_error(email_config)
            if config_error:
                logger.warning(f"Detection report email skipped: {config_error}")
                self.analysis_status_label.setText(f"Warning: {config_error}")
                if OBSERVABILITY:
                    OBSERVABILITY.inc_counter("alerts_sent_total", labels={"channel": "email", "status": "skipped"})
                    OBSERVABILITY.end_span(alert_span, status="error", attributes={"reason": "config_missing"})
                return
            
            sent_count = 0
            for username, user_data in self.user_manager.users.items():
                to_email = str(user_data.get("email", "")).strip()
                if not _is_deliverable_alert_email(to_email):
                    continue

                # Calculate anomaly rate
                total_records = len(self.data_processor.data)
                anomaly_rate = (num_anomalies / total_records) * 100 if total_records > 0 else 0
                    
                timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                body = (
                    "Telemetry Monitoring Alert\n"
                        
                    f"Detection Time : {timestamp}\n"
                    f"Total Records  : {total_records}\n"
                    f"Anomalies Found: {num_anomalies}\n"
                    f"Anomaly Rate   : {anomaly_rate:.2f}%\n\n"
                    "Summary:\n"
                    "- The anomaly detection pipeline identified deviations that exceed the configured thresholds.\n"
                    "- Please review the latest telemetry batch and investigate the affected subsystems.\n"
                    "- Recommended next step: validate the data source, confirm sensor health, and cross-check with system logs.\n\n"
                    "This notification was generated automatically by the Telemetry Monitoring Tool.\n"
                    f"Recipient: {username} ({user_data['role']})\n"
                    "For additional details, consult the System Health tab or the attached reports.\n"
                )
                self._send_email_via_config(
                    to_email,
                    "Anomaly Detection Report",
                    body,
                    email_config
                )
                sent_count += 1
                    
                logger.info(f"Detection report email sent to {to_email}")
            
            if OBSERVABILITY:
                OBSERVABILITY.inc_counter("alerts_sent_total", sent_count, labels={"channel": "email", "status": "success"})
                OBSERVABILITY.end_span(alert_span, status="ok", attributes={"emails_sent": sent_count})
            
        except Exception as e:
            error_msg = f"Error sending detection report email: {str(e)}"
            logger.error(error_msg)
            self.analysis_status_label.setText(f"Warning: Failed to send email alert: {str(e)}")
            if OBSERVABILITY:
                OBSERVABILITY.inc_counter("alerts_sent_total", labels={"channel": "email", "status": "error"})
                OBSERVABILITY.end_span(alert_span, status="error", error=e)

