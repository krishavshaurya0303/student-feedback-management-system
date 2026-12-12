"""
config.py - All settings of the application in one place.

Flask reads every UPPERCASE variable in this file (app.config.from_object).
The other constants (DEPARTMENTS, CRITERIA ...) are imported by our own code.
"""
import os
from datetime import timedelta

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Secret key is used by Flask to sign the session cookie.
# Change it (or set the environment variable) before any real use.
SECRET_KEY = os.environ.get("SFMS_SECRET_KEY", "change-this-secret-key-before-real-use")

# Location of the SQLite database file.
DATABASE = os.path.join(BASE_DIR, "instance", "feedback.db")

# A logged-in user is logged out automatically after 60 minutes.
PERMANENT_SESSION_LIFETIME = timedelta(minutes=60)
SESSION_COOKIE_HTTPONLY = True     # JavaScript cannot read the session cookie
SESSION_COOKIE_SAMESITE = "Lax"    # cookie is not sent with cross-site form posts

APP_NAME = "Pulse"
APP_TAGLINE = "Student Feedback Management System"

DEPARTMENTS = {
    "CSE": "Computer Science & Engineering",
    "ECE": "Electronics & Communication Engineering",
    "ME": "Mechanical Engineering",
    "CE": "Civil Engineering",
    "EEE": "Electrical & Electronics Engineering",
}

DESIGNATIONS = ["Professor", "Associate Professor", "Assistant Professor", "Lecturer"]

# The five rating criteria. "key" is also the column name in the feedback table.
CRITERIA = [
    {"key": "teaching", "label": "Teaching Effectiveness", "short": "Teaching",
     "hint": "How well are concepts explained and taught?"},
    {"key": "knowledge", "label": "Subject Knowledge", "short": "Knowledge",
     "hint": "How deep is the faculty member's command of the subject?"},
    {"key": "communication", "label": "Communication", "short": "Communication",
     "hint": "Clarity, audibility and how approachable they are for doubts."},
    {"key": "punctuality", "label": "Regularity & Punctuality", "short": "Punctuality",
     "hint": "Comes on time, takes classes regularly, completes the syllabus."},
    {"key": "overall", "label": "Overall Satisfaction", "short": "Overall",
     "hint": "Your overall experience with this subject and faculty."},
]
CRITERIA_KEYS = [c["key"] for c in CRITERIA]

# Text and emoji shown for each rating value on the feedback form.
RATING_SCALE = {
    1: ("Poor", "😞"),
    2: ("Fair", "😕"),
    3: ("Average", "😐"),
    4: ("Good", "🙂"),
    5: ("Excellent", "🤩"),
}

MAX_COMMENT_LENGTH = 500
