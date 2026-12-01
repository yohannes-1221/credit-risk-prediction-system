import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


class Config:
    SECRET_KEY = os.environ.get(
        "SECRET_KEY", "credit-risk-prediction-secret-key-2026"
    )

    # MySQL / TiDB Cloud Configuration
    MYSQL_HOST = os.environ.get("MYSQL_HOST", "127.0.0.1")
    MYSQL_PORT = int(os.environ.get("MYSQL_PORT", 3307))
    MYSQL_USER = os.environ.get("MYSQL_USER", "root")
    MYSQL_PASSWORD = os.environ.get("MYSQL_PASSWORD", "")
    MYSQL_DATABASE = os.environ.get("MYSQL_DATABASE", "credit_risk_db")
    MYSQL_SSL_CA = os.environ.get("MYSQL_SSL_CA", "")

    # ML & Dataset Paths
    DATASET_PATH = BASE_DIR / "dataset" / "credit_risk_dataset.csv"
    MODEL_PATH = BASE_DIR / "ml" / "credit_risk_model.pkl"
    COLUMNS_PATH = BASE_DIR / "ml" / "model_columns.pkl"
    METRICS_PATH = BASE_DIR / "ml" / "metrics_summary.json"
