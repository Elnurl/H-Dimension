"""One-shot extractor for Slice C Wave 1. Run from repo root with py -3.10."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAIN = ROOT / "main.py"


def read_lines() -> list[str]:
    return MAIN.read_text(encoding="utf-8").splitlines(True)


def slice_lines(lines: list[str], start: int, end: int) -> str:
    """1-indexed inclusive start, exclusive end."""
    return "".join(lines[start - 1 : end - 1])


def write(path: Path, *parts: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(parts), encoding="utf-8")
    print(f"wrote {path.relative_to(ROOT)}")


def main() -> None:
    lines = read_lines()
    print(f"main.py lines: {len(lines)}")

    # --- observability.py ---
    obs_header = (
        '"""Lightweight observability: traces, metrics, health HTTP."""\n'
        "from __future__ import annotations\n\n"
        "import datetime\n"
        "import json\n"
        "import logging\n"
        "import threading\n"
        "import time\n"
        "import uuid\n"
        "from collections import defaultdict\n"
        "from contextlib import contextmanager\n"
        "from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer\n\n"
        'logger = logging.getLogger("SecureAnomalyDetection")\n\n\n'
    )
    obs_footer = (
        "\n\n# Process-wide singleton (main.py starts HTTP when enabled).\n"
        'OBSERVABILITY = ObservabilityManager(service_name="telemetry_system")\n'
    )
    write(
        ROOT / "app" / "monitoring" / "observability.py",
        obs_header,
        slice_lines(lines, 332, 534),
        obs_footer,
    )

    # --- data_processor.py ---
    dp_header = (
        '"""Live DataProcessor extracted from main.py (Slice C Wave 1)."""\n'
        "from __future__ import annotations\n\n"
        "import logging\n"
        "import os\n"
        "import traceback\n\n"
        "import numpy as np\n"
        "import pandas as pd\n"
        "from scipy import stats\n"
        "from sklearn.decomposition import PCA\n"
        "from sklearn.preprocessing import MinMaxScaler, StandardScaler\n"
        "from statsmodels.tsa.stattools import adfuller\n\n"
        "from app.ingestion.data_reader import DataReader\n"
        "from app.monitoring.observability import OBSERVABILITY\n\n"
        'logger = logging.getLogger("SecureAnomalyDetection")\n\n\n'
    )
    dp_body = slice_lines(lines, 3008, 3478)
    dp_body = dp_body.replace("ModularDataReader", "DataReader")
    write(
        ROOT / "app" / "ingestion" / "data_processor.py",
        dp_header,
        slice_lines(lines, 1722, 1729),
        "\n\n",
        dp_body,
    )

    # --- multi_agent.py ---
    ma_header = (
        '"""Multi-agent fusion models extracted from main.py (Slice C Wave 1)."""\n'
        "from __future__ import annotations\n\n"
        "import logging\n"
        "import os\n\n"
        "import numpy as np\n"
        "import pandas as pd\n\n"
        'logger = logging.getLogger("SecureAnomalyDetection")\n\n'
        "try:\n"
        "    import psutil  # noqa: F401\n"
        "    PSUTIL_AVAILABLE = True\n"
        "except ImportError:\n"
        "    PSUTIL_AVAILABLE = False\n\n"
        "try:\n"
        "    from pmdarima import auto_arima  # noqa: F401\n"
        "    PMDARIMA_AVAILABLE = True\n"
        "except ImportError:\n"
        "    PMDARIMA_AVAILABLE = False\n"
        "    auto_arima = None  # type: ignore\n\n"
        "try:\n"
        "    from statsmodels.tsa.arima.model import ARIMA\n"
        "    from statsmodels.tsa.statespace.sarimax import SARIMAX\n"
        "    STATSMODELS_ARIMA_AVAILABLE = True\n"
        "except ImportError:\n"
        "    STATSMODELS_ARIMA_AVAILABLE = False\n"
        "    ARIMA = None  # type: ignore\n"
        "    SARIMAX = None  # type: ignore\n\n"
        "TENSORFLOW_AVAILABLE = False\n"
        "try:\n"
        "    import tensorflow as tf\n"
        "    if tf.__version__:\n"
        "        from tensorflow.keras.layers import (\n"
        "            Input, Dense, LSTM, Conv1D, MaxPooling1D, Flatten, Dropout, Reshape,\n"
        "        )\n"
        "        from tensorflow.keras.models import Model, Sequential\n"
        "        from tensorflow.keras.optimizers import Adam\n"
        "        from tensorflow.keras.callbacks import EarlyStopping\n"
        "        tf.get_logger().setLevel('ERROR')\n"
        "        os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'\n"
        "        TENSORFLOW_AVAILABLE = True\n"
        "except (ImportError, AttributeError):\n"
        '    logger.warning("TensorFlow not available. Deep learning models will be disabled.")\n\n'
        "try:\n"
        "    from system_health_monitor import SystemHealthMonitor, SklearnAutoencoder\n"
        "except ImportError:\n"
        "    SystemHealthMonitor = None  # type: ignore\n"
        "    SklearnAutoencoder = None  # type: ignore\n\n\n"
    )
    write(
        ROOT / "app" / "models" / "multi_agent.py",
        ma_header,
        slice_lines(lines, 958, 997),  # create_sequences helpers
        "\n\n",
        slice_lines(lines, 998, 1632),  # agents + fusion
    )

    # --- detectors.py ---
    det_header = (
        '"""Production anomaly detectors extracted from main.py (Slice C Wave 1).\n\n'
        "Separate from app.models.anomaly_engine.AnomalyModel (modular/dead MainWindow path).\n"
        '"""\n'
        "from __future__ import annotations\n\n"
        "import logging\n"
        "import os\n"
        "import traceback\n"
        "import warnings\n\n"
        "import joblib\n"
        "import numpy as np\n"
        "import pandas as pd\n"
        "from sklearn.ensemble import IsolationForest, RandomForestClassifier, ExtraTreesClassifier\n"
        "from sklearn.neighbors import LocalOutlierFactor\n"
        "from sklearn.preprocessing import MinMaxScaler, StandardScaler\n"
        "from sklearn.svm import OneClassSVM\n"
        "from sklearn.tree import ExtraTreeClassifier\n"
        "from sklearn.linear_model import SGDOneClassSVM, PassiveAggressiveClassifier\n\n"
        'logger = logging.getLogger("SecureAnomalyDetection")\n\n'
    )
    write(
        ROOT / "app" / "models" / "detectors.py",
        det_header,
        slice_lines(lines, 3479, 3522),  # optional TF/Prophet/River flags
        "\n\n",
        slice_lines(lines, 272, 287),  # get_supported / to_internal / resolve
        "\n\n",
        slice_lines(lines, 3522, 5749),  # three detector classes
    )
    print("DONE extract files")


if __name__ == "__main__":
    main()
