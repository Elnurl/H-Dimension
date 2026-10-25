"""Intent routing must understand the situation — not command verbs."""

from __future__ import annotations

from collections import deque

from app.agent.bridge import MainWindowToolHost, set_tool_host
from app.agent.function_calling import run_function_calling
from app.agent.nodes import heuristic_route
from app.agent.ops_intent import (
    OpsIntent,
    classify_ops_intent,
    continue_create_with_path,
    fulfill_intent,
    mop_fields_for_create,
    is_about_attachment,
    is_confirm_followup,
    operator_query,
    resolve_tab,
    sanitize_tool_args,
    strip_node_traces,
)


class _FakeTab:
    def __init__(self, tab_id, title, *, mode="nominal", health="Healthy", alerts=0):
        self.tab_id = tab_id
        self.config = {"title": title, "data_folder": r"C:\data\sda_feed"}
        self.last_snapshot = {
            "tab_id": tab_id,
            "title": title,
            "health_state": health,
            "drift": True,
            "fusion_score": 0.8,
            "obs_ok": True,
            "alert_count": alerts,
            "trained_models": 4,
            "mission_mode": mode,
            "monitoring_active": True,
            "data_folder": r"C:\data\sda_feed",
        }
        self.anomaly_events = deque(
            [
                {"timestamp": "2026-09-12 12:00:00", "health_state": "Warning", "message": "spike"},
                {"timestamp": "2026-09-12 12:01:00", "health_state": "Warning", "message": "drift"},
            ],
            maxlen=50,
        )
        self.last_drift_result = {"drift": True, "score": 0.4}
        self.score_history = [0.2, 0.3, 0.8]

    def get_snapshot(self):
        return dict(self.last_snapshot)


class _FakeRegistry:
    def get_pending_retrain_signals(self):
        return [
            {"id": 1, "tab_id": "t-test", "feature": "eclipse", "drift_score": 0.7, "acknowledged": 0},
            {"id": 2, "tab_id": "t-test", "feature": "sun_factor", "drift_score": 0.6, "acknowledged": 0},
        ]


class _FakeWindow:
    def __init__(self):
        self.custom_tabs = {
            "t-test": _FakeTab("t-test", "test", mode="eclipse", health="Healthy", alerts=18),
            "t-ecl": _FakeTab("t-ecl", "Eclipse", mode="eclipse", health="Warning", alerts=3),
        }
        self.model_registry = _FakeRegistry()


def _host():
    h = MainWindowToolHost(_FakeWindow())
    set_tool_host(h)
    return h


def test_intent_without_command_verbs():
    """No göstər / yoxla / neçəsi var — still pick the live situation."""
    assert classify_ops_intent("test tabında vəziyyət necədir") == OpsIntent.TAB_DETAIL
    assert classify_ops_intent("test sağlamdır amma 500 anomaliya") == OpsIntent.EXPLAIN_LIVE
    assert classify_ops_intent("test tabının son hadisələri") == OpsIntent.TAB_HISTORY
    assert classify_ops_intent("test tabında hansı modellər train olunub") == OpsIntent.TAB_MODELS
    assert classify_ops_intent("gözləyən retrain siqnalları") == OpsIntent.PENDING_RETRAIN
    assert classify_ops_intent("test üçün risk və TTF") == OpsIntent.FORECAST
    assert classify_ops_intent(r"C:\Users\x\sda_feed qovluğu") == OpsIntent.INSPECT_FOLDER
    assert classify_ops_intent(
        r"okay use these data folder just see and reconfigure models for this data type --> C:\Users\Elnur\Desktop\Files\Data-genrator\sda_feed"
    ) == OpsIntent.INSPECT_FOLDER
    assert classify_ops_intent(
        "please reconfigure the models for this data type, make sure they are retrained"
    ) == OpsIntent.INSPECT_FOLDER
    assert classify_ops_intent(
        "timestamp,satellite_id,mission_mode,eclipse,sun_factor,battery_voltage,solar_current"
    ) == OpsIntent.INSPECT_FOLDER
    assert classify_ops_intent("eclipse üçün SOP yazmağı təklif et") == OpsIntent.WRITE_SOP
    assert classify_ops_intent("what is the eclipse procedure?") == OpsIntent.KNOWLEDGE
    assert classify_ops_intent("salam") == OpsIntent.CHAT
    assert classify_ops_intent("who are you") == OpsIntent.CHAT
    assert classify_ops_intent("pending retrain signals") == OpsIntent.PENDING_RETRAIN
    assert classify_ops_intent("hansı tablar açıqdır") == OpsIntent.FLEET
    assert classify_ops_intent("activate test tab") == OpsIntent.MUTATE
    assert classify_ops_intent("start test tab") == OpsIntent.MUTATE
    assert classify_ops_intent("test tabını işə sal") == OpsIntent.MUTATE
    assert classify_ops_intent("stop monitoring on test") == OpsIntent.MUTATE
    assert classify_ops_intent("could you please create new tab to test reliability") == OpsIntent.CREATE_TAB
    assert classify_ops_intent("nothing just create") == OpsIntent.CREATE_TAB
    # Live typos: words between create and tab, and "jusdt" / "moniting" / "arat"
    assert classify_ops_intent("create solar array moniting tab") == OpsIntent.CREATE_TAB
    assert classify_ops_intent("no jusdt create it") == OpsIntent.CREATE_TAB
    assert is_confirm_followup("no jusdt create it")
    assert (
        classify_ops_intent(
            "solar array monitoring tabi adinde tab arat daxilinde current voltage"
        )
        == OpsIntent.CREATE_TAB
    )
    assert classify_ops_intent("which tab created to monitor to the eclipse operation") != OpsIntent.CREATE_TAB
    assert classify_ops_intent("Give me a full health report for all tabs") == OpsIntent.FLEET


_SYLLABUS = (
    "Aerospace software engineering covers monitoring, health, status, models, "
    "eclipse and imaging operations for the satellite bus.\n"
)


def _with_attachment(question: str) -> str:
    from app.agent.chat_attachments import ATTACHMENT_MARK

    return (
        f"{question}\n\n{ATTACHMENT_MARK}\n\n"
        f"### Attached file: Aerospace_Software_Engineering_Syllabus.pdf\n\n{_SYLLABUS}"
    )


def test_attachment_does_not_become_a_fleet_command():
    vague = _with_attachment("what is that?")
    summary = _with_attachment("read this document and summarise it for me")
    assert operator_query(vague) == "what is that?"
    assert "eclipse" not in operator_query(vague)
    assert is_about_attachment(vague)
    assert is_about_attachment(summary)
    assert classify_ops_intent(vague) == OpsIntent.KNOWLEDGE
    assert classify_ops_intent(summary) == OpsIntent.KNOWLEDGE
    assert heuristic_route(summary) == "knowledge"
    fleet = _with_attachment("Give me a full health report for all tabs")
    assert not is_about_attachment(fleet)
    assert classify_ops_intent(fleet) == OpsIntent.FLEET


def test_attachment_answer_uses_the_file_not_the_fleet():
    from app.agent.nodes import CLLMNode, MultiNodePipeline

    question = _with_attachment("read this document and summarise it for me")
    node = CLLMNode(allow_llm=False)
    text, used_llm = node.answer_attachment(question)
    assert used_llm is False
    assert "Aerospace_Software_Engineering_Syllabus.pdf" in text
    assert "knowledge bazasında yoxdur" not in text
    result = MultiNodePipeline(allow_llm=False).run(question, host=None)
    assert result.route == "knowledge"
    assert result.outcome == "attachment"
    assert result.tool_trace == []
    assert "Syllabus" in result.reply or "syllabus" in result.reply.lower() or "Aerospace" in result.reply


def test_mop_attachment_supplies_title_and_data_folder():
    from app.agent.chat_attachments import ATTACHMENT_MARK
    from app.agent.function_calling import _title_from_create_message

    body = (
        "Procedure title: Solar Array Monitoring\n"
        r"Data folder: C:\Users\Elnur\Desktop\Files\STDMS_3.1\dataprsedure" "\n"
        "Background\n"
        "The array feeds the bus.\n"
        "Purpose\n"
        "Monitor solar array voltage, current, and power.\n"
        "Steps\n"
        "1. Load the folder.\n"
    )
    message = f"bu MOP senedine gore tab yarat\n\n{ATTACHMENT_MARK}\n\n{body}"
    suffix = mop_fields_for_create(message)
    assert "named as Solar Array Monitoring" in suffix
    assert r"STDMS_3.1\dataprsedure" in suffix
    assert "voltage, current, and power" in suffix
    assert classify_ops_intent(message) == OpsIntent.CREATE_TAB
    assert _title_from_create_message(
        f"bu MOP senedine gore tab yarat\n{suffix}",
        r"C:\Users\Elnur\Desktop\Files\STDMS_3.1\dataprsedure",
    ) == "Solar Array Monitoring"


def test_folder_path_continues_a_create_tab_request():
    prev = "create new tab named as solar array monitorng"
    path = r"C:\Users\Elnur\Desktop\Files\STDMS_3.1\data"
    merged = continue_create_with_path(path, OpsIntent.CREATE_TAB, prev)
    assert merged == f"{prev}\n{path}"
    assert continue_create_with_path(path, OpsIntent.CHAT, prev) is None
    assert continue_create_with_path("what is the eclipse procedure?", OpsIntent.CREATE_TAB, prev) is None
    from app.agent.function_calling import _title_from_create_message

    assert _title_from_create_message(merged, path) == "Solar Array Monitorng"


def test_procedure_title_beats_a_sentence_and_a_glued_path():
    from app.agent.function_calling import _title_from_create_message
    from app.agent.smart_config import post_approve_tab_instruction, suggest_tab_config

    message = (
        "based on this document create a tab\n"
        "named as Solar Array Monitoring On This Data C:\\Users\\Elnur\\Desktop\\Files\n"
        "Procedure title: Solar Array Monitoring\n"
    )
    assert _title_from_create_message(message, r"C:\data") == "Solar Array Monitoring"
    glued = r"create new tab named as solar array monitorng on this data C:\Users\Elnur\Desktop\Files"
    assert _title_from_create_message(glued, r"C:\data") == "Solar Array Monitorng"
    bare = "Procedure title Solar Array Monitoring\nData folder: C:\\feed\n"
    assert "named as Solar Array Monitoring" in mop_fields_for_create(
        f"tab yarat\n\n--- Attached files (operator upload; use as primary context) ---\n\n{bare}"
    )
    step = post_approve_tab_instruction("Solar Array Monitoring")
    assert "Train All" in step
    assert "Start monitoring" in step
    sug = suggest_tab_config(
        title="Solar Array Monitoring",
        data_folder=r"C:\feed",
        inspection={
            "ok": True,
            "data_folder": r"C:\feed",
            "numeric_cols": ["voltage", "current", "power"],
            "row_count": 180,
            "timestamp_candidates": ["timestamp"],
        },
    )
    why = " ".join(str(m.get("why") or "") for m in sug["models"])
    assert "voltage" in why
    assert {m["model_type"] for m in sug["models"]} <= {
        "Isolation Forest",
        "Z-Score",
        "Local Outlier Factor",
        "IQR (Interquartile Range)",
    }


def test_create_tab_from_a_procedure_file_is_not_an_sop():
    from app.agent.function_calling import _is_write_document_intent
    from app.agent.ops_intent import is_create_tab_intent, is_write_sop_intent

    msg = "based on this procedure file create tab"
    assert is_create_tab_intent(msg)
    assert not is_write_sop_intent(msg)
    assert not _is_write_document_intent(msg)
    assert classify_ops_intent(msg) == OpsIntent.CREATE_TAB
    assert is_write_sop_intent("create procedure named Eclipse, SOP-9")
    assert is_write_sop_intent("sop yaz")
    assert heuristic_route("Why is the test tab Healthy with 500 anomalies?") == "tool"
    assert heuristic_route("what is the eclipse procedure?") == "knowledge"
    assert heuristic_route("sop yaz") == "tool"


def test_resolve_tab_uses_title_not_mission_mode():
    host = _host()
    try:
        hit = resolve_tab("test tabında fusion və drift", host)
        assert hit is not None
        assert hit.title == "test"
        assert hit.tab_id == "t-test"
        # Asking about the Eclipse-titled tab still works
        ecl = resolve_tab("Eclipse tab warnings", host)
        assert ecl is not None
        assert ecl.title == "Eclipse"
        # Bare mission-mode word must not steal the named tab
        steal = sanitize_tool_args(
            "list_tab_models",
            {"tab_id": "eclipse"},
            message="test tabında hansı modellər",
            host=host,
        )
        assert steal["tab_id"] == "t-test"
        assert steal["tab_title"] == "test"
    finally:
        set_tool_host(None)


def test_fulfill_history_and_retrain_and_fleet():
    host = _host()
    try:
        hist = fulfill_intent("test tabının son 2 hadisəsi", host)
        assert hist["ok"]
        assert any(t["tool"] == "get_tab_history" for t in hist["tool_trace"])
        assert "spike" in hist["reply"] or "Warning" in hist["reply"]

        retr = fulfill_intent("pending retrain signals", host)
        assert any(t["tool"] == "check_pending_retrain_signals" for t in retr["tool_trace"])
        assert "2" in retr["reply"]

        fleet = fulfill_intent("hansı tablar var", host)
        assert "test" in fleet["reply"]
        assert "Eclipse" in fleet["reply"]
        obs_block = fleet["reply"].split("[Analysis]")[0]
        analysis_block = fleet["reply"].split("[Analysis]")[1].split("[Recommendation]")[0].strip()
        assert "- test" in obs_block or "- Eclipse" in obs_block
        assert not analysis_block.startswith("- ")
        assert "açıq tab" in analysis_block.lower()

        inspect = fulfill_intent(
            r"okay use this data folder and reconfigure models --> C:\Users\x\sda_feed",
            host,
        )
        assert inspect["intent"] == OpsIntent.INSPECT_FOLDER.value
        assert any(t["tool"] == "inspect_data_folder" for t in inspect["tool_trace"])
        assert "satellite telemetry" in inspect["reply"].lower() or "inspect" in inspect["reply"].lower()
    finally:
        set_tool_host(None)


def test_function_calling_runs_tools_when_llm_only_promises(host_unused=None):
    host = _host()
    try:
        def fake_chat(messages, tools=None, **kwargs):
            return {
                "role": "assistant",
                "content": "I will call get_tab_history for the last events.",
                "tool_calls": [],
            }

        result = run_function_calling(
            "test tabının son hadisələri",
            host=host,
            chat_fn=fake_chat,
            generate_fn=lambda *a, **k: None,
            reachable_fn=lambda *a, **k: True,
        )
        assert result["ok"] is True
        assert any(t.get("tool") == "get_tab_history" for t in result["tool_trace"])
        assert "I will call" not in (result["reply"] or "")
        assert "test" in (result["reply"] or "").lower() or "Warning" in (result["reply"] or "")
    finally:
        set_tool_host(None)


def test_fulfill_activate_proposes_start(monkeypatch):
    host = _host()
    host._window.custom_tabs["t-test"].last_snapshot["monitoring_active"] = False
    called = {}

    def _fake_start(**kwargs):
        called.update(kwargs)
        return {"ok": True, "draft_id": 77, "kind": "start_monitoring"}

    monkeypatch.setattr("app.agent.tools.propose_start_monitoring", _fake_start)
    try:
        out = fulfill_intent("activate test tab", host)
        assert out["intent"] == OpsIntent.MUTATE.value
        assert any(t["tool"] == "propose_start_monitoring" for t in out["tool_trace"])
        assert "77" in (out["reply"] or "")
        assert "Approve" in (out["reply"] or "")
        assert called.get("tab_id") == "t-test"
        host._window.custom_tabs["t-test"].last_snapshot["monitoring_active"] = True
        already = fulfill_intent("activate test tab", host)
        assert "already" in (already["reply"] or "").lower()
        assert not any(t.get("tool") == "propose_start_monitoring" for t in already["tool_trace"])
    finally:
        set_tool_host(None)


def test_function_calling_activate_does_not_only_inspect(monkeypatch):
    host = _host()
    host._window.custom_tabs["t-test"].last_snapshot["monitoring_active"] = False

    def _fake_start(**kwargs):
        return {"ok": True, "draft_id": 12, "kind": "start_monitoring"}

    monkeypatch.setattr("app.agent.tools.propose_start_monitoring", _fake_start)
    try:
        result = run_function_calling(
            "activate test tab",
            host=host,
            chat_fn=lambda *a, **k: {"role": "assistant", "content": "I will look at the tab.", "tool_calls": []},
            generate_fn=lambda *a, **k: None,
            reachable_fn=lambda *a, **k: True,
        )
        assert any(t.get("tool") == "propose_start_monitoring" for t in result["tool_trace"])
        assert "12" in (result["reply"] or "")
        assert "get_tab_detail" not in (result["reply"] or "")
    finally:
        set_tool_host(None)


def test_strip_node_traces():
    text = "[R-LLM] routing → tool\n[M-LLM] quiet\n[RA-LLM] tools used: (none)\nFleet is quiet."
    assert strip_node_traces(text) == "Fleet is quiet."
