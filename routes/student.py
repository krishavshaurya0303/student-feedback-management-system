"""
routes/student.py - Pages for students.

  /student/dashboard              list of my subjects + progress
  /student/feedback/<subject_id>  feedback form (GET shows it, POST saves it)
  /student/history                feedback I have already submitted
  /student/api/sentiment          JSON endpoint used by JavaScript for the live mood meter
"""
import sqlite3

from flask import Blueprint, flash, jsonify, redirect, render_template, request, session, url_for

from analytics import SCORE_SQL
from config import CRITERIA, MAX_COMMENT_LENGTH
from db import execute, get_setting, query_all, query_one
from helpers import login_required
from sentiment import analyse

student_bp = Blueprint("student", __name__, url_prefix="/student")


def current_student():
    """The logged-in student's row from the database."""
    return query_one("SELECT * FROM students WHERE student_id = ?", (session["user_id"],))


def my_subjects(student, term):
    """
    Subjects of the student's department + semester.
    LEFT JOIN with feedback tells us whether feedback was already given this term
    (feedback_id is NULL when it was not).
    """
    return query_all(f"""
        SELECT s.subject_id, s.code, s.name, s.faculty_id,
               fa.name AS faculty_name, fa.designation AS faculty_designation,
               f.feedback_id, f.submitted_at, {SCORE_SQL} AS my_score
        FROM subjects s
        LEFT JOIN faculty fa ON fa.faculty_id = s.faculty_id
        LEFT JOIN feedback f ON f.subject_id = s.subject_id
                            AND f.student_id = ? AND f.term = ?
        WHERE s.department = ? AND s.semester = ?
        ORDER BY s.code""",
        (student["student_id"], term, student["department"], student["semester"]))


@student_bp.route("/dashboard")
@login_required("student")
def dashboard():
    student = current_student()
    if student is None:                      # account deleted while logged in
        session.clear()
        return redirect(url_for("auth.login"))

    term = get_setting("current_term")
    subjects = my_subjects(student, term)
    available = [s for s in subjects if s["faculty_id"] is not None]
    done = sum(1 for s in available if s["feedback_id"] is not None)

    return render_template("student/dashboard.html", student=student, subjects=subjects,
                           done=done, total=len(available),
                           celebrate=request.args.get("celebrate") == "1")


@student_bp.route("/feedback/<int:subject_id>", methods=["GET", "POST"])
@login_required("student")
def give_feedback(subject_id):
    student = current_student()
    term = get_setting("current_term")

    subject = query_one("""
        SELECT s.*, fa.name AS faculty_name, fa.designation AS faculty_designation
        FROM subjects s LEFT JOIN faculty fa ON fa.faculty_id = s.faculty_id
        WHERE s.subject_id = ?""", (subject_id,))

    # ---- checks before showing or saving the form ----
    if subject is None or (subject["department"], subject["semester"]) != (student["department"], student["semester"]):
        flash("That subject is not part of your semester.", "error")
        return redirect(url_for("student.dashboard"))
    if get_setting("feedback_open") != "1":
        flash("The feedback window is currently closed by the administrator.", "warning")
        return redirect(url_for("student.dashboard"))
    if subject["faculty_id"] is None:
        flash("A faculty member has not been assigned to this subject yet.", "warning")
        return redirect(url_for("student.dashboard"))
    already = query_one("SELECT feedback_id FROM feedback WHERE student_id = ? AND subject_id = ? AND term = ?",
                        (student["student_id"], subject_id, term))
    if already:
        flash(f"You have already submitted feedback for {subject['name']} this term.", "warning")
        return redirect(url_for("student.dashboard"))

    errors = {}
    if request.method == "POST":
        # ---- server-side validation (never trust the browser) ----
        ratings = {}
        for criterion in CRITERIA:
            raw = request.form.get(criterion["key"], "")
            if raw.isdigit() and 1 <= int(raw) <= 5:
                ratings[criterion["key"]] = int(raw)
            else:
                errors[criterion["key"]] = f"Please rate {criterion['label']} from 1 to 5."

        comment = request.form.get("comment", "").strip()
        if len(comment) > MAX_COMMENT_LENGTH:
            errors["comment"] = f"Comment must be at most {MAX_COMMENT_LENGTH} characters."

        if not errors:
            mood = analyse(comment) if comment else None
            try:
                execute("""
                    INSERT INTO feedback (student_id, subject_id, faculty_id, term,
                        teaching, knowledge, communication, punctuality, overall,
                        comment, sentiment_score, sentiment_label)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (student["student_id"], subject_id, subject["faculty_id"], term,
                     ratings["teaching"], ratings["knowledge"], ratings["communication"],
                     ratings["punctuality"], ratings["overall"],
                     comment or None, mood["score"] if mood else None, mood["label"] if mood else None))
            except sqlite3.IntegrityError:
                # The UNIQUE(student_id, subject_id, term) rule stopped a duplicate
                flash("Feedback for this subject was already recorded.", "warning")
                return redirect(url_for("student.dashboard"))

            flash(f"Thank you! Your feedback for {subject['name']} has been recorded.", "success")
            return redirect(url_for("student.dashboard", celebrate=1))

        flash("Please fix the highlighted fields.", "error")

    return render_template("student/feedback_form.html", subject=subject, errors=errors,
                           form=request.form, max_comment=MAX_COMMENT_LENGTH)


@student_bp.route("/history")
@login_required("student")
def history():
    rows = query_all(f"""
        SELECT f.*, {SCORE_SQL} AS score, s.code, s.name AS subject_name, fa.name AS faculty_name
        FROM feedback f
        JOIN subjects s ON s.subject_id = f.subject_id
        JOIN faculty fa ON fa.faculty_id = f.faculty_id
        WHERE f.student_id = ?
        ORDER BY f.submitted_at DESC""", (session["user_id"],))
    return render_template("student/history.html", rows=rows)


@student_bp.route("/api/sentiment", methods=["POST"])
@login_required("student")
def api_sentiment():
    """
    Called by JavaScript (fetch) while the student types a comment.
    Receives JSON {"text": "..."} and returns JSON {"score": .., "label": ..}.
    """
    data = request.get_json(silent=True) or {}
    text = str(data.get("text", ""))[:MAX_COMMENT_LENGTH]
    return jsonify(analyse(text))
