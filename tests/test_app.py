"""
tests/test_app.py - Automated tests for the Student Feedback Management System.

Run from the project folder:
    python -m unittest discover -s tests -v

Every test gets a brand-new temporary copy of the sample database, so the
tests never touch your real instance/feedback.db.
"""
import os
import re
import sqlite3
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app                      # noqa: E402
from init_db import init_database        # noqa: E402
from sentiment import analyse            # noqa: E402

CURRENT = "2026-27 ODD"
RATINGS = {"teaching": "4", "knowledge": "5", "communication": "4", "punctuality": "3", "overall": "4"}


class BaseTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmp.name, "test.db")
        init_database(self.db_path)
        app.config.update(TESTING=True, DATABASE=self.db_path)
        self.client = app.test_client()

    def tearDown(self):
        self.tmp.cleanup()

    # ---- helpers ----
    def token(self, url="/login"):
        html = self.client.get(url).get_data(as_text=True)
        return re.search(r'name="csrf_token" value="([^"]+)"', html).group(1)

    def login(self, role, identifier, password):
        self.client.get("/logout")
        return self.client.post("/login", data={"csrf_token": self.token(), "role": role,
                                                "identifier": identifier, "password": password})

    def login_student(self):
        return self.login("student", "25CSE001", "student123")

    def login_admin(self):
        return self.login("admin", "admin", "admin123")

    def post(self, url, data, token_url):
        data = dict(data, csrf_token=self.token(token_url))
        return self.client.post(url, data=data)

    def db(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def subject_id(self, code):
        return self.db().execute("SELECT subject_id FROM subjects WHERE code = ?", (code,)).fetchone()[0]


class AuthTests(BaseTest):
    def test_login_page_loads(self):
        self.assertEqual(self.client.get("/login").status_code, 200)

    def test_valid_logins_for_all_roles(self):
        for role, ident, pw, page in [("student", "25CSE001", "student123", "/student/dashboard"),
                                      ("faculty", "meera.iyer@college.edu", "faculty123", "/faculty/dashboard"),
                                      ("admin", "admin", "admin123", "/admin/dashboard")]:
            response = self.login(role, ident, pw)
            self.assertEqual(response.status_code, 302)
            self.assertTrue(response.headers["Location"].endswith(page))

    def test_roll_number_is_case_insensitive(self):
        response = self.login("student", "25cse001", "student123")
        self.assertTrue(response.headers["Location"].endswith("/student/dashboard"))

    def test_wrong_password_is_rejected(self):
        response = self.login("student", "25CSE001", "wrong-password")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Invalid ID or password", response.get_data(as_text=True))

    def test_pages_need_login(self):
        for url in ["/student/dashboard", "/faculty/dashboard", "/admin/dashboard", "/admin/students"]:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 302)
            self.assertIn("/login", response.headers["Location"])

    def test_student_cannot_open_admin_pages(self):
        self.login_student()
        self.assertEqual(self.client.get("/admin/dashboard").status_code, 403)
        self.assertEqual(self.client.get("/faculty/dashboard").status_code, 403)

    def test_logout_clears_session(self):
        self.login_student()
        self.client.get("/logout")
        self.assertEqual(self.client.get("/student/dashboard").status_code, 302)

    def test_post_without_csrf_token_is_rejected(self):
        response = self.client.post("/login", data={"role": "admin", "identifier": "admin", "password": "admin123"})
        self.assertEqual(response.status_code, 400)


class StudentFeedbackTests(BaseTest):
    def test_dashboard_shows_progress(self):
        self.login_student()
        html = self.client.get("/student/dashboard").get_data(as_text=True)
        self.assertIn("2/5", html)            # demo student has 2 of 5 done

    def test_submit_feedback_successfully(self):
        self.login_student()
        sid = self.subject_id("CS303")
        url = f"/student/feedback/{sid}"
        response = self.post(url, dict(RATINGS, comment="Very clear and helpful classes"), url)
        self.assertEqual(response.status_code, 302)
        row = self.db().execute("SELECT * FROM feedback f JOIN students s ON s.student_id = f.student_id "
                                "WHERE s.roll_no = '25CSE001' AND f.subject_id = ? AND f.term = ?", (sid, CURRENT)).fetchone()
        self.assertIsNotNone(row)
        self.assertEqual(row["knowledge"], 5)
        self.assertEqual(row["sentiment_label"], "Positive")

    def test_duplicate_feedback_is_blocked(self):
        self.login_student()
        sid = self.subject_id("CS301")         # already submitted in sample data
        response = self.client.get(f"/student/feedback/{sid}", follow_redirects=True)
        self.assertIn("already submitted", response.get_data(as_text=True))

    def test_database_unique_rule_blocks_duplicates(self):
        conn = self.db()
        row = conn.execute("SELECT student_id, subject_id, faculty_id, term FROM feedback LIMIT 1").fetchone()
        with self.assertRaises(sqlite3.IntegrityError):
            conn.execute("INSERT INTO feedback (student_id, subject_id, faculty_id, term, teaching, knowledge, "
                         "communication, punctuality, overall) VALUES (?, ?, ?, ?, 3, 3, 3, 3, 3)", tuple(row))

    def test_rating_outside_1_to_5_is_rejected(self):
        self.login_student()
        sid = self.subject_id("CS303")
        url = f"/student/feedback/{sid}"
        response = self.post(url, dict(RATINGS, teaching="9"), url)
        self.assertEqual(response.status_code, 200)
        self.assertIn("Please rate Teaching Effectiveness", response.get_data(as_text=True))

    def test_missing_rating_is_rejected(self):
        self.login_student()
        sid = self.subject_id("CS303")
        url = f"/student/feedback/{sid}"
        data = dict(RATINGS)
        del data["overall"]
        self.assertEqual(self.post(url, data, url).status_code, 200)
        count = self.db().execute("SELECT COUNT(*) FROM feedback WHERE subject_id = ? AND student_id = 1 "
                                  "AND term = ?", (sid, CURRENT)).fetchone()[0]
        self.assertEqual(count, 0)

    def test_comment_longer_than_500_is_rejected(self):
        self.login_student()
        sid = self.subject_id("CS303")
        url = f"/student/feedback/{sid}"
        response = self.post(url, dict(RATINGS, comment="x" * 501), url)
        self.assertIn("at most 500", response.get_data(as_text=True))

    def test_cannot_give_feedback_for_other_semester(self):
        self.login_student()
        sid = self.subject_id("CS501")         # semester 5 subject, student is in semester 3
        response = self.client.get(f"/student/feedback/{sid}", follow_redirects=True)
        self.assertIn("not part of your semester", response.get_data(as_text=True))

    def test_closed_window_blocks_feedback(self):
        conn = self.db()
        conn.execute("UPDATE settings SET value = '0' WHERE key = 'feedback_open'")
        conn.commit()
        self.login_student()
        response = self.client.get(f"/student/feedback/{self.subject_id('CS303')}", follow_redirects=True)
        self.assertIn("window is currently closed", response.get_data(as_text=True))

    def test_live_sentiment_api(self):
        self.login_student()
        token = self.token(f"/student/feedback/{self.subject_id('CS303')}")
        response = self.client.post("/student/api/sentiment", json={"text": "boring and confusing"},
                                    headers={"X-CSRF-Token": token})
        self.assertEqual(response.get_json()["label"], "Negative")

    def test_history_lists_own_feedback(self):
        self.login_student()
        html = self.client.get("/student/history").get_data(as_text=True)
        self.assertIn("Data Structures", html)


class AdminTests(BaseTest):
    STUDENT = {"roll_no": "25CSE099", "name": "Test Student", "email": "test@student.college.edu",
               "department": "CSE", "semester": "3", "password": "secret1"}

    def test_all_admin_pages_load(self):
        self.login_admin()
        for url in ["/admin/dashboard", "/admin/students", "/admin/faculty", "/admin/subjects",
                    "/admin/reports", "/admin/reports/subject/1", "/admin/reports/faculty/1",
                    "/admin/feedback", "/admin/settings", "/admin/students/add"]:
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_add_student_and_password_is_hashed(self):
        self.login_admin()
        response = self.post("/admin/students/add", self.STUDENT, "/admin/students/add")
        self.assertEqual(response.status_code, 302)
        row = self.db().execute("SELECT * FROM students WHERE roll_no = '25CSE099'").fetchone()
        self.assertIsNotNone(row)
        self.assertNotEqual(row["password_hash"], "secret1")
        self.assertTrue(row["password_hash"].startswith(("scrypt:", "pbkdf2:")))

    def test_add_student_validation(self):
        self.login_admin()
        bad = dict(self.STUDENT, email="not-an-email", semester="11")
        html = self.post("/admin/students/add", bad, "/admin/students/add").get_data(as_text=True)
        self.assertIn("valid email", html)
        self.assertIn("between 1 and 8", html)

    def test_duplicate_roll_number_rejected(self):
        self.login_admin()
        dup = dict(self.STUDENT, roll_no="25CSE001")
        html = self.post("/admin/students/add", dup, "/admin/students/add").get_data(as_text=True)
        self.assertIn("already registered", html)

    def test_edit_student(self):
        self.login_admin()
        url = "/admin/students/1/edit"
        data = dict(self.STUDENT, roll_no="25CSE001", name="Aarav S. Sharma", password="")
        self.assertEqual(self.post(url, data, url).status_code, 302)
        self.assertEqual(self.db().execute("SELECT name FROM students WHERE student_id = 1").fetchone()[0],
                         "Aarav S. Sharma")

    def test_delete_student_with_feedback_is_blocked(self):
        self.login_admin()
        response = self.post("/admin/students/1/delete", {}, "/admin/students")
        self.assertEqual(response.status_code, 302)
        self.assertIsNotNone(self.db().execute("SELECT 1 FROM students WHERE student_id = 1").fetchone())

    def test_delete_new_student_works(self):
        self.login_admin()
        self.post("/admin/students/add", self.STUDENT, "/admin/students/add")
        new_id = self.db().execute("SELECT student_id FROM students WHERE roll_no = '25CSE099'").fetchone()[0]
        self.post(f"/admin/students/{new_id}/delete", {}, "/admin/students")
        self.assertIsNone(self.db().execute("SELECT 1 FROM students WHERE student_id = ?", (new_id,)).fetchone())

    def test_add_faculty_and_assign_to_subject(self):
        self.login_admin()
        self.post("/admin/faculty/add", {"name": "Dr. New Person", "email": "new.person@college.edu",
                                         "department": "CSE", "designation": "Professor",
                                         "password": "secret1"}, "/admin/faculty/add")
        fid = self.db().execute("SELECT faculty_id FROM faculty WHERE email = 'new.person@college.edu'").fetchone()[0]
        sid = self.subject_id("CS506")
        url = f"/admin/subjects/{sid}/edit"
        self.post(url, {"code": "CS506", "name": "Cloud Computing", "department": "CSE",
                        "semester": "5", "faculty_id": str(fid)}, url)
        self.assertEqual(self.db().execute("SELECT faculty_id FROM subjects WHERE subject_id = ?",
                                           (sid,)).fetchone()[0], fid)

    def test_deleting_faculty_without_feedback_unassigns_subjects(self):
        self.login_admin()
        conn = self.db()
        neha = conn.execute("SELECT faculty_id FROM faculty WHERE email = 'neha.gupta@college.edu'").fetchone()[0]
        conn.execute("UPDATE subjects SET faculty_id = ? WHERE code = 'CS506'", (neha,))
        conn.commit()
        self.post(f"/admin/faculty/{neha}/delete", {}, "/admin/faculty")
        self.assertIsNone(self.db().execute("SELECT faculty_id FROM subjects WHERE code = 'CS506'").fetchone()[0])

    def test_add_subject_duplicate_code_rejected(self):
        self.login_admin()
        html = self.post("/admin/subjects/add", {"code": "CS301", "name": "Copy", "department": "CSE",
                                                 "semester": "3", "faculty_id": ""},
                         "/admin/subjects/add").get_data(as_text=True)
        self.assertIn("already exists", html)

    def test_csv_export(self):
        self.login_admin()
        response = self.client.get("/admin/feedback/export.csv")
        self.assertEqual(response.mimetype, "text/csv")
        self.assertIn("Teaching Effectiveness", response.get_data(as_text=True).splitlines()[0])

    def test_change_term_starts_fresh_round(self):
        self.login_admin()
        self.post("/admin/settings", {"current_term": "2026-27 EVEN", "institute_name": "Test Institute",
                                      "feedback_open": "1"}, "/admin/settings")
        self.login_student()
        html = self.client.get("/student/dashboard").get_data(as_text=True)
        self.assertIn("0/5", html)               # nothing submitted in the new term

    def test_invalid_term_format_rejected(self):
        self.login_admin()
        html = self.post("/admin/settings", {"current_term": "next year", "institute_name": "X Institute"},
                         "/admin/settings").get_data(as_text=True)
        self.assertIn("YYYY-YY ODD", html)


class FacultyTests(BaseTest):
    def test_faculty_sees_own_report_without_student_names(self):
        self.login("faculty", "meera.iyer@college.edu", "faculty123")
        html = self.client.get("/faculty/dashboard").get_data(as_text=True)
        self.assertIn("Dr. Meera Iyer", html)
        self.assertNotIn("Aarav Sharma", html)   # anonymity: no student names


class SentimentTests(unittest.TestCase):
    def test_positive(self):
        self.assertEqual(analyse("Excellent and very helpful teacher")["label"], "Positive")

    def test_negative(self):
        self.assertEqual(analyse("Boring lectures, always late")["label"], "Negative")

    def test_negation(self):
        self.assertEqual(analyse("not good at all")["label"], "Negative")
        self.assertEqual(analyse("never late, always punctual")["label"], "Positive")

    def test_neutral(self):
        self.assertEqual(analyse("Please share the notes")["label"], "Neutral")


if __name__ == "__main__":
    unittest.main()
