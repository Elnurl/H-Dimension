"""SatOps agent chat / session mix-in for SecureAnomalyDetectionTool."""

from __future__ import annotations

import datetime
import json
import logging
import os
import threading
import uuid

from PyQt5.QtCore import QTimer, Qt
from PyQt5.QtGui import QTextCursor
from PyQt5.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

logger = logging.getLogger("SecureAnomalyDetection")


class AgentChatMixin:
    def _data_dir(self):
        return getattr(self, "data_dir", "data")

    def _start_instrumentation_agent(self):
        """Expose tab snapshots to the local agent API and start Phase 1 monitor loop."""
        self.agent_bridge = None
        self.agent_loop = None
        try:
            from app.agent import AgentMonitorLoop, attach_agent_bridge

            self.agent_bridge = attach_agent_bridge(
                self, host="127.0.0.1", port=8765, enabled=True, allow_llm=True
            )
            if self.agent_bridge:
                self.agent_loop = AgentMonitorLoop(self.agent_bridge, parent=self)
                self.agent_loop.signals.refreshed.connect(self._on_agent_view_refreshed)
                self.agent_loop.signals.chat_reply.connect(self._on_agent_chat_reply)
                self.agent_loop.start(interval_seconds=60)
                self._refresh_agent_llm_status()
        except Exception as exc:
            logger.warning("Instrumentation agent not started: %s", exc)

    def _refresh_agent_llm_status(self):
        label = getattr(self, "agent_llm_status_label", None)
        loop = getattr(self, "agent_loop", None)
        if label is None:
            return
        if loop is None:
            self._set_agent_online_pill(False, model_name="")
            return
        try:
            st = loop.llm_status()
            model = str(st.get("model") or "").strip()
            if st.get("ollama_up"):
                self._set_agent_online_pill(True, model_name=model)
            else:
                self._set_agent_online_pill(False, model_name=model)
        except Exception:
            label.setText("status unknown")
            label.setStyleSheet("")

    def _agent_sessions_path(self):
        return os.path.join(self._data_dir(), "agent_chat_sessions.json")

    def _load_agent_sessions(self):
        path = self._agent_sessions_path()
        try:
            from app.agent.chat_render import migrate_transcript_to_messages

            if os.path.isfile(path):
                with open(path, "r", encoding="utf-8") as fh:
                    data = json.load(fh)
                if isinstance(data, list):
                    cleaned = []
                    for item in data:
                        if not isinstance(item, dict):
                            continue
                        sid = str(item.get("id") or "").strip()
                        if not sid:
                            continue
                        messages = item.get("messages")
                        if not isinstance(messages, list):
                            messages = migrate_transcript_to_messages(
                                str(item.get("transcript") or "")
                            )
                        cleaned.append(
                            {
                                "id": sid,
                                "title": str(item.get("title") or "New chat").strip() or "New chat",
                                "messages": messages,
                                "transcript": str(item.get("transcript") or ""),
                                "updated_at": str(item.get("updated_at") or ""),
                            }
                        )
                    return cleaned
        except Exception as exc:
            logger.warning("Could not load agent chat sessions: %s", exc)
        return []

    def _save_agent_sessions(self):
        path = self._agent_sessions_path()
        try:
            os.makedirs(self._data_dir(), exist_ok=True)
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(self._agent_sessions or [], fh, indent=2, ensure_ascii=False)
        except Exception as exc:
            logger.warning("Could not save agent chat sessions: %s", exc)

    def _get_agent_session(self, session_id):
        for s in self._agent_sessions or []:
            if s.get("id") == session_id:
                return s
        return None

    def _init_agent_chat_sessions(self):
        self._agent_sessions = self._load_agent_sessions()
        if not self._agent_sessions:
            self._agent_sessions = [
                {
                    "id": str(uuid.uuid4()),
                    "title": "New chat",
                    "messages": [],
                    "transcript": "",
                    "updated_at": datetime.datetime.now().isoformat(timespec="seconds"),
                }
            ]
            self._save_agent_sessions()
        self._refresh_agent_session_list()
        first_id = self._agent_sessions[0]["id"]
        self._select_agent_session(first_id, persist_current=False)

    def _refresh_agent_session_list(self, filter_text=None):
        if not hasattr(self, "agent_chat_session_list"):
            return
        if filter_text is None and hasattr(self, "agent_chat_search_input"):
            filter_text = self.agent_chat_search_input.text()
        needle = (filter_text or "").strip().lower()
        active = getattr(self, "_agent_active_session_id", None)
        self._agent_session_switching = True
        self.agent_chat_session_list.clear()
        select_row = -1
        for idx, session in enumerate(self._agent_sessions or []):
            title = str(session.get("title") or "New chat")
            if needle and needle not in title.lower():
                continue
            item = QListWidgetItem(title)
            item.setData(Qt.UserRole, session.get("id"))
            self.agent_chat_session_list.addItem(item)
            if session.get("id") == active:
                select_row = self.agent_chat_session_list.count() - 1
        if select_row >= 0:
            self.agent_chat_session_list.setCurrentRow(select_row)
        elif self.agent_chat_session_list.count() > 0 and active is None:
            self.agent_chat_session_list.setCurrentRow(0)
        self._agent_session_switching = False

    def _filter_agent_sessions(self, *_args):
        self._refresh_agent_session_list()

    def _sync_active_session_from_view(self, *, update_title_from_first_you=False):
        """Persist current chat messages into the active session."""
        from app.agent.chat_render import messages_to_plain_transcript

        session = self._get_agent_session(getattr(self, "_agent_active_session_id", None))
        if session is None:
            return
        messages = list(getattr(self, "_agent_chat_messages", None) or [])
        # Drop ephemeral thinking placeholder from persistence
        messages = [m for m in messages if not m.get("thinking")]
        session["messages"] = messages
        session["transcript"] = messages_to_plain_transcript(messages)
        session["updated_at"] = datetime.datetime.now().isoformat(timespec="seconds")
        if update_title_from_first_you or session.get("title") in ("", "New chat"):
            for msg in messages:
                if str(msg.get("role") or "").lower() not in ("you", "user", "operator"):
                    continue
                after = str(msg.get("text") or "").strip()
                if after:
                    session["title"] = after[:48] + ("…" if len(after) > 48 else "")
                    break
        self._save_agent_sessions()
        self._refresh_agent_session_list()

    def _render_agent_chat_view(self):
        """Rebuild QTextBrowser HTML from structured messages."""
        if not hasattr(self, "agent_view_text"):
            return
        from app.agent.chat_render import render_chat_document

        html_doc = render_chat_document(getattr(self, "_agent_chat_messages", None) or [])
        self.agent_view_text.setHtml(html_doc)
        self._scroll_agent_chat_to_end()

    def _select_agent_session(self, session_id, *, persist_current=True):
        from app.agent.chat_render import migrate_transcript_to_messages

        if persist_current and getattr(self, "_agent_active_session_id", None):
            self._sync_active_session_from_view()
        session = self._get_agent_session(session_id)
        if session is None:
            return
        self._agent_session_switching = True
        self._agent_active_session_id = session_id
        self._agent_thinking_line = None
        messages = session.get("messages")
        if not isinstance(messages, list):
            messages = migrate_transcript_to_messages(str(session.get("transcript") or ""))
            session["messages"] = messages
        self._agent_chat_messages = [dict(m) for m in messages]
        self._render_agent_chat_view()
        # Select matching list item
        if hasattr(self, "agent_chat_session_list"):
            for i in range(self.agent_chat_session_list.count()):
                item = self.agent_chat_session_list.item(i)
                if item and item.data(Qt.UserRole) == session_id:
                    self.agent_chat_session_list.setCurrentRow(i)
                    break
        self._agent_session_switching = False

    def _on_agent_session_item_changed(self, current, _previous):
        if getattr(self, "_agent_session_switching", False):
            return
        if current is None:
            return
        sid = current.data(Qt.UserRole)
        if not sid or sid == getattr(self, "_agent_active_session_id", None):
            return
        if getattr(self, "_agent_chat_busy", False):
            # Stay on active session while a reply is in flight
            self._agent_session_switching = True
            self._refresh_agent_session_list()
            self._agent_session_switching = False
            return
        self._select_agent_session(sid, persist_current=True)

    def _new_agent_session(self):
        if getattr(self, "_agent_chat_busy", False):
            return
        self._sync_active_session_from_view()
        session = {
            "id": str(uuid.uuid4()),
            "title": "New chat",
            "messages": [],
            "transcript": "",
            "updated_at": datetime.datetime.now().isoformat(timespec="seconds"),
        }
        self._agent_sessions.insert(0, session)
        self._save_agent_sessions()
        self._refresh_agent_session_list()
        self._select_agent_session(session["id"], persist_current=False)

    def _remove_agent_session(self):
        if getattr(self, "_agent_chat_busy", False):
            return
        item = None
        if hasattr(self, "agent_chat_session_list"):
            item = self.agent_chat_session_list.currentItem()
        sid = item.data(Qt.UserRole) if item else getattr(self, "_agent_active_session_id", None)
        if not sid:
            return
        self._agent_sessions = [s for s in (self._agent_sessions or []) if s.get("id") != sid]
        if not self._agent_sessions:
            self._agent_sessions = [
                {
                    "id": str(uuid.uuid4()),
                    "title": "New chat",
                    "transcript": "",
                    "updated_at": datetime.datetime.now().isoformat(timespec="seconds"),
                }
            ]
        self._save_agent_sessions()
        self._agent_active_session_id = None
        self._refresh_agent_session_list()
        self._select_agent_session(self._agent_sessions[0]["id"], persist_current=False)

    def _clear_all_agent_sessions(self):
        if getattr(self, "_agent_chat_busy", False):
            return
        reply = QMessageBox.question(
            self,
            "Clear All Chats",
            "Remove all saved agent conversations?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return
        self._agent_sessions = [
            {
                "id": str(uuid.uuid4()),
                "title": "New chat",
                "transcript": "",
                "updated_at": datetime.datetime.now().isoformat(timespec="seconds"),
            }
        ]
        self._save_agent_sessions()
        self._agent_active_session_id = None
        if hasattr(self, "agent_chat_search_input"):
            self.agent_chat_search_input.clear()
        self._refresh_agent_session_list()
        self._select_agent_session(self._agent_sessions[0]["id"], persist_current=False)

    def _scroll_agent_chat_to_end(self):
        if not hasattr(self, "agent_view_text"):
            return
        from PyQt5.QtGui import QTextCursor

        cursor = self.agent_view_text.textCursor()
        cursor.movePosition(QTextCursor.End)
        self.agent_view_text.setTextCursor(cursor)
        self.agent_view_text.ensureCursorVisible()
        bar = self.agent_view_text.verticalScrollBar()
        if bar is not None:
            bar.setValue(bar.maximum())

    def _append_agent_chat(self, role: str, text: str, *, mode=None, tools=None):
        """Append a structured chat turn and re-render HTML."""
        if not hasattr(self, "agent_view_text"):
            return
        if not hasattr(self, "_agent_chat_messages"):
            self._agent_chat_messages = []
        role_l = (role or "system").strip().lower()
        if role_l in ("you", "user", "operator"):
            role_norm = "you"
        elif role_l in ("agent", "assistant"):
            role_norm = "agent"
        else:
            role_norm = "system"
        stamp = datetime.datetime.now().strftime("%H:%M")
        msg = {
            "role": role_norm,
            "text": (text or "").strip(),
            "ts": stamp,
        }
        if mode:
            msg["mode"] = str(mode)
        if tools:
            msg["tools"] = list(tools)
        self._agent_chat_messages.append(msg)
        self._render_agent_chat_view()
        self._sync_active_session_from_view(update_title_from_first_you=(role_norm == "you"))

    def _show_agent_thinking(self):
        """Non-blocking placeholder until the real reply arrives."""
        if not hasattr(self, "_agent_chat_messages"):
            self._agent_chat_messages = []
        stamp = datetime.datetime.now().strftime("%H:%M")
        self._agent_chat_messages.append(
            {
                "role": "agent",
                "text": "",
                "ts": stamp,
                "thinking": True,
            }
        )
        self._agent_thinking_line = "thinking"
        self._render_agent_chat_view()

    def _replace_agent_thinking(self, mode: str, reply: str, *, tools=None):
        """Replace the thinking placeholder with the real agent answer."""
        if not hasattr(self, "_agent_chat_messages"):
            self._agent_chat_messages = []
        stamp = datetime.datetime.now().strftime("%H:%M")
        body = (reply or "").strip() or "(empty reply)"
        tool_list = list(tools or [])
        # Prefer structured tools; also accept leading [tools: …] in reply text
        replacement = {
            "role": "agent",
            "text": body,
            "ts": stamp,
            "mode": mode,
        }
        if tool_list:
            replacement["tools"] = tool_list
        replaced = False
        for i in range(len(self._agent_chat_messages) - 1, -1, -1):
            if self._agent_chat_messages[i].get("thinking"):
                self._agent_chat_messages[i] = replacement
                replaced = True
                break
        if not replaced:
            self._agent_chat_messages.append(replacement)
        self._agent_thinking_line = None
        self._render_agent_chat_view()
        self._sync_active_session_from_view()

    def _set_agent_chat_busy(self, busy: bool):
        self._agent_chat_busy = bool(busy)
        if hasattr(self, "agent_chat_send_btn"):
            self.agent_chat_send_btn.setEnabled(not busy)
        if hasattr(self, "agent_chat_input"):
            self.agent_chat_input.setEnabled(not busy)
        if hasattr(self, "agent_chat_attach_btn"):
            self.agent_chat_attach_btn.setEnabled(not busy)
        if hasattr(self, "agent_chat_attach_clear_btn"):
            self.agent_chat_attach_clear_btn.setEnabled(not busy)
        if hasattr(self, "agent_view_refresh_btn"):
            self.agent_view_refresh_btn.setEnabled(not busy)
        for name in (
            "agent_chat_new_btn",
            "agent_chat_remove_btn",
            "agent_chat_clear_btn",
            "agent_chat_session_list",
            "agent_rebuild_knowledge_btn",
            "agent_view_decisions_btn",
        ):
            w = getattr(self, name, None)
            if w is not None:
                w.setEnabled(not busy)

    def _refresh_agent_attach_label(self):
        paths = list(getattr(self, "_agent_chat_attachments", None) or [])
        label = getattr(self, "agent_chat_attach_label", None)
        clear_btn = getattr(self, "agent_chat_attach_clear_btn", None)
        if label is None:
            return
        if not paths:
            label.setText("")
            if clear_btn is not None:
                clear_btn.setVisible(False)
            return
        names = [os.path.basename(p) for p in paths]
        label.setText("Attached: " + ", ".join(names))
        if clear_btn is not None:
            clear_btn.setVisible(True)

    def _clear_agent_chat_attachments(self):
        self._agent_chat_attachments = []
        self._refresh_agent_attach_label()

    def _attach_agent_chat_files(self):
        """Open file picker and queue attachments for the next Ask."""
        if getattr(self, "_agent_chat_busy", False):
            return
        from app.agent.chat_attachments import FILE_DIALOG_FILTER, MAX_ATTACHMENTS

        existing = list(getattr(self, "_agent_chat_attachments", None) or [])
        remaining = max(0, MAX_ATTACHMENTS - len(existing))
        if remaining <= 0:
            QMessageBox.information(
                self,
                "Attachments",
                f"Maximum {MAX_ATTACHMENTS} files per message.",
            )
            return
        paths, _ = QFileDialog.getOpenFileNames(
            self,
            "Attach files for the agent",
            "",
            FILE_DIALOG_FILTER,
        )
        if not paths:
            return
        seen = set(os.path.realpath(p) for p in existing)
        added = 0
        for path in paths:
            if remaining <= 0:
                break
            real = os.path.realpath(path)
            if real in seen:
                continue
            if not os.path.isfile(real):
                continue
            existing.append(real)
            seen.add(real)
            added += 1
            remaining -= 1
        self._agent_chat_attachments = existing
        self._refresh_agent_attach_label()
        if added:
            self.statusBar().showMessage(
                f"Attached {added} file(s) — click Ask to send with your question.", 4000
            )

    def _on_agent_view_refreshed(self, payload: dict):
        """Update status from periodic monitor cycles (chat stays Ask-driven)."""
        if not hasattr(self, "agent_view_text"):
            return
        updated = payload.get("updated_at") or "—"
        self.agent_view_updated_label.setText(f"last update {updated}")
        if hasattr(self, "mllm_summary_label"):
            mllm = (payload.get("mllm_summary") or "").strip()
            if not mllm:
                lines = payload.get("mllm_lines") or []
                mllm = "\n".join(str(x) for x in lines if x)
            if hasattr(self, "_update_mllm_banner"):
                self._update_mllm_banner(mllm)
            else:
                self.mllm_summary_label.setText(mllm if mllm else "")
                self.mllm_summary_label.setVisible(bool(mllm))
        if hasattr(self, "refresh_draft_alerts_panel"):
            self.refresh_draft_alerts_panel()
        if hasattr(self, "refresh_retrain_signals_panel"):
            self.refresh_retrain_signals_panel()
        if hasattr(self, "_refresh_agent_metric_cards"):
            self._refresh_agent_metric_cards()
        if payload.get("llm_used"):
            self._set_agent_online_pill(True, detail="LLM")
        elif payload.get("ollama_up"):
            self._set_agent_online_pill(True)
        else:
            self._set_agent_online_pill(False)

    def _set_agent_online_pill(self, online: bool, detail: str = "", model_name: str = ""):
        """Update header status pill to match mockup (online · model)."""
        label = getattr(self, "agent_llm_status_label", None)
        if label is None:
            return
        model = (model_name or "").strip()
        if not model:
            try:
                from app.agent.ollama_client import resolve_chat_model

                model = resolve_chat_model() or "qwen3.5:9b"
            except Exception:
                model = "qwen3.5:9b"
        if online:
            label.setText(f"  online · {model}  ")
            label.setStyleSheet(
                "QLabel { background: #dcfce7; color: #166534; border-radius: 10px; "
                "padding: 3px 8px; font-size: 11px; font-weight: 600; }"
            )
        else:
            label.setText("  offline · local  ")
            label.setStyleSheet(
                "QLabel { background: #fee2e2; color: #991b1b; border-radius: 10px; "
                "padding: 3px 8px; font-size: 11px; font-weight: 600; }"
            )

    def _update_mllm_banner(self, text: str):
        label = getattr(self, "mllm_summary_label", None)
        if label is None:
            return
        raw = (text or "").strip()
        if raw.startswith("[M-LLM]"):
            raw = raw[7:].strip()
        if (not raw) or raw in ("Log analysis: —", "—"):
            label.clear()
            label.setVisible(False)
            return
        label.setText(raw)
        label.setVisible(True)

    def _on_agent_chat_reply(self, payload: dict):
        reply = payload.get("reply") or ""
        mode = str(payload.get("agent_mode") or payload.get("node") or "").strip()
        mode_l = mode.lower()
        if mode_l in ("ra-llm", "rallm", "tool"):
            mode_label = "RA-LLM"
        elif mode_l in ("chat", "chitchat", "greeting"):
            mode_label = "Chat"
        elif mode_l in ("c-llm", "cllm", "knowledge"):
            mode_label = "C-LLM"
        elif mode_l in ("llm",) or payload.get("llm_used"):
            mode_label = "RA-LLM" if (payload.get("route") or "tool") == "tool" else "C-LLM"
        elif mode_l == "tools":
            mode_label = "RA-LLM"
        elif mode_l == "offline":
            mode_label = "Offline"
        else:
            mode_label = mode or ("RA-LLM" if payload.get("llm_used") else "Offline")
        trace = payload.get("tool_trace") or []
        # If tools ran, never show Offline just because final narration failed
        if mode_label == "Offline" and any(t.get("ok") for t in (trace or [])):
            mode_label = "RA-LLM"
        tools = []
        if trace:
            for t in trace[:12]:
                tools.append(
                    {
                        "tool": t.get("tool") or "?",
                        "ok": bool(t.get("ok", True)),
                    }
                )
        # Refresh M-LLM strip when Ask carried a log summary
        if hasattr(self, "mllm_summary_label") and payload.get("log_summary"):
            self._update_mllm_banner(payload.get("log_summary"))
        self._replace_agent_thinking(mode_label, reply, tools=tools or None)
        self._set_agent_chat_busy(False)
        updated = datetime.datetime.now().strftime("%H:%M:%S")
        if hasattr(self, "agent_view_updated_label"):
            self.agent_view_updated_label.setText(f"last update {updated}")
        if payload.get("llm_used"):
            self._set_agent_online_pill(True, detail=mode_label)
        self._refresh_agent_llm_status()
        if hasattr(self, "_refresh_agent_metric_cards"):
            self._refresh_agent_metric_cards()
        if hasattr(self, "refresh_draft_alerts_panel"):
            self.refresh_draft_alerts_panel()

    def _ask_agent_async(self, msg: str, *, attachment_paths=None):
        """Append You turn + thinking..., then ask on a background thread."""
        loop = getattr(self, "agent_loop", None)
        if loop is None:
            QMessageBox.information(self, "Agent", "Agent loop is not running.")
            return
        if getattr(self, "_agent_chat_busy", False):
            return

        from app.agent.chat_attachments import build_message_with_attachments

        paths = list(attachment_paths or [])
        built = build_message_with_attachments(msg, paths)
        if not built.get("ok"):
            errs = built.get("errors") or []
            if errs:
                detail = "; ".join(
                    f"{e.get('filename')}: {e.get('error')}" for e in errs[:5]
                )
                QMessageBox.warning(
                    self,
                    "Attachments",
                    f"Could not read attached file(s):\n{detail}",
                )
            return

        ask_msg = built["message"]
        display = built.get("display") or (msg or "").strip() or ask_msg
        if built.get("errors"):
            failed = ", ".join(
                f"{e.get('filename')} ({e.get('error')})" for e in built["errors"][:4]
            )
            self.statusBar().showMessage(f"Some attachments skipped: {failed}", 6000)

        self._append_agent_chat("You", display)
        self._show_agent_thinking()
        self._set_agent_chat_busy(True)
        self._refresh_agent_llm_status()

        def _run():
            try:
                loop.ask(ask_msg)
            except Exception as exc:
                logger.warning("Agent chat failed: %s", exc)
                loop.signals.chat_reply.emit(
                    {
                        "ok": False,
                        "user_message": display,
                        "reply": f"Error: {exc}",
                        "llm_used": False,
                        "error": str(exc),
                    }
                )

        threading.Thread(target=_run, name="stdms-agent-chat", daemon=True).start()

    def send_agent_chat(self):
        """Send operator question (+ optional attached files) to the agent."""
        msg = ""
        if hasattr(self, "agent_chat_input"):
            msg = self.agent_chat_input.text().strip()
            self.agent_chat_input.clear()
        paths = list(getattr(self, "_agent_chat_attachments", None) or [])
        self._clear_agent_chat_attachments()
        if not msg and not paths:
            return
        self._ask_agent_async(msg, attachment_paths=paths)

    def _refresh_agent_metric_cards(self):
        """No-op: metric cards were removed from the chat panel."""
        return

    def _focus_pending_agent_drafts(self):
        """Open Home → AI Assistant and focus Pending Agent Drafts."""
        try:
            if hasattr(self, "tabs") and getattr(self, "dashboard_tab", None) is not None:
                idx = self.tabs.indexOf(self.dashboard_tab)
                if idx >= 0:
                    self.tabs.setCurrentIndex(idx)
            if hasattr(self, "home_subtabs"):
                # AI Assistant is sub-tab 1 (Fleet Overview is 0)
                self.home_subtabs.setCurrentIndex(1)
            if hasattr(self, "_sync_ops_nav_active"):
                self._sync_ops_nav_active()
        except Exception:
            pass
        if hasattr(self, "refresh_draft_alerts_panel"):
            self.refresh_draft_alerts_panel()
        table = getattr(self, "draft_alerts_table", None)
        if table is not None:
            table.setFocus()
            table.scrollToTop()
        self.statusBar().showMessage(
            "Pending Agent Drafts — review Approve / Reject on Home → AI Assistant.", 5000
        )

    def refresh_agent_view_now(self):
        """Analyze Fleet — deep health report for all tabs via Ask path."""
        self._ask_agent_async("Give me a full health report for all tabs")

    def rebuild_agent_knowledge_index(self):
        """Background dual ingest: knowledge/space + knowledge/ground (+ FSM export)."""
        if getattr(self, "_agent_knowledge_busy", False):
            return
        self._agent_knowledge_busy = True
        if hasattr(self, "agent_rebuild_knowledge_btn"):
            self.agent_rebuild_knowledge_btn.setEnabled(False)
        self.statusBar().showMessage("Rebuilding dual knowledge indexes (space/ground)…", 0)

        tabs_config = {}
        try:
            mgr = getattr(self, "tab_config_manager", None)
            if mgr is not None and getattr(mgr, "configs", None):
                tabs_config = dict(mgr.configs)
            elif getattr(self, "custom_tabs", None):
                for tid, widget in list(self.custom_tabs.items()):
                    cfg = getattr(widget, "config", None)
                    if isinstance(cfg, dict):
                        tabs_config[tid] = dict(cfg)
        except Exception:
            tabs_config = {}

        def _run():
            try:
                from app.agent.rag.ingest import ingest_dual_knowledge

                result = ingest_dual_knowledge(tabs_config=tabs_config or None)
            except Exception as exc:
                result = {"ok": False, "error": str(exc)}
            QTimer.singleShot(0, lambda: self._on_knowledge_rebuild_done(result))

        threading.Thread(target=_run, name="stdms-rag-ingest", daemon=True).start()

    def _on_knowledge_rebuild_done(self, result: dict):
        self._agent_knowledge_busy = False
        if hasattr(self, "agent_rebuild_knowledge_btn"):
            self.agent_rebuild_knowledge_btn.setEnabled(True)
        if hasattr(self, "_refresh_agent_metric_cards"):
            self._refresh_agent_metric_cards()
        ok = bool(result.get("ok"))
        docs = result.get("documents", 0)
        chunks = result.get("chunks", 0)
        indexed = result.get("indexed", 0)
        err = result.get("error") or (result.get("errors") or [None])[0]
        space_n = (result.get("space") or {}).get("documents", 0)
        ground_n = (result.get("ground") or {}).get("documents", 0)
        fsm_path = (result.get("fsm_export") or {}).get("path")
        if ok:
            msg = (
                f"Dual knowledge ready: space={space_n} doc(s), ground={ground_n} doc(s), "
                f"{chunks} chunk(s) total ({indexed} updated). "
                f"FSM export: {fsm_path or 'n/a'}"
            )
            self.statusBar().showMessage(msg, 8000)
            if hasattr(self, "_append_agent_chat"):
                self._append_agent_chat("System", msg)
        else:
            detail = err or result.get("note") or "unknown error"
            self.statusBar().showMessage(f"Knowledge rebuild failed: {detail}", 8000)
            QMessageBox.warning(
                self,
                "Rebuild Knowledge",
                f"Could not rebuild dual knowledge indexes.\n\n{detail}\n\n"
                "Ensure Ollama is running and: ollama pull nomic-embed-text\n"
                "Indexes: data/knowledge_index/rag_space.sqlite + rag_ground.sqlite",
            )

    def show_agent_decisions_dialog(self):
        """Show audit log in a scrollable dialog with optional tab filter."""
        audit = getattr(self, "_agent_audit", None)
        if audit is None and getattr(self, "agent_bridge", None) is not None:
            audit = getattr(self.agent_bridge, "audit", None)
        if audit is None:
            QMessageBox.information(self, "Agent Decisions", "Audit log is not available.")
            return
        try:
            decisions = audit.list_decisions(limit=200)
        except Exception as exc:
            QMessageBox.warning(self, "Agent Decisions", f"Read error: {exc}")
            return

        dlg = QDialog(self)
        dlg.setWindowTitle("Agent Decisions")
        dlg.setMinimumSize(820, 480)
        v = QVBoxLayout(dlg)

        filter_row = QHBoxLayout()
        filter_row.addWidget(QLabel("Filter by tab:"))
        tab_filter = QComboBox()
        tab_filter.addItem("All tabs", None)
        tab_ids = sorted({str(d.get("tab_id")) for d in decisions if d.get("tab_id")})
        # Also include live custom tab titles when available
        for tab_id, widget in getattr(self, "custom_tabs", {}).items():
            title = None
            try:
                snap = widget.get_snapshot() if hasattr(widget, "get_snapshot") else {}
                title = (snap or {}).get("title")
            except Exception:
                title = None
            label = f"{title} ({tab_id[:8]}…)" if title else tab_id
            if tab_filter.findData(tab_id) < 0:
                tab_filter.addItem(label, tab_id)
            if tab_id in tab_ids:
                tab_ids.remove(tab_id)
        for tab_id in tab_ids:
            tab_filter.addItem(tab_id, tab_id)
        filter_row.addWidget(tab_filter, 1)
        v.addLayout(filter_row)

        table = QTableWidget(0, 6)
        table.setHorizontalHeaderLabels(["ID", "Time", "Tab", "Tool", "Outcome", "Reasoning"])
        table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        table.setAlternatingRowColors(True)
        table.setSelectionBehavior(QAbstractItemView.SelectRows)
        table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        table.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        table.setWordWrap(True)
        v.addWidget(table, 1)

        def _populate(selected_tab_id=None):
            rows = decisions
            if selected_tab_id:
                rows = [d for d in decisions if str(d.get("tab_id") or "") == str(selected_tab_id)]
            table.setRowCount(len(rows))
            for row, item in enumerate(rows):
                cells = [
                    str(item.get("id", "")),
                    str(item.get("timestamp", ""))[:19],
                    str(item.get("tab_id") or "—"),
                    str(item.get("tool_called") or "—"),
                    str(item.get("outcome") or "—"),
                    str(item.get("reasoning") or item.get("context_summary") or "")[:500],
                ]
                for col, text in enumerate(cells):
                    table.setItem(row, col, QTableWidgetItem(text))
            table.resizeRowsToContents()

        def _on_filter(_idx=None):
            _populate(tab_filter.currentData())

        tab_filter.currentIndexChanged.connect(_on_filter)
        _populate(None)

        close_btn = QPushButton("Close")
        close_btn.clicked.connect(dlg.accept)
        v.addWidget(close_btn)
        dlg.exec_()
