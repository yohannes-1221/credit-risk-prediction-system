import json
from pathlib import Path
import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier

from config import Config
from ml.preprocessing import prepare_features


def main():
    dataset_path = Path(Config.DATASET_PATH)
    if not dataset_path.exists():
        raise FileNotFoundError(f"Dataset not found at: {dataset_path}")

    df = pd.read_csv(dataset_path)
    X, y, columns = prepare_features(df)

    if len(y) == 0:
        raise ValueError("Prepared dataset has zero rows.")

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    models = {
        "Logistic Regression": LogisticRegression(max_iter=1000, random_state=42),
        "Decision Tree": DecisionTreeClassifier(max_depth=12, random_state=42),
        "Random Forest": RandomForestClassifier(
            n_estimators=150, random_state=42, n_jobs=-1
        ),
    }

    results = {}
    best_model_name = None
    best_f1 = -1.0
    best_model = None

    for name, clf in models.items():
        clf.fit(X_train, y_train)
        preds = clf.predict(X_test)
        probs = (
            clf.predict_proba(X_test)[:, 1]
            if hasattr(clf, "predict_proba")
            else preds
        )

        acc = float(accuracy_score(y_test, preds))
        prec = float(precision_score(y_test, preds, zero_division=0))
        rec = float(recall_score(y_test, preds, zero_division=0))
        f1 = float(f1_score(y_test, preds, zero_division=0))
        roc = float(roc_auc_score(y_test, probs))

        results[name] = {
            "accuracy": acc,
            "precision": prec,
            "recall": rec,
            "f1_score": f1,
            "roc_auc": roc,
        }
        print(
            f"{name:20s} | Acc: {acc:.4f} | Prec: {prec:.4f} | "
            f"Rec: {rec:.4f} | F1: {f1:.4f} | AUC: {roc:.4f}"
        )

        if f1 > best_f1:
            best_f1 = f1
            best_model_name = name
            best_model = clf

    model_path = Path(Config.MODEL_PATH)
    columns_path = Path(Config.COLUMNS_PATH)
    metrics_path = Path(Config.METRICS_PATH)

    model_path.parent.mkdir(parents=True, exist_ok=True)
    columns_path.parent.mkdir(parents=True, exist_ok=True)
    metrics_path.parent.mkdir(parents=True, exist_ok=True)

    joblib.dump(best_model, model_path)
    joblib.dump(columns, columns_path)

    summary = {
        "best_model": best_model_name,
        "models": results,
        "best_metrics": results[best_model_name],
    }
    with open(metrics_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print(f"\nBest Model: {best_model_name} (saved to {model_path})")


if __name__ == "__main__":
    main()