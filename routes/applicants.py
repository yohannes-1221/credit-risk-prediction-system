import uuid
from flask import flash, redirect, render_template, request, session, url_for
from db import get_db_connection
from . import applicants_bp


def _parse_int(value, default):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _parse_float(value, default):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


@applicants_bp.route("/applicants", methods=["GET", "POST"])
def manage_applicants():
    if not session.get("user_id"):
        flash("Please sign in to manage applicants.", "warning")
        return redirect(url_for("auth.login"))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        if request.method == "POST":
            code = (
                request.form.get("applicant_code", "").strip()
                or f"APP-{uuid.uuid4().hex[:8].upper()}"
            )
            full_name = request.form.get("full_name", "").strip()
            age = _parse_int(request.form.get("age"), 28)
            gender = request.form.get("gender", "Male").strip() or "Male"
            education = request.form.get("education", "Bachelor").strip() or "Bachelor"
            home_ownership = (
                request.form.get("home_ownership", "RENT").strip() or "RENT"
            )
            person_income = _parse_float(request.form.get("person_income"), 50000.0)
            employee_experience = _parse_int(
                request.form.get("employee_experience"), 2
            )
            credit_history = _parse_int(request.form.get("credit_history"), 3)
            credit_score = _parse_int(request.form.get("credit_score"), 680)
            previous_loan = request.form.get("previous_loan", "No").strip() or "No"

            if not full_name:
                flash("Applicant full name is required.", "danger")
                return redirect(url_for("applicants.manage_applicants"))

            if age < 18 or age > 100:
                flash("Age must be between 18 and 100.", "danger")
                return redirect(url_for("applicants.manage_applicants"))

            if person_income < 0:
                flash("Annual income cannot be negative.", "danger")
                return redirect(url_for("applicants.manage_applicants"))

            try:
                cursor.execute(
                    """
                    INSERT INTO applicants (
                        applicant_code, full_name, age, gender, education,
                        home_ownership, person_income, employee_experience,
                        credit_history, credit_score, previous_loan, created_by
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        code,
                        full_name,
                        age,
                        gender,
                        education,
                        home_ownership,
                        person_income,
                        employee_experience,
                        credit_history,
                        credit_score,
                        previous_loan,
                        session.get("user_id"),
                    ),
                )
                conn.commit()
                flash(f"Applicant '{full_name}' ({code}) registered successfully.", "success")
            except Exception as exc:
                conn.rollback()
                flash(f"Could not register applicant: {exc}", "danger")

            return redirect(url_for("applicants.manage_applicants"))

        cursor.execute("SELECT * FROM applicants ORDER BY created_at DESC")
        rows = cursor.fetchall()
    finally:
        cursor.close()
        conn.close()

    return render_template("applicants.html", applicants=rows)