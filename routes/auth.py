"""
routes/auth.py - Login and logout for all three roles.

How login works:
  1. The user picks a role (Student / Faculty / Admin) and types an ID + password.
  2. We look up the user in the matching table.
  3. check_password_hash() compares the typed password with the stored hash.
  4. On success we store user_id, role and name in the session (a signed cookie).
"""
from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash

from db import get_setting, query_one

auth_bp = Blueprint("auth", __name__)

# role -> (SQL to find the user, page to open after login)
ROLES = {
    "student": ("SELECT student_id AS id, name, password_hash FROM students WHERE roll_no = ?",
                "student.dashboard"),
    "faculty": ("SELECT faculty_id AS id, name, password_hash FROM faculty WHERE email = ?",
                "faculty.dashboard"),
    "admin":   ("SELECT admin_id AS id, name, password_hash FROM admin WHERE username = ?",
                "admin.dashboard"),
}


@auth_bp.route("/")
def index():
    """Home page: go to your dashboard if logged in, otherwise to login."""
    role = session.get("role")
    if role in ROLES:
        return redirect(url_for(ROLES[role][1]))
    return redirect(url_for("auth.login"))


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if session.get("role") in ROLES:
        return redirect(url_for("auth.index"))

    role = request.values.get("role", "student")
    if role not in ROLES:
        role = "student"
    identifier = ""

    if request.method == "POST":
        identifier = request.form.get("identifier", "").strip()
        password = request.form.get("password", "")

        if not identifier or not password:
            flash("Please enter both your ID and password.", "error")
        else:
            # Roll numbers are stored in upper case, emails in lower case
            lookup = identifier.upper() if role == "student" else identifier.lower()
            sql, home_page = ROLES[role]
            user = query_one(sql, (lookup,))

            if user and check_password_hash(user["password_hash"], password):
                session.clear()                 # start a fresh session
                session.permanent = True        # expires after PERMANENT_SESSION_LIFETIME
                session["user_id"] = user["id"]
                session["role"] = role
                session["name"] = user["name"]
                flash(f"Welcome back, {user['name']}!", "success")
                return redirect(url_for(home_page))

            # Same message for "user not found" and "wrong password" (safer)
            flash("Invalid ID or password. Please try again.", "error")

    # Small live numbers for the login page
    stats = query_one("""SELECT (SELECT COUNT(*) FROM feedback) AS responses,
                                (SELECT COUNT(*) FROM students) AS students,
                                (SELECT COUNT(*) FROM faculty)  AS faculty""")
    return render_template("auth/login.html", role=role, identifier=identifier, stats=stats,
                           window_open=get_setting("feedback_open") == "1")


@auth_bp.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))
