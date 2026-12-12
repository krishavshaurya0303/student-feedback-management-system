"""
init_db.py - Creates the database and fills it with realistic sample data.

Run:  python init_db.py
WARNING: this deletes the existing database and creates a fresh one.

The sample feedback is generated with Python's random module, using a fixed
seed (42) so that every run produces exactly the same data.
"""
import os
import random
import sqlite3
from datetime import datetime, timedelta

from werkzeug.security import generate_password_hash

import config
from sentiment import analyse

CURRENT_TERM = "2026-27 ODD"
PREVIOUS_TERM = "2025-26 EVEN"

# ---------------------------------------------------------------- faculty
# profile = average rating this faculty member usually gets, plus small
# per-criterion adjustments (weak / strong areas). "trend" = how much they
# improved since the previous term (used only to generate old feedback).
FACULTY = [
    # name, email, department, designation, base, {criterion: offset}, trend
    ("Dr. Meera Iyer", "meera.iyer@college.edu", "CSE", "Professor", 4.6, {"knowledge": 0.3}, 0.2),
    ("Prof. Rahul Verma", "rahul.verma@college.edu", "CSE", "Associate Professor", 4.1, {"punctuality": -0.4}, 0.3),
    ("Dr. Anita Desai", "anita.desai@college.edu", "CSE", "Professor", 3.9, {"communication": 0.4}, -0.2),
    ("Mr. Vikram Rao", "vikram.rao@college.edu", "CSE", "Assistant Professor", 2.8, {"punctuality": -0.8, "knowledge": 0.6}, -0.3),
    ("Dr. Priya Nair", "priya.nair@college.edu", "CSE", "Associate Professor", 4.4, {"communication": 0.3}, 0.5),
    ("Mr. Arjun Mehta", "arjun.mehta@college.edu", "CSE", "Assistant Professor", 3.6, {"punctuality": 0.6, "communication": -0.5}, 0.1),
    ("Dr. Neha Gupta", "neha.gupta@college.edu", "CSE", "Assistant Professor", 4.0, {}, 0.0),
    ("Dr. Kavita Joshi", "kavita.joshi@college.edu", "ECE", "Professor", 4.2, {"teaching": 0.3}, 0.1),
    ("Mr. Suresh Pillai", "suresh.pillai@college.edu", "ECE", "Assistant Professor", 3.0, {"communication": -0.6}, 0.4),
    ("Dr. Sanjay Kulkarni", "sanjay.kulkarni@college.edu", "ECE", "Associate Professor", 3.4, {"teaching": -0.3}, -0.1),
]

# ---------------------------------------------------------------- subjects
# code, name, department, semester, faculty email (None = not assigned yet)
SUBJECTS = [
    ("CS301", "Data Structures", "CSE", 3, "meera.iyer@college.edu"),
    ("CS302", "Object Oriented Programming with Java", "CSE", 3, "rahul.verma@college.edu"),
    ("CS303", "Digital Logic Design", "CSE", 3, "sanjay.kulkarni@college.edu"),
    ("CS304", "Discrete Mathematics", "CSE", 3, "anita.desai@college.edu"),
    ("CS305", "Computer Organization", "CSE", 3, "vikram.rao@college.edu"),
    ("CS501", "Operating Systems", "CSE", 5, "meera.iyer@college.edu"),
    ("CS502", "Database Management Systems", "CSE", 5, "priya.nair@college.edu"),
    ("CS503", "Computer Networks", "CSE", 5, "arjun.mehta@college.edu"),
    ("CS504", "Theory of Computation", "CSE", 5, "anita.desai@college.edu"),
    ("CS505", "Software Engineering", "CSE", 5, "rahul.verma@college.edu"),
    ("CS506", "Professional Elective: Cloud Computing", "CSE", 5, None),
    ("EC301", "Signals and Systems", "ECE", 3, "kavita.joshi@college.edu"),
    ("EC302", "Analog Electronics", "ECE", 3, "suresh.pillai@college.edu"),
    ("EC303", "Network Theory", "ECE", 3, "kavita.joshi@college.edu"),
    ("EC304", "Digital Electronics", "ECE", 3, "sanjay.kulkarni@college.edu"),
]

FIRST_NAMES = [
    "Aarav", "Diya", "Vihaan", "Ananya", "Arjun", "Ishita", "Kabir", "Saanvi", "Reyansh",
    "Myra", "Aditya", "Kiara", "Rohan", "Aditi", "Krish", "Meera", "Dev", "Riya", "Yash",
    "Tara", "Om", "Nisha", "Aryan", "Pooja", "Siddharth", "Sneha", "Kunal", "Isha",
    "Manav", "Avni", "Harsh", "Zara", "Nikhil", "Tanvi", "Rahul", "Sara", "Varun",
    "Kavya", "Ishaan", "Prisha", "Neel", "Anika", "Parth", "Mahi",
]
LAST_NAMES = [
    "Sharma", "Patel", "Reddy", "Iyer", "Singh", "Gupta", "Nair", "Kapoor", "Joshi",
    "Mehta", "Rao", "Das", "Kulkarni", "Bose", "Chopra", "Menon", "Pillai", "Verma",
]

# (roll prefix, department, semester, number of students)
STUDENT_GROUPS = [("25CSE", "CSE", 3, 18), ("24CSE", "CSE", 5, 14), ("25ECE", "ECE", 3, 12)]

COMMENTS = {
    "positive": [
        "Excellent teaching, concepts are explained very clearly.",
        "Very helpful and patient while solving doubts.",
        "Lectures are engaging and well structured.",
        "Best subject this semester, really enjoyed the classes.",
        "Great real life examples, makes the topic interesting.",
        "Always punctual and completes the syllabus on time.",
        "Very knowledgeable, answers every question with confidence.",
        "Lab sessions were really useful and practical.",
        "Notes and slides are detailed and easy to revise from.",
        "Friendly and approachable, encourages us to ask questions.",
    ],
    "neutral": [
        "Classes are okay, more practice problems would help.",
        "Please share the notes after each lecture.",
        "More numerical examples in class would be appreciated.",
        "Average experience overall.",
        "Assignments could be spread out more evenly.",
        "Would like more previous year question discussion.",
    ],
    "negative": [
        "Lectures are boring and difficult to follow.",
        "Classes often start late and end early.",
        "Explanations are unclear, we have to self study everything.",
        "Too fast, the derivations are confusing.",
        "Doubts are not answered properly, everything feels rushed.",
        "Very irregular classes, syllabus is still incomplete.",
        "Not easy to understand, the voice is often inaudible at the back.",
    ],
}


def clamp(value):
    """Keep a rating between 1 and 5."""
    return max(1, min(5, int(round(value))))


def make_ratings(rng, base, offsets):
    """Generate one set of five ratings around a faculty member's base level."""
    ratings = {}
    for key in ("teaching", "knowledge", "communication", "punctuality"):
        ratings[key] = clamp(rng.gauss(base + offsets.get(key, 0), 0.75))
    average = sum(ratings.values()) / 4
    ratings["overall"] = clamp(rng.gauss(average + offsets.get("overall", 0), 0.45))
    return ratings


def pick_comment(rng, ratings):
    """65% of students write a comment. Its tone roughly follows their ratings."""
    if rng.random() > 0.65:
        return None
    score = sum(ratings.values()) / 5
    tone = "positive" if score >= 3.9 else "neutral" if score >= 2.9 else "negative"
    if rng.random() < 0.15:
        tone = "neutral"
    return rng.choice(COMMENTS[tone])


def init_database(path=config.DATABASE, with_sample_data=True):
    """Create all tables (schema.sql) and insert the sample records."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    conn = sqlite3.connect(path)
    conn.execute("PRAGMA foreign_keys = ON")

    with open(os.path.join(config.BASE_DIR, "schema.sql"), encoding="utf-8") as f:
        conn.executescript(f.read())

    settings = {
        "current_term": CURRENT_TERM,
        "feedback_open": "1",
        "institute_name": "Institute of Engineering & Technology",
    }
    conn.executemany("INSERT INTO settings (key, value) VALUES (?, ?)", settings.items())

    conn.execute(
        "INSERT INTO admin (username, name, password_hash) VALUES (?, ?, ?)",
        ("admin", "Administrator", generate_password_hash("admin123")),
    )

    if with_sample_data:
        insert_sample_data(conn)

    conn.commit()
    conn.close()


def insert_sample_data(conn):
    rng = random.Random(42)   # fixed seed = same data every time

    # Faculty ------------------------------------------------------------
    faculty_password = generate_password_hash("faculty123")
    profiles = {}
    for name, email, dept, designation, base, offsets, trend in FACULTY:
        cur = conn.execute(
            "INSERT INTO faculty (name, email, department, designation, password_hash) "
            "VALUES (?, ?, ?, ?, ?)",
            (name, email, dept, designation, faculty_password),
        )
        profiles[cur.lastrowid] = (base, offsets, trend)
    faculty_ids = {row[1]: row[0] for row in conn.execute("SELECT faculty_id, email FROM faculty")}

    # Subjects -----------------------------------------------------------
    for code, name, dept, sem, email in SUBJECTS:
        conn.execute(
            "INSERT INTO subjects (code, name, department, semester, faculty_id) VALUES (?, ?, ?, ?, ?)",
            (code, name, dept, sem, faculty_ids.get(email)),
        )

    # Students -----------------------------------------------------------
    student_password = generate_password_hash("student123")
    used_names = set()
    for prefix, dept, sem, count in STUDENT_GROUPS:
        for n in range(1, count + 1):
            roll_no = f"{prefix}{n:03d}"
            if roll_no == "25CSE001":
                first, last = "Aarav", "Sharma"      # the demo student
            else:
                while True:
                    first, last = rng.choice(FIRST_NAMES), rng.choice(LAST_NAMES)
                    if (first, last) not in used_names and (first, last) != ("Aarav", "Sharma"):
                        break
            used_names.add((first, last))
            email = f"{first}.{last}.{roll_no}@student.college.edu".lower()
            conn.execute(
                "INSERT INTO students (roll_no, name, email, department, semester, password_hash) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (roll_no, f"{first} {last}", email, dept, sem, student_password),
            )

    # Feedback -----------------------------------------------------------
    students = conn.execute("SELECT student_id, roll_no, department, semester FROM students").fetchall()
    subjects = conn.execute(
        "SELECT subject_id, code, department, semester, faculty_id FROM subjects WHERE faculty_id IS NOT NULL"
    ).fetchall()

    now = datetime.now()
    previous_term_end = now - timedelta(days=150)

    for student_id, roll_no, dept, sem in students:
        for subject_id, code, s_dept, s_sem, faculty_id in subjects:
            if (s_dept, s_sem) != (dept, sem):
                continue
            base, offsets, trend = profiles[faculty_id]

            # Previous term (history, used for "change since last term")
            if rng.random() < 0.9:
                ratings = make_ratings(rng, base - trend, offsets)
                when = previous_term_end - timedelta(days=rng.randint(0, 20), minutes=rng.randint(0, 900))
                insert_feedback(conn, student_id, subject_id, faculty_id, PREVIOUS_TERM, ratings,
                                pick_comment(rng, ratings), when)

            # Current term. The demo student has only 2 of 5 done, so the
            # remaining 3 can be submitted live during the presentation.
            if roll_no == "25CSE001":
                submit_now = code in ("CS301", "CS302")
            else:
                submit_now = rng.random() < 0.78
            if submit_now:
                ratings = make_ratings(rng, base, offsets)
                # more submissions in recent days -> a rising line on the chart
                days_ago = int(abs(rng.triangular(0, 16, 0)))
                when = now - timedelta(days=days_ago, minutes=rng.randint(0, 600))
                insert_feedback(conn, student_id, subject_id, faculty_id, CURRENT_TERM, ratings,
                                pick_comment(rng, ratings), when)


def insert_feedback(conn, student_id, subject_id, faculty_id, term, ratings, comment, when):
    result = analyse(comment) if comment else None
    conn.execute(
        """INSERT INTO feedback (student_id, subject_id, faculty_id, term, teaching, knowledge,
               communication, punctuality, overall, comment, sentiment_score, sentiment_label, submitted_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (student_id, subject_id, faculty_id, term, ratings["teaching"], ratings["knowledge"],
         ratings["communication"], ratings["punctuality"], ratings["overall"], comment,
         result["score"] if result else None, result["label"] if result else None,
         when.strftime("%Y-%m-%d %H:%M:%S")),
    )


if __name__ == "__main__":
    init_database()
    conn = sqlite3.connect(config.DATABASE)
    for table in ("admin", "faculty", "students", "subjects", "feedback"):
        count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        print(f"  {table:<10} {count:>4} rows")
    conn.close()
    print(f"Database ready at {config.DATABASE}")
    print("Logins ->  admin / admin123   |   25CSE001 / student123   |   meera.iyer@college.edu / faculty123")
