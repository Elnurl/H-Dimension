"""Alert channel dispatch mix-in for SecureAnomalyDetectionTool."""

from __future__ import annotations

import datetime
import json
import logging
from urllib import error as urllib_error
from urllib import request as urllib_request

from app.alerts.email_policy import is_deliverable_alert_email as _is_deliverable_alert_email
from app.storage.jsonutil import to_json_compatible

logger = logging.getLogger("SecureAnomalyDetection")


class AlertDispatchMixin:
    def _build_alert_notification_message(self, severity, message, payload=None, incident_id=None, escalated=False):
        """Create a normalized alert message for all channels."""
        payload = payload or {}
        model_name = payload.get("model_name", "Unknown")
        reconstruction_error = payload.get("reconstruction_error")
        threshold = payload.get("threshold")
        health_score = payload.get("health_score")
        timestamp = datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")
        
        lines = [
            f"Incident ID: {incident_id}" if incident_id is not None else "Incident ID: N/A",
            f"Severity: {str(severity).upper()}",
            f"Status: {'ESCALATED' if escalated else 'TRIGGERED'}",
            f"Time: {timestamp}",
            f"Model: {model_name}",
            f"Message: {message}"
        ]
        if reconstruction_error is not None:
            lines.append(f"Reconstruction Error: {float(reconstruction_error):.6f}")
        if threshold is not None:
            lines.append(f"Threshold: {float(threshold):.6f}")
        if health_score is not None:
            lines.append(f"Health Score: {float(health_score):.4f}")
        
        if payload.get("failure_prediction"):
            pred = payload["failure_prediction"]
            lines.append(
                "Failure Prediction: "
                f"{pred.get('status')} | TTF={pred.get('time_to_failure')} | Confidence={pred.get('confidence')}"
            )
        
        return "\n".join(lines)
    
    def _dispatch_email_route(self, incident_id, severity, message, payload, channel_config, escalated=False):
        """Route alert via configured email channel."""
        payload = (payload or {}).copy()
        email_config = self._resolve_email_config()
        config_error = self._get_email_config_error(email_config)
        if config_error:
            raise RuntimeError(config_error)
        
        subject_prefix = "[ESCALATED]" if escalated else "[ALERT]"
        subject = f"{subject_prefix} {str(severity).upper()} incident #{incident_id}"
        body = self._build_alert_notification_message(
            severity=severity,
            message=message,
            payload=payload,
            incident_id=incident_id,
            escalated=escalated
        )
        
        sent = 0
        for username, user_data in self.user_manager.users.items():
            to_email = str(user_data.get("email", "")).strip()
            if not _is_deliverable_alert_email(to_email):
                if to_email:
                    logger.info(f"Skipping placeholder alert email for user '{username}': {to_email}")
                continue
            self._send_email_via_config(to_email, subject, body, email_config)
            sent += 1
        
        if sent == 0:
            raise RuntimeError("No user emails configured for alert email route.")
    
    def _http_post_json(self, url, payload, headers=None, timeout=10):
        safe_payload = to_json_compatible(payload)
        data = json.dumps(safe_payload, ensure_ascii=False).encode("utf-8")
        req_headers = {"Content-Type": "application/json"}
        if headers:
            req_headers.update(headers)
        req = urllib_request.Request(url=url, data=data, headers=req_headers, method="POST")
        try:
            with urllib_request.urlopen(req, timeout=timeout) as resp:
                status_code = int(getattr(resp, "status", 200))
        except urllib_error.HTTPError as e:
            raise RuntimeError(f"HTTPError {e.code} for {url}") from e
        except urllib_error.URLError as e:
            raise RuntimeError(f"URLError for {url}: {e.reason}") from e
        if status_code >= 400:
            raise RuntimeError(f"HTTP {status_code} from {url}")
    
    def _dispatch_slack_route(self, incident_id, severity, message, payload, channel_config, escalated=False):
        webhook_url = str(channel_config.get("webhook_url", "")).strip()
        if not webhook_url:
            raise RuntimeError("Slack webhook_url is not configured.")
        text = self._build_alert_notification_message(
            severity=severity,
            message=message,
            payload=payload,
            incident_id=incident_id,
            escalated=escalated
        )
        self._http_post_json(webhook_url, {"text": text})
    
    def _dispatch_webhook_route(self, incident_id, severity, message, payload, channel_config, escalated=False):
        url = str(channel_config.get("url", "")).strip()
        if not url:
            raise RuntimeError("Webhook url is not configured.")
        envelope = {
            "incident_id": int(incident_id),
            "severity": str(severity).lower(),
            "message": message,
            "escalated": bool(escalated),
            "payload": payload or {},
            "timestamp_utc": datetime.datetime.utcnow().isoformat() + "Z"
        }
        self._http_post_json(url, envelope)
    
    def _dispatch_pagerduty_route(self, incident_id, severity, message, payload, channel_config, escalated=False):
        events_url = str(channel_config.get("events_api_url", "https://events.pagerduty.com/v2/enqueue")).strip()
        routing_key = str(channel_config.get("routing_key", "")).strip()
        if not routing_key:
            raise RuntimeError("PagerDuty routing_key is not configured.")
        
        payload_text = self._build_alert_notification_message(
            severity=severity,
            message=message,
            payload=payload,
            incident_id=incident_id,
            escalated=escalated
        )
        pd_event = {
            "routing_key": routing_key,
            "event_action": "trigger",
            "dedup_key": f"telemetry-incident-{incident_id}",
            "payload": {
                "summary": f"{'[ESCALATED] ' if escalated else ''}{str(severity).upper()} incident #{incident_id}: {message}",
                "severity": "critical" if str(severity).lower() == "critical" else "warning",
                "source": "satellite-telemetry-monitor",
                "custom_details": {
                    "incident_id": incident_id,
                    "details": payload_text
                }
            }
        }
        self._http_post_json(events_url, pd_event)
