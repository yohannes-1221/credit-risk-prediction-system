from flask import flash, jsonify, redirect, render_template, session, url_for
from db import get_db_connection
from . import predictions_bp


@predictions_bp.route("/predictions")
def view_predictions():
    if not session.get("user_id"):
        flash("Please sign in to view prediction history.", "warning")
        return redirect(url_for("auth.login"))

    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT p.*, a.full_name AS applicant_name, a.applicant_code,
                   l.application_code, l.loan_amount
            FROM predictions p
            JOIN applicants a ON p.applicant_id = a.id
            LEFT JOIN loan_applications l ON p.loan_application_id = l.id
            ORDER BY p.created_at DESC
            """
        )
        rows = cursor.fetchall()
    except Exception as exc:
        flash(f"Failed to load prediction history: {exc}", "danger")
        rows = []
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()

    return render_template("prediction.html", predictions=rows)


@predictions_bp.route("/api/risk-summary")
def risk_summary():
    if not session.get("user_id"):
        return jsonify({"error": "Unauthorized"}), 401

    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT risk_category, COUNT(*) AS total
            FROM predictions
            GROUP BY risk_category
            """
        )
        data = cursor.fetchall()
        return jsonify({"summary": data})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()