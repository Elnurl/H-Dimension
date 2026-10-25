from app.monitoring.health_explain import explain_health_decision


def test_warning_with_no_flags_names_fusion():
    text = explain_health_decision(
        health_state="Warning",
        fused_score=0.608,
        threshold=0.600,
        anomaly_counts={"Isolation Forest": 0, "Z-Score": 0},
        row_count=64,
    )
    assert text.startswith("Warning is from fusion")
    assert "0.608" in text
    assert "0.600" in text
    assert "No row was flagged." in text


def test_healthy_with_flags_does_not_call_itself_warning():
    text = explain_health_decision(
        health_state="Healthy",
        fused_score=0.210,
        threshold=0.550,
        anomaly_counts={"Isolation Forest": 18},
        row_count=64,
    )
    assert text.startswith("Healthy")
    assert "Isolation Forest 18/64" in text
    assert "did not cross the threshold" in text
    assert "Warning" not in text


def test_critical_stays_a_fusion_decision():
    text = explain_health_decision(
        health_state="Critical",
        fused_score=0.940,
        threshold=0.600,
        anomaly_counts={"Prophet": 40},
        row_count=64,
    )
    assert text.startswith("Critical is from fusion")
    assert "Prophet 40/64" in text
