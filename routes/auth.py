from flask import flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash
from db import get_db_connection
from . import auth_bp


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET" and session.get("user_id"):
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if not username or not password:
            flash("Please enter both username and password.", "warning")
            return render_template("login.html")

        user = None
        conn = None
        cursor = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute(
                """
                SELECT id, full_name, username, password_hash, role, is_active
                FROM users
                WHERE username = %s
                """,
                (username,),
            )
            user = cursor.fetchone()
        except Exception as exc:
            flash(f"Authentication service error: {exc}", "danger")
            return render_template("login.html")
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None:
                conn.close()

        if user and not user.get("is_active"):
            flash("This account is inactive. Please contact an administrator.", "warning")
            return render_template("login.html")

        valid_pw = False
        if user and user.get("is_active"):
            stored_hash = user.get("password_hash") or ""
            try:
                valid_pw = check_password_hash(stored_hash, password)
            except Exception:
                valid_pw = stored_hash == password

        if user and valid_pw:
            session.clear()
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["full_name"] = user["full_name"]
            session["role"] = user["role"]
            flash(f"Welcome back, {user['full_name']}!", "success")
            return redirect(url_for("dashboard"))

        flash("Invalid username or password.", "danger")

    return render_template("login.html")


@auth_bp.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))