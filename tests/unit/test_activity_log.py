from pathlib import Path

from app.ui.activity_log import parse_security_log_line, read_recent_events


def test_parse_event_without_colon():
    line = "2026-10-03 20:13:20,217 - SecureAnomalyDetection - INFO - User elnur switched to test tab"
    event = parse_security_log_line(line)
    assert event["time"] == "2026-10-03 20:13:20,217"
    assert event["level"] == "INFO"
    assert event["action"] == "Event"
    assert event["details"] == "User elnur switched to test tab"


def test_parse_event_splits_action_and_details():
    line = "2026-10-03 20:22:17,579 - SecureAnomalyDetection - WARNING - Auto-lock timer changed: 15 minutes"
    event = parse_security_log_line(line)
    assert event["action"] == "Auto-lock timer changed"
    assert event["details"] == "15 minutes"
    assert event["level"] == "WARNING"


def test_read_recent_events_keeps_tail(tmp_path: Path):
    log = tmp_path / "security.log"
    lines = [
        f"2026-10-03 20:00:{i:02d},000 - App - INFO - User switched to tab {i}"
        for i in range(5)
    ]
    log.write_text("\n".join(lines) + "\n", encoding="utf-8")
    events = read_recent_events(log, limit=2)
    assert [e["details"] for e in events] == [
        "User switched to tab 3",
        "User switched to tab 4",
    ]


def test_missing_log_is_empty(tmp_path: Path):
    assert read_recent_events(tmp_path / "missing.log") == []


def test_large_file_reads_only_the_tail(tmp_path: Path):
    log = tmp_path / "security.log"
    head = "2026-10-03 19:00:00,000 - App - INFO - old event should be skipped\n" * 50
    tail = "2026-10-03 20:00:01,000 - App - INFO - newest event\n"
    log.write_bytes(head.encode("utf-8") + b"x" * 20_000 + b"\n" + tail.encode("utf-8"))
    events = read_recent_events(log, limit=5, max_bytes=200)
    assert events
    assert events[-1]["details"] == "newest event"
    assert all("old event" not in event["details"] for event in events)
