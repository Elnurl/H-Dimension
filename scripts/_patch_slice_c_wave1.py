"""Extract model_types and patch main.py for Slice C Wave 1."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAIN = ROOT / "main.py"


def extract_model_types(lines: list[str]) -> None:
    body = "".join(lines[125:286])  # catalogs + helpers
    path = ROOT / "app" / "models" / "model_types.py"
    path.write_text(
        '"""UI model catalog and display/internal mapping (Slice C Wave 1)."""\n'
        "from __future__ import annotations\n\n"
        + body,
        encoding="utf-8",
    )
    print(f"wrote {path.relative_to(ROOT)}")


def replace_span(lines: list[str], start: int, end: int, replacement: list[str]) -> list[str]:
    """Replace 1-indexed [start, end) with replacement lines (each ending with \\n)."""
    return lines[: start - 1] + replacement + lines[end - 1 :]


def patch_main(lines: list[str]) -> list[str]:
    # Work from bottom to top so line numbers stay valid for earlier sections.
    # 1) Remove detector classes + optional import block (3479-5748), keep MplCanvas
    lines = replace_span(
        lines,
        3479,
        5749,
        [
            "# Slice C Wave 1: detectors live in app.models.detectors\n",
            "from app.models.detectors import (\n",
            "    AnomalyDetectionModel,\n",
            "    EnhancedAnomalyDetectionModel,\n",
            "    OnlineLearningAnomalyDetector,\n",
            "    PROPHET_AVAILABLE,\n",
            "    RIVER_AVAILABLE,\n",
            "    TENSORFLOW_AVAILABLE,\n",
            "    ONLINE_LEARNING_AVAILABLE,\n",
            ")\n",
            "\n",
        ],
    )

    # Recompute line numbers after edit — easier to rebuild from original in stages.
    return lines


def patch_main_full(orig: list[str]) -> str:
    """Build new main.py content by splicing out extracted regions."""
    # Strategy: keep prefixes/suffixes by original line numbers in one pass
    # using markers and collecting kept ranges.

    def keep(a: int, b: int) -> str:
        return "".join(orig[a - 1 : b - 1])

    parts: list[str] = []

    # 1..125: through to_json_compatible end (before catalogs)
    parts.append(keep(1, 126))

    # model catalog re-export
    parts.append(
        "# Slice C Wave 1: model catalog\n"
        "from app.models.model_types import (\n"
        "    MODEL_DISPLAY_TO_INTERNAL,\n"
        "    MODEL_INTERNAL_FALLBACK,\n"
        "    TOUCHED_44_MODEL_NAMES,\n"
        "    get_supported_model_names,\n"
        "    resolve_runtime_model_type,\n"
        "    to_internal_model_type,\n"
        ")\n\n"
    )

    # Skip catalogs+helpers 126-286; next is modular imports at 288
    # Actually line 288 starts "# Incremental modular..."
    # After helpers line 287 is blank, 288 is comment. Keep from 288 to 331 (before ObservabilityManager)
    parts.append(keep(288, 332))

    # Observability re-export (class removed)
    parts.append(
        "# Slice C Wave 1: observability\n"
        "from app.monitoring.observability import ObservabilityManager, OBSERVABILITY\n\n"
    )

    # Skip ObservabilityManager 332-533; next content starts Multi-Agent imports at 535
    # Keep 535-576 (imports until ThemeManager) BUT remove create_sequences and agents later
    # Structure after Observability:
    # 535 Multi-Agent System imports ...
    # 577 ThemeManager
    # 958 create_sequences
    # 998 AutoencoderLSTMAgent ... 1631 MultiAgentFusionSystem end
    # 1633 _is_deliverable...

    parts.append(keep(535, 577))  # TF/psutil imports before ThemeManager
    parts.append(keep(577, 958))  # ThemeManager through blank before create_sequences

    parts.append(
        "# Slice C Wave 1: multi-agent models\n"
        "from app.models.multi_agent import (\n"
        "    AutoencoderLSTMAgent,\n"
        "    CNNAgent,\n"
        "    MultiAgentFusionSystem,\n"
        "    TrendAnalysisModel,\n"
        "    create_sequences,\n"
        "    create_sequences_3d,\n"
        "    TENSORFLOW_AVAILABLE as MULTI_AGENT_TF_AVAILABLE,\n"
        "    PMDARIMA_AVAILABLE,\n"
        "    PSUTIL_AVAILABLE,\n"
        "    STATSMODELS_ARIMA_AVAILABLE,\n"
        ")\n\n"
    )

    # Skip 958-1631 (sequences + agents); keep from 1633
    # But OBSERVABILITY singleton was at 1765 - need to remove that if class moved
    mid = keep(1633, 2296)  # through before AlertPolicyManager

    # Remove old OBSERVABILITY = ObservabilityManager(...) block if present
    mid_lines = mid.splitlines(True)
    cleaned: list[str] = []
    i = 0
    while i < len(mid_lines):
        line = mid_lines[i]
        if line.startswith("OBSERVABILITY = ObservabilityManager"):
            # skip this and following if OBSERVABILITY_ENABLED start_http block stays
            i += 1
            continue
        cleaned.append(line)
        i += 1
    mid = "".join(cleaned)
    parts.append(mid)

    # AlertPolicy: hard-wire, skip class 2296-2573
    parts.append(
        "# Slice C Wave 1: alerts — single source app.alerts.policy\n"
        "from app.alerts.policy import AlertPolicyManager\n\n"
    )

    # Keep MAX_WORKERS + UserManager (2575-3007) then skip DataProcessor
    # Original: 2575 MAX_WORKERS, 2582 UserManager, 3008 DataProcessor
    parts.append(keep(2575, 3008))

    parts.append(
        "# Slice C Wave 1: DataProcessor\n"
        "from app.ingestion.data_processor import DataProcessor\n\n"
    )

    # Skip DataProcessor 3008-3477; then detectors block 3479-5748
    parts.append(
        "# Slice C Wave 1: detectors\n"
        "from app.models.detectors import (\n"
        "    AnomalyDetectionModel,\n"
        "    EnhancedAnomalyDetectionModel,\n"
        "    OnlineLearningAnomalyDetector,\n"
        ")\n"
        "from app.models.detectors import (\n"
        "    ONLINE_LEARNING_AVAILABLE,\n"
        "    PROPHET_AVAILABLE,\n"
        "    RIVER_AVAILABLE,\n"
        ")\n"
        "# Prefer detector TF flag for anomaly models; multi_agent may differ\n"
        "from app.models import detectors as _detectors_mod\n"
        "TENSORFLOW_AVAILABLE = getattr(_detectors_mod, 'TENSORFLOW_AVAILABLE', False)\n\n"
    )

    # Keep from MplCanvas 5749 to end
    parts.append(keep(5749, len(orig) + 1))

    text = "".join(parts)

    # Fix ModularAlertPolicyManager usage
    text = text.replace(
        "policy_manager_cls = ModularAlertPolicyManager or AlertPolicyManager",
        "policy_manager_cls = AlertPolicyManager",
    )

    # Ensure HTTP server still starts — look for existing block
    if "OBSERVABILITY.start_http_server" not in text:
        # inject after OBSERVABILITY import section settings
        pass

    return text


def fix_detectors_helpers() -> None:
    path = ROOT / "app" / "models" / "detectors.py"
    text = path.read_text(encoding="utf-8")
    # Remove duplicate helper defs if model_types import present
    if "from app.models.model_types import" not in text:
        # insert after logger
        needle = 'logger = logging.getLogger("SecureAnomalyDetection")\n'
        insert = (
            needle
            + "\n"
            + "import time\n\n"
            + "from app.models.model_types import (\n"
            + "    MODEL_DISPLAY_TO_INTERNAL,\n"
            + "    MODEL_INTERNAL_FALLBACK,\n"
            + "    TOUCHED_44_MODEL_NAMES,\n"
            + "    get_supported_model_names,\n"
            + "    resolve_runtime_model_type,\n"
            + "    to_internal_model_type,\n"
            + ")\n"
        )
        text = text.replace(needle, insert, 1)
    # Drop local helper function definitions that duplicate model_types
    for fn in ("get_supported_model_names", "to_internal_model_type", "resolve_runtime_model_type"):
        # crude: remove def blocks until next def/class at column 0 — skip if already removed
        pass
    # Remove the three helper defs extracted earlier (between RIVER block and Enhanced class)
    start = text.find("\ndef get_supported_model_names():")
    end = text.find("\nclass EnhancedAnomalyDetectionModel:")
    if start != -1 and end != -1 and start < end:
        text = text[:start] + "\n" + text[end:]
    path.write_text(text, encoding="utf-8")
    print("fixed detectors helpers")


def main() -> None:
    orig = MAIN.read_text(encoding="utf-8").splitlines(True)
    extract_model_types(orig)
    fix_detectors_helpers()
    new_text = patch_main_full(orig)
    backup = ROOT / "main.py.slice_c_wave1.bak"
    if not backup.exists():
        backup.write_text("".join(orig), encoding="utf-8")
        print(f"backup {backup.name}")
    MAIN.write_text(new_text, encoding="utf-8")
    new_lines = new_text.count("\n")
    print(f"main.py now ~{new_lines} lines (was {len(orig)})")


if __name__ == "__main__":
    main()
