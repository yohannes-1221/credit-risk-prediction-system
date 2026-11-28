import json
from pathlib import Path
import joblib
import pandas as pd
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.model_selection import train_test_split

from config import Config
from ml.preprocessing import prepare_features


def main():
    dataset_path = Path(Config.DATASET_PATH)
    model_path = Path(Config.MODEL_PATH)
    columns_path = Path(Config.COLUMNS_PATH)
    metrics_path = Path(Config.METRICS_PATH)

    if not dataset_path.exists():
        raise FileNotFoundError(f"Dataset not found: {dataset_path}")
    if not model_path.exists() or not columns_path.exists():
        raise FileNotFoundError("Trained model or model columns artifact is missing.")

    df = pd.read_csv(dataset_path)
    model = joblib.load(model_path)
    columns = joblib.load(columns_path)

    X, y, _ = prepare_features(df, fit_columns=columns)
    _, X_test, _, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    preds = model.predict(X_test)
    print("Confusion Matrix:")
    print(confusion_matrix(y_test, preds))
    print("\nClassification Report:")
    print(classification_report(y_test, preds, digits=4, zero_division=0))

    if metrics_path.exists():
        with open(metrics_path, "r", encoding="utf-8") as f:
            print("Saved Metrics Summary:")
            print(json.dumps(json.load(f), indent=2))


if __name__ == "__main__":
    main()