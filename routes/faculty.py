"""
routes/faculty.py - A faculty member can see the (anonymous) feedback about themselves.
"""
from flask import Blueprint, redirect, render_template, request, session, url_for

from analytics import (SCORE_SQL, all_terms, comment_list, insights, previous_term,
                       summarise, word_cloud)
from db import get_setting, query_all, query_one
from helpers import login_required

faculty_bp = Blueprint("faculty", __name__, url_prefix="/faculty")


def faculty_report(faculty, term):
    """
    Everything needed to show one faculty member's report.
    Shared by the faculty dashboard and the admin's faculty report page.
    """
    fid = faculty["faculty_id"]
    summary = summarise("f.faculty_id = ? AND f.term = ?", (fid, term))

    # Average of the whole department, to compare with
    department = summarise(
        "f.term = ? AND f.faculty_id IN (SELECT faculty_id FROM faculty WHERE department = ?)",
        (term, faculty["department"]))

    old_term = previous_term(term)
    previous = summarise("f.faculty_id = ? AND f.term = ?", (fid, old_term)) if old_term else None

    # Per-subject results (subjects currently assigned, or taught in that term)
    subjects = query_all(f"""
        SELECT s.subject_id, s.code, s.name, s.department, s.semester,
               (SELECT COUNT(*) FROM students st
                 WHERE st.department = s.department AND st.semester = s.semester) AS enrolled,
               COUNT(f.feedback_id) AS responses, AVG({SCORE_SQL}) AS score
        FROM subjects s
        LEFT JOIN feedback f ON f.subject_id = s.subject_id AND f.term = ? AND f.faculty_id = ?
        WHERE s.faculty_id = ?
           OR s.subject_id IN (SELECT subject_id FROM feedback WHERE faculty_id = ? AND term = ?)
        GROUP BY s.subject_id ORDER BY s.code""", (term, fid, fid, fid, term))

    comments = comment_list("f.faculty_id = ? AND f.term = ?", (fid, term))
    return {
        "faculty": faculty,
        "term": term,
        "terms": all_terms(),
        "summary": summary,
        "department": department,
        "previous": previous,
        "previous_term": old_term,
        "subjects": subjects,
        "comments": comments,
        "words": word_cloud(comments),
        "insights": insights(summary, compare=department,
                             compare_name=f"the {faculty['department']} department", previous=previous),
    }


@faculty_bp.route("/dashboard")
@login_required("faculty")
def dashboard():
    faculty = query_one("SELECT * FROM faculty WHERE faculty_id = ?", (session["user_id"],))
    if faculty is None:
        session.clear()
        return redirect(url_for("auth.login"))
    term = request.args.get("term") or get_setting("current_term")
    return render_template("faculty/dashboard.html", **faculty_report(faculty, term))
