"""Fleet dashboard, retrain signals, and agent-draft execution mix-in."""

from __future__ import annotations

import datetime
import logging
import uuid
from pathlib import Path

from PyQt5.QtCore import QTimer
from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import (
    QHBoxLayout,
    QInputDialog,
    QMessageBox,
    QPushButton,
    QTableWidgetItem,
    QWidget,
)

from app.models.registry import format_registry_error
from app.storage.desktop_audit import write_audit_event
from app.tabs.custom_tab.widget import CustomMonitoringTab

logger = logging.getLogger("SecureAnomalyDetection")


class OpsDraftsMixin:
    def refresh_fleet_dashboard(self):
        """Refresh fleet overview table on Dashboard."""
        if not hasattr(self, "fleet_tabs_table"):
            return
        self.fleet_tabs_table.setRowCount(len(self.custom_tabs))
        for row, (tab_id, widget) in enumerate(self.custom_tabs.items()):
            snap = widget.get_snapshot() if hasattr(widget, "get_snapshot") else {}
            cells = [
                snap.get("title", tab_id[:8]),
                "Active" if snap.get("monitoring_active") else "Inactive",
                snap.get("health_state", "Idle"),
                snap.get("watch_status", "—"),
                snap.get("last_file", "—"),
                str(snap.get("trained_models", 0)),
                "OK" if snap.get("obs_ok", True) else f"{snap.get('obs_violations', 0)} viol.",
                snap.get("updated_at", "—"),
            ]
            for col, text in enumerate(cells):
                self.fleet_tabs_table.setItem(row, col, QTableWidgetItem(str(text)[:120]))
        self.refresh_retrain_signals_panel()

    def _resolve_tab_display_name(self, tab_id):
        if not tab_id:
            return "—"
        widget = self.custom_tabs.get(tab_id)
        if widget is not None and hasattr(widget, "config"):
            return str(widget.config.get("title", tab_id))
        return str(tab_id)

    def refresh_retrain_signals_panel(self):
        """Show unacknowledged drift retrain signals on the Dashboard."""
        if not hasattr(self, "retrain_signals_table"):
            return

        registry = getattr(self, "model_registry", None)
        if registry is None or not hasattr(registry, "get_pending_retrain_signals"):
            if hasattr(self, "retrain_signals_summary_label"):
                self.retrain_signals_summary_label.setText("Model registry unavailable.")
            return

        try:
            signals = registry.get_pending_retrain_signals()
        except Exception as exc:
            logger.error("Failed to load pending retrain signals: %s", exc)
            if hasattr(self, "retrain_signals_summary_label"):
                err_text = format_registry_error(exc) if format_registry_error else str(exc)
                self.retrain_signals_summary_label.setText(f"Could not load retrain signals: {err_text}")
            return

        count = len(signals)
        if hasattr(self, "retrain_signals_summary_label"):
            if count == 0:
                self.retrain_signals_summary_label.setText("No pending retrain signals.")
            elif count == 1:
                self.retrain_signals_summary_label.setText("1 model pending retrain (concept drift detected).")
            else:
                self.retrain_signals_summary_label.setText(
                    f"{count} models pending retrain (concept drift detected)."
                )

        self.retrain_signals_table.setRowCount(count)
        for row, signal in enumerate(signals):
            tab_label = self._resolve_tab_display_name(signal.get("tab_id"))
            features = signal.get("drifted_features") or []
            features_text = ", ".join(str(f) for f in features) if features else "—"
            created_at = str(signal.get("created_at") or "—")
            if len(created_at) > 19:
                created_at = created_at[:19]

            values = [
                str(signal.get("id", "—")),
                tab_label,
                str(signal.get("model_name") or "—"),
                f"{float(signal.get('drift_score') or 0.0):.3f}",
                features_text[:80],
                str(signal.get("reason") or "—"),
                created_at,
            ]
            for col, text in enumerate(values):
                self.retrain_signals_table.setItem(row, col, QTableWidgetItem(text))

            acknowledge_btn = QPushButton("Acknowledge")
            signal_id = int(signal["id"])
            acknowledge_btn.clicked.connect(
                lambda _checked=False, sid=signal_id: self._acknowledge_retrain_signal(sid)
            )
            self.retrain_signals_table.setCellWidget(row, 7, acknowledge_btn)

    def _acknowledge_retrain_signal(self, signal_id):
        registry = getattr(self, "model_registry", None)
        if registry is None or not hasattr(registry, "acknowledge_retrain_signal"):
            QMessageBox.warning(self, "Retrain Signals", "Model registry is not available.")
            return

        actor = self.current_username or "operator"
        try:
            updated = registry.acknowledge_retrain_signal(signal_id, acknowledged_by=actor)
        except Exception as exc:
            logger.error("Failed to acknowledge retrain signal %s: %s", signal_id, exc)
            err_text = format_registry_error(exc) if format_registry_error else str(exc)
            QMessageBox.warning(
                self,
                "Retrain Signals",
                f"Could not acknowledge signal #{signal_id}.\n{err_text}",
            )
            return

        if not updated:
            QMessageBox.information(
                self,
                "Retrain Signals",
                f"Signal #{signal_id} was not found or is already acknowledged.",
            )
            return

        self.refresh_retrain_signals_panel()
        self.statusBar().showMessage(
            f"Retrain signal #{signal_id} acknowledged by {actor}.", 5000
        )

    def refresh_draft_alerts_panel(self):
        """Show pending agent propose_* drafts (alert/config) for approval."""
        if not hasattr(self, "draft_alerts_table"):
            return
        registry = getattr(self, "model_registry", None)
        if registry is None or not hasattr(registry, "get_pending_draft_alerts"):
            if hasattr(self, "draft_alerts_summary_label"):
                self.draft_alerts_summary_label.setText("Model registry unavailable.")
            return
        try:
            drafts = registry.get_pending_draft_alerts()
        except Exception as exc:
            logger.error("Failed to load pending draft alerts: %s", exc)
            if hasattr(self, "draft_alerts_summary_label"):
                err_text = format_registry_error(exc) if format_registry_error else str(exc)
                self.draft_alerts_summary_label.setText(f"Could not load drafts: {err_text}")
            return

        count = len(drafts)
        critical_n = sum(
            1
            for d in drafts
            if str(d.get("severity") or "").upper() in ("CRITICAL", "ALERT")
        )
        warning_n = sum(
            1 for d in drafts if str(d.get("severity") or "").upper() in ("WARNING",)
        )
        if hasattr(self, "draft_alerts_summary_label"):
            if count == 0:
                self.draft_alerts_summary_label.setText("No pending agent drafts.")
                self.draft_alerts_summary_label.setStyleSheet("")
            else:
                parts = [f"{count} pending agent draft(s)"]
                if critical_n:
                    parts.append(f"{critical_n} CRITICAL")
                if warning_n:
                    parts.append(f"{warning_n} WARNING")
                self.draft_alerts_summary_label.setText(" · ".join(parts) + " awaiting approval.")
                if critical_n:
                    self.draft_alerts_summary_label.setStyleSheet(
                        "color:#c0392b;font-weight:bold;padding:4px;"
                        "background-color:#fdecea;border:1px solid #e74c3c;border-radius:4px;"
                    )
                elif warning_n:
                    self.draft_alerts_summary_label.setStyleSheet(
                        "color:#b7791f;font-weight:bold;padding:4px;"
                        "background-color:#fff8e6;border:1px solid #f0c36d;border-radius:4px;"
                    )
                else:
                    self.draft_alerts_summary_label.setStyleSheet("")
        for btn_name in ("draft_approve_all_btn", "draft_reject_all_btn"):
            btn = getattr(self, btn_name, None)
            if btn is not None:
                btn.setEnabled(count > 0)
        if hasattr(self, "_refresh_agent_metric_cards"):
            self._refresh_agent_metric_cards()

        # Prioritize CRITICAL → WARNING → INFO, then newest id
        _sev_rank = {"CRITICAL": 0, "WARNING": 1, "ALERT": 1, "INFO": 2}
        drafts = sorted(
            drafts,
            key=lambda d: (
                _sev_rank.get(str(d.get("severity") or "").upper(), 9),
                -(int(d.get("id") or 0)),
            ),
        )

        # Short pending-actions line (watchlist + counts)
        if hasattr(self, "pending_actions_summary_label"):
            try:
                from app.agent.watchlist import load_watchlist

                wl = load_watchlist()
                wl_n = len(wl.get("tabs") or [])
                crit = sum(
                    1
                    for d in drafts
                    if str(d.get("severity") or "").upper() == "CRITICAL"
                )
                parts = [f"Pending actions: {count} draft(s)"]
                if crit:
                    parts.append(f"{crit} CRITICAL")
                parts.append(f"watchlist={wl_n}")
                self.pending_actions_summary_label.setText(" · ".join(parts))
            except Exception:
                self.pending_actions_summary_label.setText(
                    f"Pending actions: {count} draft(s)"
                )

        self.draft_alerts_table.setRowCount(count)
        for row, draft in enumerate(drafts):
            tab_label = self._resolve_tab_display_name(draft.get("tab_id"))
            created_at = str(draft.get("created_at") or "—")
            if len(created_at) > 19:
                created_at = created_at[:19]
            values = [
                str(draft.get("id", "—")),
                str(draft.get("kind") or "alert"),
                tab_label,
                str(draft.get("severity") or "—"),
                str(draft.get("proposed_message") or "—")[:100],
                str(draft.get("agent_reasoning") or "—")[:80],
                created_at,
            ]
            for col, text in enumerate(values):
                item = QTableWidgetItem(text)
                if col == 3 and str(draft.get("severity") or "").upper() == "CRITICAL":
                    item.setForeground(QColor("#b00020"))
                self.draft_alerts_table.setItem(row, col, item)

            draft_id = int(draft["id"])
            actions = QWidget()
            actions_layout = QHBoxLayout(actions)
            actions_layout.setContentsMargins(2, 2, 2, 2)
            approve_btn = QPushButton("Approve")
            reject_btn = QPushButton("Reject")
            approve_btn.clicked.connect(
                lambda _c=False, did=draft_id: self._resolve_draft_alert(did, "approved")
            )
            reject_btn.clicked.connect(
                lambda _c=False, did=draft_id: self._reject_draft_with_reason(did)
            )
            actions_layout.addWidget(approve_btn)
            actions_layout.addWidget(reject_btn)
            self.draft_alerts_table.setCellWidget(row, 7, actions)

    def _prompt_reject_reason(self, *, draft_id: int, bulk: bool = False) -> str | None:
        """Return reject reason text, empty string if skipped, or None if user cancelled."""
        title = "Reject reason"
        if bulk:
            prompt = (
                "Why are you rejecting these drafts? "
                "The agent uses Reject reason to avoid similar proposals (optional)."
            )
        else:
            prompt = (
                f"Reject reason for draft #{draft_id}:\n"
                "The agent learns from this for future proposals (optional)."
            )
        text, ok = QInputDialog.getMultiLineText(self, title, prompt, "")
        if not ok:
            return None
        return (text or "").strip()

    def _reject_draft_with_reason(self, draft_id: int) -> None:
        reason = self._prompt_reject_reason(draft_id=int(draft_id), bulk=False)
        if reason is None:
            return
        self._resolve_draft_alert(draft_id, "rejected", reject_reason=reason)

    def _resolve_draft_alert(self, draft_id, status, *, reject_reason: str | None = None):
        registry = getattr(self, "model_registry", None)
        if registry is None or not hasattr(registry, "resolve_draft_alert"):
            QMessageBox.warning(self, "Agent Drafts", "Model registry is not available.")
            return
        actor = self.current_username or "operator"
        draft = None
        if hasattr(registry, "get_draft_alert"):
            try:
                draft = registry.get_draft_alert(int(draft_id))
            except Exception as exc:
                logger.warning("Could not load draft %s before resolve: %s", draft_id, exc)
        try:
            updated = registry.resolve_draft_alert(
                draft_id,
                status,
                actioned_by=actor,
                reject_reason=reject_reason if str(status).strip().lower() == "rejected" else None,
            )
        except Exception as exc:
            logger.error("Failed to resolve draft %s: %s", draft_id, exc)
            err_text = format_registry_error(exc) if format_registry_error else str(exc)
            QMessageBox.warning(
                self,
                "Agent Drafts",
                f"Could not {status} draft #{draft_id}.\n{err_text}",
            )
            return
        if not updated:
            QMessageBox.information(
                self,
                "Agent Drafts",
                f"Draft #{draft_id} was not found or is already resolved.",
            )
            return
        self.refresh_draft_alerts_panel()
        status_l = str(status).strip().lower()
        if status_l == "rejected":
            try:
                write_audit_event(
                    actor=actor,
                    action="agent_draft_rejected",
                    resource=f"draft:{draft_id}",
                    outcome="success",
                    details={
                        "reject_reason": reject_reason or "",
                        "kind": (draft or {}).get("kind"),
                        "tab_id": (draft or {}).get("tab_id"),
                        "proposed_message": ((draft or {}).get("proposed_message") or "")[:300],
                    },
                )
            except Exception as exc:
                logger.warning("Audit log for reject failed: %s", exc)
        msg = f"Draft #{draft_id} {status} by {actor}."
        if status_l == "rejected" and reject_reason:
            msg += f" Reject reason saved."
        self.statusBar().showMessage(msg, 7000)
        if status_l == "approved" and draft:
            QTimer.singleShot(
                0, lambda d=draft: self._execute_approved_agent_draft(d)
            )

    def _approve_all_draft_alerts(self):
        self._bulk_resolve_draft_alerts("approved")

    def _reject_all_draft_alerts(self):
        reason = self._prompt_reject_reason(draft_id=0, bulk=True)
        if reason is None:
            return
        self._bulk_resolve_draft_alerts("rejected", reject_reason=reason)

    def _bulk_resolve_draft_alerts(self, status: str, *, reject_reason: str | None = None):
        """Approve or reject every pending draft (with confirmation)."""
        registry = getattr(self, "model_registry", None)
        if registry is None or not hasattr(registry, "get_pending_draft_alerts"):
            QMessageBox.warning(self, "Agent Drafts", "Model registry is not available.")
            return
        try:
            drafts = list(registry.get_pending_draft_alerts() or [])
        except Exception as exc:
            err_text = format_registry_error(exc) if format_registry_error else str(exc)
            QMessageBox.warning(self, "Agent Drafts", f"Could not load drafts.\n{err_text}")
            return
        if not drafts:
            QMessageBox.information(self, "Agent Drafts", "No pending drafts to process.")
            return

        status_l = str(status).strip().lower()
        action_word = "Approve" if status_l == "approved" else "Reject"
        n = len(drafts)
        kinds = {}
        for d in drafts:
            k = str(d.get("kind") or "alert")
            kinds[k] = kinds.get(k, 0) + 1
        kind_summary = ", ".join(f"{c}× {k}" for k, c in sorted(kinds.items()))
        reply = QMessageBox.question(
            self,
            f"{action_word} All Drafts",
            f"{action_word} all {n} pending draft(s)?\n\n{kind_summary}\n\n"
            + (
                "Approved drafts will run their actions (create tab / train / start / stop / …)."
                if status_l == "approved"
                else "Rejected drafts are dismissed and will not run."
            ),
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return

        actor = self.current_username or "operator"
        ok_n = 0
        fail_n = 0
        approved_to_run = []
        # Process oldest first so create_tab → train chains stay sensible
        ordered = sorted(drafts, key=lambda d: int(d.get("id") or 0))
        for draft in ordered:
            draft_id = draft.get("id")
            if draft_id is None:
                fail_n += 1
                continue
            # Reload full draft before resolve (payload needed for execute)
            full = draft
            if hasattr(registry, "get_draft_alert"):
                try:
                    loaded = registry.get_draft_alert(int(draft_id))
                    if loaded:
                        full = loaded
                except Exception:
                    pass
            try:
                updated = registry.resolve_draft_alert(
                    int(draft_id),
                    status_l,
                    actioned_by=actor,
                    reject_reason=reject_reason if status_l == "rejected" else None,
                )
            except Exception as exc:
                logger.error("Bulk %s failed for draft %s: %s", status_l, draft_id, exc)
                fail_n += 1
                continue
            if not updated:
                fail_n += 1
                continue
            ok_n += 1
            if status_l == "approved" and full:
                approved_to_run.append(full)

        self.refresh_draft_alerts_panel()
        self.statusBar().showMessage(
            f"{action_word} All: {ok_n} ok, {fail_n} failed (by {actor}).", 8000
        )

        # Run approved actions sequentially on the GUI thread
        if approved_to_run:
            def _run_next(queue, idx=0):
                if idx >= len(queue):
                    self.refresh_draft_alerts_panel()
                    return
                try:
                    self._execute_approved_agent_draft(queue[idx])
                except Exception as exc:
                    logger.error("Bulk execute draft failed: %s", exc)
                QTimer.singleShot(50, lambda: _run_next(queue, idx + 1))

            QTimer.singleShot(0, lambda: _run_next(list(approved_to_run), 0))

    def _execute_approved_agent_draft(self, draft):
        """Run train / create_tab / start|stop monitoring after human Approve (GUI thread)."""
        if not isinstance(draft, dict):
            return
        kind = str(draft.get("kind") or "").strip().lower()
        try:
            if kind == "train":
                self._execute_approved_train(draft)
            elif kind == "create_tab":
                self._execute_approved_create_tab(draft)
            elif kind == "start_monitoring":
                self._execute_approved_start_monitoring(draft)
            elif kind == "stop_monitoring":
                self._execute_approved_stop_monitoring(draft)
            elif kind == "remove_model":
                self._execute_approved_remove_model(draft)
            elif kind in ("write_document", "update_document"):
                self._execute_approved_document(draft)
            elif kind in ("write_sop", "update_sop"):
                self._execute_approved_sop(draft)
        except Exception as exc:
            logger.error("Approved draft execute failed (%s): %s", kind, exc)
            QMessageBox.warning(
                self,
                "Agent Drafts",
                f"Draft was approved but the action failed.\n{exc}",
            )

    def _execute_approved_train(self, draft):
        tab_id = draft.get("tab_id")
        payload = draft.get("proposed_payload") or {}
        if not isinstance(payload, dict):
            payload = {}
        model_id = payload.get("model_id") or None
        widget = (getattr(self, "custom_tabs", None) or {}).get(tab_id)
        if widget is None or not hasattr(widget, "train_model"):
            QMessageBox.warning(
                self,
                "Agent Drafts",
                f"Cannot train: tab '{tab_id}' is not open.",
            )
            return
        title = (getattr(widget, "config", None) or {}).get("title") or tab_id

        # Enqueue start_monitoring only after train actually finishes (not when worker starts)
        def _on_train_success():
            try:
                trained = 0
                if hasattr(widget, "_count_trained_models"):
                    trained = int(widget._count_trained_models() or 0)
                if trained < 1:
                    return
                did = self._enqueue_start_monitoring_draft(tab_id, title=str(title))
                if did and hasattr(self, "refresh_draft_alerts_panel"):
                    self.refresh_draft_alerts_panel()
                if did:
                    msg = (
                        f"Train completed for '{title}'. "
                        f"Pending start_monitoring draft #{did} — Approve to go online."
                    )
                    self.statusBar().showMessage(msg, 10000)
                    if hasattr(self, "_append_agent_chat"):
                        try:
                            self._append_agent_chat("System", msg)
                        except Exception:
                            pass
            except Exception as exc:
                logger.warning("post-train start draft failed: %s", exc)

        try:
            widget._agent_post_train_hook = _on_train_success
        except Exception:
            pass

        ok = widget.train_model(model_id=model_id, silent=False)
        if ok is False:
            try:
                widget._agent_post_train_hook = None
            except Exception:
                pass
            self.statusBar().showMessage(
                f"Approved train for '{title}' did not start (see messages).", 8000
            )
        else:
            self.statusBar().showMessage(
                f"Training started for '{title}' (approved draft).", 8000
            )

    def _resolve_draft_tab_widget(self, draft):
        tab_id = draft.get("tab_id")
        payload = draft.get("proposed_payload") or {}
        if not isinstance(payload, dict):
            payload = {}
        tabs = getattr(self, "custom_tabs", None) or {}
        widget = tabs.get(tab_id) if tab_id else None
        if widget is None:
            want = str(payload.get("title") or "").strip().lower()
            if want:
                for tid, w in tabs.items():
                    title = str((getattr(w, "config", None) or {}).get("title") or "").strip().lower()
                    if title == want or want in title:
                        return tid, w
        return tab_id, widget

    def _execute_approved_start_monitoring(self, draft):
        tab_id, widget = self._resolve_draft_tab_widget(draft)
        if widget is None or not hasattr(widget, "start_monitoring"):
            QMessageBox.warning(
                self,
                "Agent Drafts",
                f"Cannot start monitoring: tab '{tab_id}' is not open.",
            )
            return
        if getattr(widget, "monitoring_active", False):
            title = (getattr(widget, "config", None) or {}).get("title") or tab_id
            self.statusBar().showMessage(
                f"Tab '{title}' is already monitoring.", 6000
            )
            return
        widget.start_monitoring()
        title = (getattr(widget, "config", None) or {}).get("title") or tab_id
        if hasattr(self, "refresh_fleet_dashboard"):
            self.refresh_fleet_dashboard()
        self.statusBar().showMessage(
            f"Monitoring started for '{title}' (approved draft).", 8000
        )

    def _execute_approved_stop_monitoring(self, draft):
        tab_id, widget = self._resolve_draft_tab_widget(draft)
        if widget is None or not hasattr(widget, "stop_monitoring"):
            QMessageBox.warning(
                self,
                "Agent Drafts",
                f"Cannot stop monitoring: tab '{tab_id}' is not open.",
            )
            return
        widget.stop_monitoring()
        title = (getattr(widget, "config", None) or {}).get("title") or tab_id
        if hasattr(self, "refresh_fleet_dashboard"):
            self.refresh_fleet_dashboard()
        self.statusBar().showMessage(
            f"Monitoring stopped for '{title}' (approved draft).", 8000
        )

    def _execute_approved_remove_model(self, draft):
        tab_id, widget = self._resolve_draft_tab_widget(draft)
        payload = draft.get("proposed_payload") or {}
        if not isinstance(payload, dict):
            payload = {}
        model_id = str(payload.get("model_id") or "").strip()
        if widget is None or not hasattr(widget, "remove_model"):
            QMessageBox.warning(
                self,
                "Agent Drafts",
                f"Cannot remove model: tab '{tab_id}' is not open.",
            )
            return
        if not model_id:
            QMessageBox.warning(self, "Agent Drafts", "Draft is missing model_id.")
            return
        ok = widget.remove_model(model_id, silent=True)
        title = (getattr(widget, "config", None) or {}).get("title") or tab_id
        if ok is False:
            self.statusBar().showMessage(
                f"Model remove cancelled or failed on '{title}'.", 6000
            )
            return
        self.statusBar().showMessage(
            f"Removed model {model_id[:8]}… from '{title}' (approved draft).", 8000
        )

    def _execute_approved_document(self, draft):
        """Write/update a knowledge MD/TXT after Approve."""
        from app.agent.docs_io import write_knowledge_document

        payload = draft.get("proposed_payload") or {}
        if not isinstance(payload, dict):
            payload = {}
        filename = str(payload.get("filename") or "").strip()
        content = payload.get("content")
        kind = str(draft.get("kind") or "").strip().lower()
        mode = "update" if kind == "update_document" else "write"
        if not filename:
            QMessageBox.warning(self, "Agent Drafts", "Draft is missing filename.")
            return
        result = write_knowledge_document(filename, content if content is not None else "", mode=mode)
        if not result.get("ok"):
            QMessageBox.warning(
                self,
                "Agent Drafts",
                f"Document action failed: {result.get('error') or result.get('status')}",
            )
            return
        msg = (
            f"Knowledge doc '{result.get('filename')}' {result.get('status')}. "
            "Click Rebuild Knowledge to refresh the RAG index."
        )
        self.statusBar().showMessage(msg, 12000)
        if hasattr(self, "_append_agent_chat"):
            try:
                self._append_agent_chat("System", msg)
            except Exception:
                pass

    def _execute_approved_sop(self, draft):
        """Create/update SOP Word (.docx) from template after Approve."""
        from app.agent.docs_io import write_sop_document

        payload = draft.get("proposed_payload") or {}
        if not isinstance(payload, dict):
            payload = {}
        filename = str(payload.get("filename") or "").strip()
        fields = payload.get("sop_fields") if isinstance(payload.get("sop_fields"), dict) else {}
        kind = str(draft.get("kind") or "").strip().lower()
        mode = "update" if kind == "update_sop" else "write"
        result = write_sop_document(fields, filename=filename or None, mode=mode)
        if not result.get("ok"):
            QMessageBox.warning(
                self,
                "Agent Drafts",
                f"SOP Word action failed: {result.get('error') or result.get('status')}",
            )
            return
        msg = (
            f"SOP Word doc '{result.get('filename')}' {result.get('status')} "
            f"(template {result.get('template_id')}). "
            "Open it from data/knowledge. Rebuild Knowledge if needed."
        )
        self.statusBar().showMessage(msg, 14000)
        if hasattr(self, "_append_agent_chat"):
            try:
                self._append_agent_chat("System", msg)
            except Exception:
                pass

    def _execute_approved_create_tab(self, draft):
        # Same capability as + New Tab menu: admin (manage_users) or create_tab role.
        if hasattr(self, "service_layer") and hasattr(self, "current_username"):
            try:
                can_create = self.service_layer.authorize(
                    self.current_username, "create_tab", resource="*"
                ) or self.service_layer.authorize(
                    self.current_username, "manage_users", resource="admin/users"
                )
                if not can_create:
                    QMessageBox.warning(
                        self,
                        "Permission Denied",
                        "You do not have permission to create tabs.",
                    )
                    return
            except Exception as exc:
                logger.warning("create_tab authorize check failed: %s", exc)
        payload = draft.get("proposed_payload") or {}
        if not isinstance(payload, dict):
            payload = {}
        partial = payload.get("config") if isinstance(payload.get("config"), dict) else {}
        try:
            from app.monitoring.tab_config import default_tab_config
        except Exception:
            default_tab_config = None
        title = str(partial.get("title") or "Agent Tab").strip() or "Agent Tab"
        # Upgrade weak titles from source_file / data path
        try:
            from app.agent.smart_config import _ideal_title_from_hint, is_weak_title

            if is_weak_title(title):
                src = str(partial.get("source_file") or "")
                hint = Path(src).stem if src else Path(str(partial.get("data_folder") or "")).name
                title = _ideal_title_from_hint(hint, fallback="Health Monitoring")
        except Exception:
            pass
        if default_tab_config is not None:
            config = default_tab_config(title=title)
            config.update(partial)
            config["title"] = title
        else:
            config = dict(partial)
            config.setdefault("title", title)
        # Ensure each model entry has a model_id
        models = config.get("models")
        if isinstance(models, list):
            for m in models:
                if isinstance(m, dict) and not m.get("model_id"):
                    m["model_id"] = str(uuid.uuid4())
        config.setdefault("created_at", datetime.datetime.now().isoformat())
        config["updated_at"] = datetime.datetime.now().isoformat()
        # Reject create if data folder is missing (same guard as propose_create_tab)
        data_folder = str(config.get("data_folder") or "").strip()
        if data_folder and not Path(data_folder).is_dir():
            QMessageBox.warning(
                self,
                "Agent Drafts",
                f"Cannot create tab: Data folder does not exist:\n{data_folder}",
            )
            return
        tab_id = self._create_custom_tab_from_config(config)
        if tab_id:
            self._enqueue_post_create_train_drafts(tab_id, config)

    def _enqueue_post_create_train_drafts(self, tab_id, config):
        """After create_tab Approve, tell the operator the next two clicks. No new drafts."""
        from app.agent.smart_config import post_approve_tab_instruction

        title = (config or {}).get("title") or tab_id
        msg = post_approve_tab_instruction(str(title))
        self.statusBar().showMessage(msg, 12000)
        if hasattr(self, "_append_agent_chat"):
            try:
                self._append_agent_chat("System", msg)
            except Exception:
                pass

    def _enqueue_start_monitoring_draft(self, tab_id, title=""):
        registry = getattr(self, "model_registry", None)
        if registry is None or not hasattr(registry, "create_draft_alert"):
            return None
        # Dedupe pending start drafts for this tab
        try:
            pending = registry.get_pending_draft_alerts(tab_id=tab_id, kind="start_monitoring")
            if pending:
                return pending[0].get("id")
        except Exception:
            pass
        try:
            return registry.create_draft_alert(
                tab_id=tab_id,
                kind="start_monitoring",
                agent_reasoning="Auto-follow-up after train Approve: start monitoring when ready.",
                proposed_message=f"Start monitoring on '{title or tab_id}'",
                proposed_payload={"title": title or ""},
                severity="INFO",
            )
        except Exception as exc:
            logger.warning("Could not enqueue start_monitoring draft: %s", exc)
            return None

    def _create_custom_tab_from_config(self, config):
        """Persist and open a custom monitoring tab from a config dict."""
        if not isinstance(config, dict) or not config.get("title"):
            raise ValueError("Invalid tab config: title is required")
        tab_id = str(uuid.uuid4())
        self.tab_config_manager.add_config(tab_id, config)
        custom_tab = CustomMonitoringTab(tab_id, config, self)
        tab_index = self.tabs.addTab(custom_tab, config["title"])
        self.custom_tabs[tab_id] = custom_tab
        self.tabs.setCurrentIndex(tab_index)
        if hasattr(self, "refresh_fleet_dashboard"):
            self.refresh_fleet_dashboard()
        if hasattr(self, "_refresh_ops_nav"):
            self._refresh_ops_nav()
        logger.info(
            "Created custom monitoring tab from approved draft: %s (ID: %s)",
            config.get("title"),
            tab_id,
        )
        return tab_id
