"""One sentence that ties health state, fusion score, and flagged rows together."""

from __future__ import annotations


def explain_health_decision(
    *,
    health_state: str,
    fused_score: float,
    threshold: float,
    anomaly_counts: dict | None = None,
    row_count: int = 0,
) -> str:
    """Status stays a fusion decision. The sentence also says how many rows were flagged.

    A high fusion score can happen when no row is marked. A healthy score can happen
    when some rows are marked. The counts do not change the state.
    """
    state = str(health_state or "Unknown")
    score = float(fused_score)
    limit = float(threshold)
    rows = max(int(row_count or 0), 0)
    counts = {str(name): int(value) for name, value in (anomaly_counts or {}).items()}
    total = sum(counts.values())
    numbers = f"fusion {score:.3f}, threshold {limit:.3f}"

    if total <= 0:
        flags = "No row was flagged."
    else:
        pieces = []
        for name, count in counts.items():
            if rows:
                pieces.append(f"{name} {count}/{rows}")
            else:
                pieces.append(f"{name} {count}")
        flags = ", ".join(pieces) + "."

    if state == "Critical":
        return f"Critical is from fusion ({numbers}). {flags}"
    if state == "Warning":
        return f"Warning is from fusion ({numbers}). {flags}"
    if total > 0:
        return (
            f"Healthy ({numbers}). {flags} "
            "Overall score did not cross the threshold."
        )
    return f"Healthy ({numbers}). {flags}"
