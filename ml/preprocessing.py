import numpy as np
import pandas as pd

TARGET_COLUMN = "Loan Status"

NUMERIC_COLUMNS = [
    "Age",
    "Person Income",
    "Employee Experience",
    "Loan Amount",
    "Loan interest Rate",
    "Loan percentage",
    "Credit History",
    "Credit Score",
]


def clean_and_engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    data = df.copy()
    data.columns = [col.strip() for col in data.columns]

    if "Age" in data.columns:
        age_num = pd.to_numeric(data["Age"], errors="coerce")
        valid_ages = age_num.loc[(age_num >= 18) & (age_num <= 100)]
        median_age = float(valid_ages.median()) if not valid_ages.empty else 28.0
        invalid_mask = age_num.isna() | (age_num < 18) | (age_num > 100)
        data["Age"] = age_num.where(~invalid_mask, median_age)

    for col in NUMERIC_COLUMNS:
        if col in data.columns:
            data[col] = pd.to_numeric(data[col], errors="coerce").fillna(0.0)

    if "Person Income" in data.columns and "Loan Amount" in data.columns:
        safe_income = data["Person Income"].replace(0.0, np.nan)
        ratio = (data["Loan Amount"] / safe_income).fillna(0.0)
        data["Loan_to_Income"] = np.clip(ratio, 0.0, 5.0)

    return data


def prepare_features(df: pd.DataFrame, fit_columns: list[str] | None = None):
    cleaned = clean_and_engineer_features(df)

    has_target = TARGET_COLUMN in cleaned.columns
    y = None
    if has_target:
        y = (
            pd.to_numeric(cleaned[TARGET_COLUMN], errors="coerce")
            .fillna(0)
            .astype(int)
        )
        X_raw = cleaned.drop(columns=[TARGET_COLUMN])
    else:
        X_raw = cleaned

    X_encoded = pd.get_dummies(X_raw, drop_first=True)

    if fit_columns is None:
        X_aligned = X_encoded
        columns = list(X_aligned.columns)
    else:
        X_aligned = X_encoded.reindex(columns=fit_columns, fill_value=0)
        columns = list(fit_columns)

    return X_aligned, y, columns