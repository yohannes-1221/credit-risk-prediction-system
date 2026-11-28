import uuid
from flask import flash, redirect, render_template, request, session, url_for
from db import get_db_connection
from . import loans_bp


def _parse_int(value, default=None):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _parse_float(value, default=None):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


@loans_bp.route("/loans", methods=["GET", "POST"])
def manage_loans():
    if not session.get("user_id"):
        flash("Please sign in to submit and score loan applications.", "warning")
        return redirect(url_for("auth.login"))

    from app import predict_default_risk

    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        if request.method == "POST":
            applicant_id = _parse_int(request.form.get("applicant_id"))
            loan_amount = _parse_float(request.form.get("loan_amount"))
            loan_duration_months = _parse_int(
                request.form.get("loan_duration_months"), 12
            )
            loan_intent = (
                request.form.get("loan_intent", "PERSONAL").strip() or "PERSONAL"
            )
            loan_interest_rate = _parse_float(
                request.form.get("loan_interest_rate"), 10.5
            )

            if not applicant_id:
                flash("Please select a valid applicant.", "danger")
                return redirect(url_for("loans.manage_loans"))

            if loan_amount is None or loan_amount <= 0:
                flash("Loan amount must be greater than zero.", "danger")
                return redirect(url_for("loans.manage_loans"))

            if loan_duration_months is None or loan_duration_months <= 0:
                flash("Loan term (months) must be greater than zero.", "danger")
                return redirect(url_for("loans.manage_loans"))

            if loan_interest_rate is None or loan_interest_rate < 0:
                flash("Interest rate cannot be negative.", "danger")
                return redirect(url_for("loans.manage_loans"))

            cursor.execute("SELECT * FROM applicants WHERE id = %s", (applicant_id,))
            applicant = cursor.fetchone()
            if not applicant:
                flash("Applicant not found.", "danger")
                return redirect(url_for("loans.manage_loans"))

            app_code = f"LN-{uuid.uuid4().hex[:8].upper()}"
            income = float(applicant.get("person_income") or 0) or 1.0
            loan_percentage = round(min(5.0, loan_amount / income), 4)

            try:
                cursor.execute(
                    """
                    INSERT INTO loan_applications (
                        application_code, applicant_id, loan_amount, loan_duration_months,
                        loan_intent, loan_interest_rate, loan_percentage, status, submitted_by
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, 'Pending', %s)
                    """,
                    (
                        app_code,
                        applicant_id,
                        loan_amount,
                        loan_duration_months,
                        loan_intent,
                        loan_interest_rate,
                        loan_percentage,
                        session.get("user_id"),
                    ),
                )
                loan_id = cursor.lastrowid

                pred_class, prob, risk_category = predict_default_risk(
                    {
                        "age": applicant["age"],
                        "person_income": applicant["person_income"],
                        "employee_experience": applicant["employee_experience"],
                        "loan_amount": loan_amount,
                        "loan_interest_rate": loan_interest_rate,
                        "loan_percentage": loan_percentage,
                        "credit_history": applicant["credit_history"],
                        "credit_score": applicant["credit_score"],
                        "gender": applicant["gender"],
                        "education": applicant["education"],
                        "home_ownership": applicant["home_ownership"],
                        "loan_intent": loan_intent,
                        "previous_loan": applicant["previous_loan"],
                    }
                )

                cursor.execute(
                    """
                    INSERT INTO predictions (
                        loan_application_id, applicant_id, model_name,
                        predicted_class, default_probability, risk_category, predicted_by
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        loan_id,
                        applicant_id,
                        "Random Forest",
                        pred_class,
                        prob,
                        risk_category,
                        session.get("user_id"),
                    ),
                )
                conn.commit()
                flash(
                    f"Application {app_code} scored: {risk_category} ({prob:.2%}).",
                    "info",
                )
            except Exception as exc:
                conn.rollback()
                flash(f"Failed to process loan application: {exc}", "danger")

            return redirect(url_for("loans.manage_loans"))

        cursor.execute(
            "SELECT id, applicant_code, full_name FROM applicants ORDER BY full_name ASC"
        )
        applicant_list = cursor.fetchall()

        cursor.execute(
            """
            SELECT l.*, a.full_name AS applicant_name, a.applicant_code,
                   p.default_probability, p.risk_category
            FROM loan_applications l
            JOIN applicants a ON l.applicant_id = a.id
            LEFT JOIN predictions p ON p.loan_application_id = l.id
            ORDER BY l.created_at DESC
            """
        )
        loan_rows = cursor.fetchall()
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()

    return render_template(
        "loan_application.html", applicants=applicant_list, loans=loan_rows
    )