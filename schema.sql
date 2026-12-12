-- schema.sql - Database structure for the Student Feedback Management System.
-- Running this file DELETES old tables and creates fresh, empty ones.

PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS feedback;
DROP TABLE IF EXISTS subjects;
DROP TABLE IF EXISTS students;
DROP TABLE IF EXISTS faculty;
DROP TABLE IF EXISTS admin;
DROP TABLE IF EXISTS settings;

-- 1. Administrator accounts
CREATE TABLE admin (
    admin_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    username       TEXT    NOT NULL UNIQUE,
    name           TEXT    NOT NULL,
    password_hash  TEXT    NOT NULL
);

-- 2. Faculty members (they can also log in to see their own feedback)
CREATE TABLE faculty (
    faculty_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    name           TEXT    NOT NULL,
    email          TEXT    NOT NULL UNIQUE,
    department     TEXT    NOT NULL,
    designation    TEXT    NOT NULL,
    password_hash  TEXT    NOT NULL
);

-- 3. Students. A student studies every subject of their department + semester.
CREATE TABLE students (
    student_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    roll_no        TEXT    NOT NULL UNIQUE,
    name           TEXT    NOT NULL,
    email          TEXT    NOT NULL UNIQUE,
    department     TEXT    NOT NULL,
    semester       INTEGER NOT NULL CHECK (semester BETWEEN 1 AND 8),
    password_hash  TEXT    NOT NULL
);

-- 4. Subjects. Each subject is taught by one faculty member (faculty_id).
--    If that faculty record is deleted, the subject becomes "unassigned" (NULL).
CREATE TABLE subjects (
    subject_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    code           TEXT    NOT NULL UNIQUE,
    name           TEXT    NOT NULL,
    department     TEXT    NOT NULL,
    semester       INTEGER NOT NULL CHECK (semester BETWEEN 1 AND 8),
    faculty_id     INTEGER REFERENCES faculty(faculty_id) ON DELETE SET NULL
);

-- 5. Feedback. One row = one student's feedback for one subject in one term.
--    faculty_id is saved too, so old feedback still belongs to the teacher who
--    actually taught, even if the subject is re-assigned later.
--    The UNIQUE rule makes duplicate feedback impossible at database level.
CREATE TABLE feedback (
    feedback_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id      INTEGER NOT NULL REFERENCES students(student_id),
    subject_id      INTEGER NOT NULL REFERENCES subjects(subject_id),
    faculty_id      INTEGER NOT NULL REFERENCES faculty(faculty_id),
    term            TEXT    NOT NULL,
    teaching        INTEGER NOT NULL CHECK (teaching      BETWEEN 1 AND 5),
    knowledge       INTEGER NOT NULL CHECK (knowledge     BETWEEN 1 AND 5),
    communication   INTEGER NOT NULL CHECK (communication BETWEEN 1 AND 5),
    punctuality     INTEGER NOT NULL CHECK (punctuality   BETWEEN 1 AND 5),
    overall         INTEGER NOT NULL CHECK (overall       BETWEEN 1 AND 5),
    comment         TEXT,
    sentiment_score REAL,
    sentiment_label TEXT CHECK (sentiment_label IN ('Positive', 'Neutral', 'Negative')),
    submitted_at    TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
    UNIQUE (student_id, subject_id, term)
);

-- 6. Simple key/value settings (current term, feedback window open/closed ...)
CREATE TABLE settings (
    key    TEXT PRIMARY KEY,
    value  TEXT NOT NULL
);

-- Indexes make the report queries faster.
CREATE INDEX idx_feedback_term    ON feedback(term);
CREATE INDEX idx_feedback_faculty ON feedback(faculty_id, term);
CREATE INDEX idx_feedback_subject ON feedback(subject_id, term);
