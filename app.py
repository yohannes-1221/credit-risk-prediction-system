from functools import wraps
from pathlib import Path
import json
import os

from flask import (
    Flask,
    flash,
    jsonify,
    redirect,
    render_template,
    session,
    url_for,
)
import joblib
import pandas as pd

from config import Config
from db import get_db_connection
from ml.preprocessing import prepare_features
from routes import auth_bp, applicants_bp, loans_bp, predictions_bp

app = Flask(__name__)
app.config.from_object(Config)

app.register_blueprint(auth_bp)
app.register_blueprint(applicants_bp)
app.register_blueprint(loans_bp)
app.register_blueprint(predictions_bp)

MODEL, MODEL_COLUMNS, METRICS_SUMMARY = None, None, {}


def load_ml_artifacts():
    global MODEL, MODEL_COLUMNS, METRICS_SUMMARY
    model_file = Path(app.config["MODEL_PATH"])
    columns_file = Path(app.config["COLUMNS_PATH"])
    metrics_file = Path(app.config["METRICS_PATH"])

    if model_file.exists():
        MODEL = joblib.load(model_file)
    if columns_file.exists():
        MODEL_COLUMNS = joblib.load(columns_file)
    if metrics_file.exists():
        with open(metrics_file, "r", encoding="utf-8") as f:
            METRICS_SUMMARY = json.load(f)


load_ml_artifacts()


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            flash("Please sign in first.", "warning")
            return redirect(url_for("auth.login"))
        return f(*args, **kwargs)
    return decorated


def classify_risk(prob: float) -> str:
    return "Low Risk" if prob < 0.35 else ("Medium Risk" if prob < 0.65 else "High Risk")


def predict_default_risk(payload: dict):
    if MODEL is None or MODEL_COLUMNS is None:
        load_ml_artifacts()
    if MODEL is None or MODEL_COLUMNS is None:
        raise RuntimeError("Trained model artifacts are not available.")

    row = {
        "Age": payload.get("age", 28),
        "Person Income": payload.get("person_income", 50000),
        "Employee Experience": payload.get("employee_experience", 2),
        "Loan Amount": payload.get("loan_amount", 10000),
        "Loan interest Rate": payload.get("loan_interest_rate", 10.5),
        "Loan percentage": payload.get("loan_percentage", 0.2),
        "Credit History": payload.get("credit_history", 3),
        "Credit Score": payload.get("credit_score", 680),
        "Gender": payload.get("gender", "Male"),
        "Education": payload.get("education", "Bachelor"),
        "Home Ownership": payload.get("home_ownership", "RENT"),
        "Loan Intent": payload.get("loan_intent", "PERSONAL"),
        "Previous Loan": payload.get("previous_loan", "No"),
    }
    X_aligned, _, _ = prepare_features(pd.DataFrame([row]), fit_columns=MODEL_COLUMNS)
    prob = (
        float(MODEL.predict_proba(X_aligned)[0][1])
        if hasattr(MODEL, "predict_proba")
        else float(MODEL.predict(X_aligned)[0])
    )
    prob = max(0.0, min(1.0, prob))
    return (1 if prob >= 0.5 else 0), round(prob, 4), classify_risk(prob)


@app.route("/")
@login_required
def dashboard():
    conn = None
    cur = None
    try:
        conn = get_db_connection()
        cur = conn.cursor(dictionary=True)

        cur.execute("SELECT COUNT(*) AS total FROM applicants")
        total_applicants = cur.fetchone()["total"]

        cur.execute("SELECT COUNT(*) AS total FROM loan_applications")
        total_loans = cur.fetchone()["total"]

        cur.execute(
            "SELECT COUNT(*) AS total FROM loan_applications WHERE status = 'Approved'"
        )
        approved_loans = cur.fetchone()["total"]

        cur.execute(
            "SELECT COUNT(*) AS total FROM predictions WHERE risk_category = 'High Risk'"
        )
        high_risk_count = cur.fetchone()["total"]

        cur.execute(
            """
            SELECT p.id, a.full_name AS applicant_name, a.applicant_code,
                   p.default_probability, p.risk_category, p.officer_decision, p.created_at
            FROM predictions p
            JOIN applicants a ON p.applicant_id = a.id
            ORDER BY p.created_at DESC
            LIMIT 10
            """
        )
        recent_predictions = cur.fetchall()

        cur.execute(
            "SELECT risk_category, COUNT(*) AS cnt FROM predictions GROUP BY risk_category"
        )
        risk_map = {r["risk_category"]: r["cnt"] for r in cur.fetchall()}
    finally:
        if cur is not None:
            cur.close()
        if conn is not None:
            conn.close()

    chart_labels = ["Low Risk", "Medium Risk", "High Risk"]
    chart_values = [risk_map.get(lbl, 0) for lbl in chart_labels]

    return render_template(
        "dashboard.html",
        total_applicants=total_applicants,
        total_loans=total_loans,
        approved_loans=approved_loans,
        high_risk_count=high_risk_count,
        recent_predictions=recent_predictions,
        chart_labels=chart_labels,
        chart_values=chart_values,
        metrics_summary=METRICS_SUMMARY,
    )


@app.route("/reports")
@login_required
def reports():
    conn = None
    cur = None
    try:
        conn = get_db_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute(
            """
            SELECT risk_category, COUNT(*) AS total_count,
                   AVG(default_probability) AS avg_prob
            FROM predictions
            GROUP BY risk_category
            """
        )
        summary_rows = cur.fetchall()
    finally:
        if cur is not None:
            cur.close()
        if conn is not None:
            conn.close()

    return render_template(
        "reports.html", summary_rows=summary_rows, metrics_summary=METRICS_SUMMARY
    )


@app.route("/about")
@login_required
def about():
    return render_template("about.html", metrics_summary=METRICS_SUMMARY)


@app.route("/api/health")
def health():
    return jsonify({"status": "ok", "model_loaded": MODEL is not None})


if __name__ == "__main__":
    load_ml_artifacts()
    debug_mode = os.environ.get("FLASK_DEBUG", "1").strip().lower() in ("1", "true", "yes")
    app.run(host="127.0.0.1", port=5000, debug=debug_mode, use_reloader=False)