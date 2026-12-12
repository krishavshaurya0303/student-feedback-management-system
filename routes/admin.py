"""
routes/admin.py - Everything the administrator can do.

  Dashboard          /admin/dashboard
  Students  (CRUD)   /admin/students, /admin/students/add, /<id>/edit, /<id>/delete
  Faculty   (CRUD)   /admin/faculty ...
  Subjects  (CRUD)   /admin/subjects ...   (assigning faculty happens here)
  Reports            /admin/reports, /admin/reports/subject/<id>, /admin/reports/faculty/<id>
  Feedback explorer  /admin/feedback  (+ CSV export)
  Settings           /admin/settings  (current term, open/close feedback window)
"""
import csv
import io
import re
import sqlite3

from flask import Blueprint, Response, abort, flash, redirect, render_template, request, url_for
from werkzeug.security import generate_password_hash

from analytics import (SCORE_SQL, all_terms, comment_list, daily_counts, faculty_rows, insights,
                       subject_rows, summarise, word_cloud)
from config import CRITERIA, DEPARTMENTS, DESIGNATIONS
from db import execute, get_setting, query_all, query_one, set_setting
from helpers import login_required
from routes.faculty import faculty_report

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[a-z]{2,}$", re.IGNORECASE)


@admin_bp.before_request
@login_required("admin")
def require_admin():
    """Runs before EVERY admin route: only admins may continue."""
    return None


def selected_term():
    """Term chosen in the filter dropdown, or the current term."""
    return request.args.get("term") or get_setting("current_term")


# =================================================================== dashboard
@admin_bp.route("/dashboard")
def dashboard():
    term = get_setting("current_term")
    counts = query_one("""SELECT (SELECT COUNT(*) FROM students) AS students,
                                 (SELECT COUNT(*) FROM faculty)  AS faculty,
                                 (SELECT COUNT(*) FROM subjects) AS subjects""")

    # Expected responses = for every student, the number of assigned subjects of their semester
    expected = query_one("""
        SELECT COUNT(*) AS n FROM students st
        JOIN subjects s ON s.department = st.department AND s.semester = st.semester
        WHERE s.faculty_id IS NOT NULL""")["n"]

    summary = summarise("f.term = ?", (term,))
    rate = round(100 * summary["responses"] / expected) if expected else 0
    subjects = subject_rows(term)
    attention = sorted([s for s in subjects if s["score"] is not None and s["score"] < 3.3],
                       key=lambda s: s["score"])
    recent = query_all(f"""
        SELECT f.comment, f.sentiment_label, f.submitted_at, {SCORE_SQL} AS score,
               s.code, s.name AS subject_name
        FROM feedback f JOIN subjects s ON s.subject_id = f.subject_id
        WHERE f.term = ? ORDER BY f.submitted_at DESC LIMIT 7""", (term,))

    return render_template("admin/dashboard.html", counts=counts, summary=summary, rate=rate,
                           expected=expected, daily=daily_counts(term),
                           leaders=faculty_rows(term)[:5], attention=attention[:5], recent=recent,
                           insights=insights(summary, rate=rate))


# =================================================================== students
@admin_bp.route("/students")
def students():
    term = get_setting("current_term")
    rows = query_all("""
        SELECT st.*,
               (SELECT COUNT(*) FROM feedback f
                 WHERE f.student_id = st.student_id AND f.term = ?) AS given,
               (SELECT COUNT(*) FROM subjects s
                 WHERE s.department = st.department AND s.semester = st.semester
                   AND s.faculty_id IS NOT NULL) AS total
        FROM students st ORDER BY st.department, st.semester, st.roll_no""", (term,))
    return render_template("admin/students.html", rows=rows)


def read_student_form(editing):
    """Read + validate the student form. Returns (data, errors)."""
    f = request.form
    data = {
        "roll_no": f.get("roll_no", "").strip().upper(),
        "name": f.get("name", "").strip(),
        "email": f.get("email", "").strip().lower(),
        "department": f.get("department", ""),
        "semester": f.get("semester", ""),
        "password": f.get("password", ""),
    }
    errors = {}
    if not re.fullmatch(r"[A-Z0-9]{4,15}", data["roll_no"]):
        errors["roll_no"] = "Roll number must be 4-15 letters/digits, e.g. 25CSE019."
    if len(data["name"]) < 3:
        errors["name"] = "Please enter the full name."
    if not EMAIL_PATTERN.match(data["email"]):
        errors["email"] = "Please enter a valid email address."
    if data["department"] not in DEPARTMENTS:
        errors["department"] = "Please choose a department."
    if not data["semester"].isdigit() or not 1 <= int(data["semester"]) <= 8:
        errors["semester"] = "Semester must be between 1 and 8."
    if (not editing or data["password"]) and len(data["password"]) < 6:
        errors["password"] = "Password must be at least 6 characters."
    return data, errors


@admin_bp.route("/students/add", methods=["GET", "POST"])
def add_student():
    data, errors = {}, {}
    if request.method == "POST":
        data, errors = read_student_form(editing=False)
        if not errors:
            try:
                execute("""INSERT INTO students (roll_no, name, email, department, semester, password_hash)
                           VALUES (?, ?, ?, ?, ?, ?)""",
                        (data["roll_no"], data["name"], data["email"], data["department"],
                         int(data["semester"]), generate_password_hash(data["password"])))
                flash(f"Student {data['name']} added.", "success")
                return redirect(url_for("admin.students"))
            except sqlite3.IntegrityError:
                errors["roll_no"] = "This roll number or email is already registered."
    return render_template("admin/student_form.html", data=data, errors=errors, editing=False)


@admin_bp.route("/students/<int:student_id>/edit", methods=["GET", "POST"])
def edit_student(student_id):
    student = query_one("SELECT * FROM students WHERE student_id = ?", (student_id,))
    if student is None:
        abort(404)
    data, errors = dict(student), {}
    if request.method == "POST":
        data, errors = read_student_form(editing=True)
        if not errors:
            try:
                execute("""UPDATE students SET roll_no = ?, name = ?, email = ?, department = ?, semester = ?
                           WHERE student_id = ?""",
                        (data["roll_no"], data["name"], data["email"], data["department"],
                         int(data["semester"]), student_id))
                if data["password"]:     # only change the password if a new one was typed
                    execute("UPDATE students SET password_hash = ? WHERE student_id = ?",
                            (generate_password_hash(data["password"]), student_id))
                flash(f"Student {data['name']} updated.", "success")
                return redirect(url_for("admin.students"))
            except sqlite3.IntegrityError:
                errors["roll_no"] = "This roll number or email is already registered."
    return render_template("admin/student_form.html", data=data, errors=errors, editing=True,
                           student_id=student_id)


@admin_bp.route("/students/<int:student_id>/delete", methods=["POST"])
def delete_student(student_id):
    student = query_one("SELECT name FROM students WHERE student_id = ?", (student_id,))
    if student is None:
        abort(404)
    try:
        execute("DELETE FROM students WHERE student_id = ?", (student_id,))
        flash(f"Student {student['name']} deleted.", "success")
    except sqlite3.IntegrityError:
        # The foreign key from feedback blocks the delete -> reports stay correct
        flash(f"Cannot delete {student['name']}: they have submitted feedback, "
              "which is kept for the reports.", "error")
    return redirect(url_for("admin.students"))


# =================================================================== faculty
@admin_bp.route("/faculty")
def faculty():
    term = get_setting("current_term")
    rows = query_all(f"""
        SELECT fa.*,
               (SELECT COUNT(*) FROM subjects s WHERE s.faculty_id = fa.faculty_id) AS subjects,
               (SELECT COUNT(*) FROM feedback f WHERE f.faculty_id = fa.faculty_id AND f.term = ?) AS responses,
               (SELECT AVG({SCORE_SQL}) FROM feedback f WHERE f.faculty_id = fa.faculty_id AND f.term = ?) AS score
        FROM faculty fa ORDER BY fa.department, fa.name""", (term, term))
    return render_template("admin/faculty.html", rows=rows)


def read_faculty_form(editing):
    f = request.form
    data = {
        "name": f.get("name", "").strip(),
        "email": f.get("email", "").strip().lower(),
        "department": f.get("department", ""),
        "designation": f.get("designation", ""),
        "password": f.get("password", ""),
    }
    errors = {}
    if len(data["name"]) < 3:
        errors["name"] = "Please enter the full name."
    if not EMAIL_PATTERN.match(data["email"]):
        errors["email"] = "Please enter a valid email address."
    if data["department"] not in DEPARTMENTS:
        errors["department"] = "Please choose a department."
    if data["designation"] not in DESIGNATIONS:
        errors["designation"] = "Please choose a designation."
    if (not editing or data["password"]) and len(data["password"]) < 6:
        errors["password"] = "Password must be at least 6 characters."
    return data, errors


@admin_bp.route("/faculty/add", methods=["GET", "POST"])
def add_faculty():
    data, errors = {}, {}
    if request.method == "POST":
        data, errors = read_faculty_form(editing=False)
        if not errors:
            try:
                execute("""INSERT INTO faculty (name, email, department, designation, password_hash)
                           VALUES (?, ?, ?, ?, ?)""",
                        (data["name"], data["email"], data["department"], data["designation"],
                         generate_password_hash(data["password"])))
                flash(f"{data['name']} added to faculty.", "success")
                return redirect(url_for("admin.faculty"))
            except sqlite3.IntegrityError:
                errors["email"] = "This email is already registered."
    return render_template("admin/faculty_form.html", data=data, errors=errors, editing=False,
                           designations=DESIGNATIONS)


@admin_bp.route("/faculty/<int:faculty_id>/edit", methods=["GET", "POST"])
def edit_faculty(faculty_id):
    member = query_one("SELECT * FROM faculty WHERE faculty_id = ?", (faculty_id,))
    if member is None:
        abort(404)
    data, errors = dict(member), {}
    if request.method == "POST":
        data, errors = read_faculty_form(editing=True)
        if not errors:
            try:
                execute("""UPDATE faculty SET name = ?, email = ?, department = ?, designation = ?
                           WHERE faculty_id = ?""",
                        (data["name"], data["email"], data["department"], data["designation"], faculty_id))
                if data["password"]:
                    execute("UPDATE faculty SET password_hash = ? WHERE faculty_id = ?",
                            (generate_password_hash(data["password"]), faculty_id))
                flash(f"{data['name']} updated.", "success")
                return redirect(url_for("admin.faculty"))
            except sqlite3.IntegrityError:
                errors["email"] = "This email is already registered."
    return render_template("admin/faculty_form.html", data=data, errors=errors, editing=True,
                           faculty_id=faculty_id, designations=DESIGNATIONS)


@admin_bp.route("/faculty/<int:faculty_id>/delete", methods=["POST"])
def delete_faculty(faculty_id):
    member = query_one("SELECT name FROM faculty WHERE faculty_id = ?", (faculty_id,))
    if member is None:
        abort(404)
    try:
        # Their subjects become "unassigned" automatically (ON DELETE SET NULL)
        execute("DELETE FROM faculty WHERE faculty_id = ?", (faculty_id,))
        flash(f"{member['name']} deleted. Their subjects are now unassigned.", "success")
    except sqlite3.IntegrityError:
        flash(f"Cannot delete {member['name']}: feedback about them exists and is kept for reports.", "error")
    return redirect(url_for("admin.faculty"))


# =================================================================== subjects
@admin_bp.route("/subjects")
def subjects():
    term = get_setting("current_term")
    rows = query_all(f"""
        SELECT s.*, fa.name AS faculty_name,
               (SELECT COUNT(*) FROM feedback f WHERE f.subject_id = s.subject_id AND f.term = ?) AS responses,
               (SELECT AVG({SCORE_SQL}) FROM feedback f WHERE f.subject_id = s.subject_id AND f.term = ?) AS score
        FROM subjects s LEFT JOIN faculty fa ON fa.faculty_id = s.faculty_id
        ORDER BY s.department, s.semester, s.code""", (term, term))
    return render_template("admin/subjects.html", rows=rows)


def read_subject_form():
    f = request.form
    data = {
        "code": f.get("code", "").strip().upper(),
        "name": f.get("name", "").strip(),
        "department": f.get("department", ""),
        "semester": f.get("semester", ""),
        "faculty_id": f.get("faculty_id", ""),
    }
    errors = {}
    if not re.fullmatch(r"[A-Z0-9]{3,10}", data["code"]):
        errors["code"] = "Code must be 3-10 letters/digits, e.g. CS306."
    if len(data["name"]) < 3:
        errors["name"] = "Please enter the subject name."
    if data["department"] not in DEPARTMENTS:
        errors["department"] = "Please choose a department."
    if not data["semester"].isdigit() or not 1 <= int(data["semester"]) <= 8:
        errors["semester"] = "Semester must be between 1 and 8."
    if data["faculty_id"]:
        if not data["faculty_id"].isdigit() or not query_one(
                "SELECT 1 FROM faculty WHERE faculty_id = ?", (data["faculty_id"],)):
            errors["faculty_id"] = "Please choose a valid faculty member."
    return data, errors


def faculty_choices():
    return query_all("SELECT faculty_id, name, department FROM faculty ORDER BY department, name")


@admin_bp.route("/subjects/add", methods=["GET", "POST"])
def add_subject():
    data, errors = {}, {}
    if request.method == "POST":
        data, errors = read_subject_form()
        if not errors:
            try:
                execute("INSERT INTO subjects (code, name, department, semester, faculty_id) VALUES (?, ?, ?, ?, ?)",
                        (data["code"], data["name"], data["department"], int(data["semester"]),
                         int(data["faculty_id"]) if data["faculty_id"] else None))
                flash(f"Subject {data['code']} added.", "success")
                return redirect(url_for("admin.subjects"))
            except sqlite3.IntegrityError:
                errors["code"] = "This subject code already exists."
    return render_template("admin/subject_form.html", data=data, errors=errors, editing=False,
                           faculty_list=faculty_choices())


@admin_bp.route("/subjects/<int:subject_id>/edit", methods=["GET", "POST"])
def edit_subject(subject_id):
    subject = query_one("SELECT * FROM subjects WHERE subject_id = ?", (subject_id,))
    if subject is None:
        abort(404)
    data, errors = dict(subject), {}
    data["faculty_id"] = str(subject["faculty_id"] or "")
    data["semester"] = str(subject["semester"])
    if request.method == "POST":
        data, errors = read_subject_form()
        if not errors:
            try:
                execute("""UPDATE subjects SET code = ?, name = ?, department = ?, semester = ?, faculty_id = ?
                           WHERE subject_id = ?""",
                        (data["code"], data["name"], data["department"], int(data["semester"]),
                         int(data["faculty_id"]) if data["faculty_id"] else None, subject_id))
                flash(f"Subject {data['code']} updated.", "success")
                return redirect(url_for("admin.subjects"))
            except sqlite3.IntegrityError:
                errors["code"] = "This subject code already exists."
    return render_template("admin/subject_form.html", data=data, errors=errors, editing=True,
                           subject_id=subject_id, faculty_list=faculty_choices())


@admin_bp.route("/subjects/<int:subject_id>/delete", methods=["POST"])
def delete_subject(subject_id):
    subject = query_one("SELECT code FROM subjects WHERE subject_id = ?", (subject_id,))
    if subject is None:
        abort(404)
    try:
        execute("DELETE FROM subjects WHERE subject_id = ?", (subject_id,))
        flash(f"Subject {subject['code']} deleted.", "success")
    except sqlite3.IntegrityError:
        flash(f"Cannot delete {subject['code']}: it already has feedback, which is kept for reports.", "error")
    return redirect(url_for("admin.subjects"))


# =================================================================== reports
@admin_bp.route("/reports")
def reports():
    term = selected_term()
    department = request.args.get("department") or None
    if department not in DEPARTMENTS:
        department = None

    if department:
        summary = summarise("f.term = ? AND s.department = ?", (term, department))
    else:
        summary = summarise("f.term = ?", (term,))

    return render_template("admin/reports.html", term=term, terms=all_terms(), department=department,
                           summary=summary, subjects=subject_rows(term, department),
                           leaders=faculty_rows(term, department))


@admin_bp.route("/reports/subject/<int:subject_id>")
def subject_report(subject_id):
    term = selected_term()
    subject = query_one("""SELECT s.*, fa.name AS faculty_name FROM subjects s
                           LEFT JOIN faculty fa ON fa.faculty_id = s.faculty_id
                           WHERE s.subject_id = ?""", (subject_id,))
    if subject is None:
        abort(404)

    summary = summarise("f.subject_id = ? AND f.term = ?", (subject_id, term))
    department = summarise("s.department = ? AND f.term = ?", (subject["department"], term))
    enrolled = query_one("SELECT COUNT(*) AS n FROM students WHERE department = ? AND semester = ?",
                         (subject["department"], subject["semester"]))["n"]
    rate = round(100 * summary["responses"] / enrolled) if enrolled else 0
    comments = comment_list("f.subject_id = ? AND f.term = ?", (subject_id, term))

    return render_template("admin/subject_report.html", subject=subject, term=term, terms=all_terms(),
                           summary=summary, department=department, enrolled=enrolled, rate=rate,
                           comments=comments, words=word_cloud(comments),
                           insights=insights(summary, compare=department,
                                             compare_name=f"the {subject['department']} department",
                                             rate=rate))


@admin_bp.route("/reports/faculty/<int:faculty_id>")
def faculty_detail(faculty_id):
    member = query_one("SELECT * FROM faculty WHERE faculty_id = ?", (faculty_id,))
    if member is None:
        abort(404)
    return render_template("admin/faculty_report.html", **faculty_report(member, selected_term()))


# =================================================================== feedback explorer
def feedback_filters():
    """Build the WHERE clause from the filter form. Values go into params (safe)."""
    args = request.args
    clauses, params = ["f.term = ?"], [selected_term()]
    if args.get("department") in DEPARTMENTS:
        clauses.append("s.department = ?")
        params.append(args["department"])
    if args.get("subject_id", "").isdigit():
        clauses.append("f.subject_id = ?")
        params.append(int(args["subject_id"]))
    if args.get("faculty_id", "").isdigit():
        clauses.append("f.faculty_id = ?")
        params.append(int(args["faculty_id"]))
    if args.get("sentiment") in ("Positive", "Neutral", "Negative"):
        clauses.append("f.sentiment_label = ?")
        params.append(args["sentiment"])
    if args.get("min_score", "") in ("1", "2", "3", "4"):
        clauses.append(f"{SCORE_SQL} >= ?")
        params.append(int(args["min_score"]))
    if args.get("max_score", "") in ("2", "3", "4", "5"):
        clauses.append(f"{SCORE_SQL} <= ?")
        params.append(int(args["max_score"]))
    if args.get("comments_only") == "1":
        clauses.append("f.comment IS NOT NULL")
    return " AND ".join(clauses), params


FEEDBACK_SELECT = f"""
    SELECT f.feedback_id, f.term, f.teaching, f.knowledge, f.communication, f.punctuality,
           f.overall, f.comment, f.sentiment_label, f.sentiment_score, f.submitted_at,
           {SCORE_SQL} AS score, s.code, s.name AS subject_name, s.department, s.semester,
           fa.name AS faculty_name
    FROM feedback f
    JOIN subjects s ON s.subject_id = f.subject_id
    JOIN faculty fa ON fa.faculty_id = f.faculty_id"""


@admin_bp.route("/feedback")
def feedback_list():
    where, params = feedback_filters()
    rows = query_all(f"{FEEDBACK_SELECT} WHERE {where} ORDER BY f.submitted_at DESC LIMIT 300", params)
    total = query_one(f"SELECT COUNT(*) AS n FROM feedback f JOIN subjects s ON s.subject_id = f.subject_id "
                      f"WHERE {where}", params)["n"]
    return render_template("admin/feedback.html", rows=rows, total=total, term=selected_term(),
                           terms=all_terms(), args=request.args,
                           subject_list=query_all("SELECT subject_id, code, name FROM subjects ORDER BY code"),
                           faculty_list=faculty_choices())


@admin_bp.route("/feedback/export.csv")
def export_csv():
    """Download the filtered feedback as a CSV file (opens in Excel)."""
    where, params = feedback_filters()
    rows = query_all(f"{FEEDBACK_SELECT} WHERE {where} ORDER BY s.code, f.submitted_at", params)

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Feedback ID", "Term", "Subject Code", "Subject", "Department", "Semester", "Faculty"]
                    + [c["label"] for c in CRITERIA]
                    + ["Average", "Comment", "Sentiment", "Submitted At"])
    for r in rows:
        writer.writerow([r["feedback_id"], r["term"], r["code"], r["subject_name"], r["department"],
                         r["semester"], r["faculty_name"], r["teaching"], r["knowledge"],
                         r["communication"], r["punctuality"], r["overall"], f"{r['score']:.2f}",
                         r["comment"] or "", r["sentiment_label"] or "", r["submitted_at"]])

    filename = "feedback_" + selected_term().replace(" ", "_") + ".csv"
    return Response(output.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": f"attachment; filename={filename}"})


# =================================================================== settings
@admin_bp.route("/settings", methods=["GET", "POST"])
def settings():
    errors = {}
    if request.method == "POST":
        term = request.form.get("current_term", "").strip().upper()
        institute = request.form.get("institute_name", "").strip()
        if not re.fullmatch(r"\d{4}-\d{2} (ODD|EVEN)", term):
            errors["current_term"] = "Use the format YYYY-YY ODD or YYYY-YY EVEN, e.g. 2026-27 ODD."
        if len(institute) < 3:
            errors["institute_name"] = "Please enter the institute name."
        if not errors:
            old_term = get_setting("current_term")
            set_setting("current_term", term)
            set_setting("institute_name", institute)
            set_setting("feedback_open", "1" if request.form.get("feedback_open") else "0")
            if term != old_term:
                flash(f"New term {term} started. Students can now give fresh feedback; "
                      f"{old_term} results stay available in Reports.", "success")
            else:
                flash("Settings saved.", "success")
            return redirect(url_for("admin.settings"))
    return render_template("admin/settings.html", errors=errors)


@admin_bp.route("/settings/toggle-window", methods=["POST"])
def toggle_window():
    is_open = get_setting("feedback_open") == "1"
    set_setting("feedback_open", "0" if is_open else "1")
    flash("Feedback window is now " + ("CLOSED." if is_open else "OPEN."), "success" if not is_open else "info")
    next_page = request.form.get("next", "")
    if not next_page.startswith("/admin/"):          # only redirect inside our own admin pages
        next_page = url_for("admin.dashboard")
    return redirect(next_page)
