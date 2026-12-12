# PROJECT DOCUMENTATION NOTES
### Student Feedback Management System ("Pulse")

> These notes describe **only what is actually implemented** in this repository.
> Wherever the report needs a screenshot, a placeholder like **[INSERT SCREENSHOT: …]** is given.
> Section 23 lists every screenshot to capture.

---

## 1. Project Title
**Pulse: Student Feedback Management System**, a web-based application for collecting, managing and analysing student feedback on subjects and faculty.

## 2. Abstract
Collecting feedback from students on paper forms or generic online forms is slow, hard to analyse and often not anonymous. This project is a web-based Student Feedback Management System built with Python Flask and SQLite.

- **Students** log in, see the subjects of their semester, and rate each subject's faculty on five criteria: teaching effectiveness, subject knowledge, communication, regularity and punctuality, and overall satisfaction. They can also write an optional comment.
- **The system** prevents duplicate submissions per subject per term and stores feedback anonymously in reports. It analyses the mood of each comment with a rule-based sentiment analyser.
- **Administrators** manage students, faculty and subjects, assign faculty to subjects, open or close the feedback window, and view analytics: subject-wise averages, a heatmap, a faculty leaderboard, rating distributions, comment mood, and automatically generated insights.
- **Faculty members** can log in to see their own anonymous report.

The project shows how a small, well-structured web application can replace manual feedback collection and give useful insight to an institution.

## 3. Problem Statement
Student Feedback Management System is a web-based application designed to simplify the process of collecting, managing and analysing feedback provided by students regarding their subjects and faculty members. The system provides a centralised platform through which students can submit feedback, while administrators can manage student and academic information and analyse feedback results. The application aims to reduce manual feedback collection, improve data organisation, and help educational institutions understand student opinions.

## 4. Introduction
Student feedback is one of the main ways an institution learns how teaching is going in its classrooms. For feedback to be useful it must be:
- **easy to give**, so many students respond;
- **anonymous**, so students are honest;
- **one response per student**, so results are fair;
- **quickly summarised**, so it can be acted on.

This project builds a web application that meets these four needs using widely taught technologies:
- **Flask** for the server-side logic;
- **SQLite** for storage;
- **Jinja2 templates with HTML/CSS** for pages;
- **plain JavaScript** for interactive parts such as charts and live mood detection.

## 5. Existing System
In many colleges feedback is collected through:
- printed forms filled in class and entered or counted manually; or
- generic online forms (e.g. spreadsheet-backed forms) shared through messaging groups.

**Problems with the existing approach:**
- Manual counting and averaging is slow and error-prone.
- Generic forms cannot easily prevent one student from submitting many times, or restrict a student to their own subjects.
- Results are not organised by subject, faculty, department and term.
- Written comments are hard to summarise; no one reads hundreds of them.
- Faculty often get no report, or get it very late.
- Anonymity depends on the person handling the forms.

## 6. Proposed System
A role-based web application with three user types.

**Student**
- Logs in with a roll number.
- Sees only the subjects of their department and semester.
- Submits one feedback per subject per term: five 1–5 ratings plus an optional comment.

**Faculty**
- Logs in with an email address.
- Sees only their own aggregated, anonymous results.

**Administrator**
- Manages all records and the feedback term and window.
- Views institute-wide analytics, and can export data to CSV or print reports to PDF.

**How the system enforces the rules**
- **Duplicates:** blocked both in the application code and by a database `UNIQUE` constraint.
- **Passwords:** stored as salted hashes.
- **Comments:** each one is automatically classified as Positive, Neutral or Negative.

## 7. Objectives
1. Provide a secure login for students, faculty and administrators, with role-based access.
2. Allow students to rate subjects on five defined criteria using a 1–5 scale, with an optional comment.
3. Ensure each student can submit feedback **only once per subject per term**.
4. Allow the administrator to add, view, edit and delete students, faculty and subjects, and assign faculty to subjects.
5. Generate subject-wise and faculty-wise summaries: average ratings, response counts, response rates and comments.
6. Keep feedback anonymous in every report.
7. Provide simple analytics (charts, sentiment of comments, insights) to make results easy to understand.

## 8. Scope of the Project
**In scope:**
- A single institution, several departments, semesters 1–8.
- One faculty member per subject.
- One feedback round ("term") active at a time; past terms stay available in reports.
- Local deployment on one computer, for demonstration and small-scale use.

**Out of scope (see Limitations and Future Enhancements):**
- Email notifications, password reset and self-registration.
- Multiple faculty per subject, elective enrolment lists, and mobile apps.
- Cloud deployment.

## 9. Hardware Requirements
| Component | Minimum |
|-----------|---------|
| Processor | Any dual-core x86-64 or ARM processor |
| RAM | 2 GB (4 GB recommended) |
| Storage | 200 MB free (the application and database together are under 5 MB) |
| Display | 1280×720 or higher (the interface is also responsive down to mobile width) |
| Network | Not required (runs on `localhost`); a LAN is needed only if other devices should connect |

## 10. Software Requirements
| Software | Version used / required |
|----------|-------------------------|
| Operating system | Windows 10/11 or Ubuntu 20.04+ (also works on macOS) |
| Python | 3.9 or newer (developed and tested on 3.13) |
| Flask | 3.x (tested with Flask 3.1.3, Werkzeug 3.1.9) |
| SQLite | Built into Python (`sqlite3` module) |
| Web browser | Any modern browser (Chrome, Edge, Firefox) |
| Code editor | Any (e.g. VS Code) |

## 11. Technology Stack
| Layer | Technology | Purpose |
|-------|-----------|---------|
| Frontend | HTML5 + Jinja2 templates | Page structure; templates are filled with data on the server |
| Styling | CSS3 (custom, no framework) | Layout (Flexbox/Grid), dark/light themes, responsive design, print layout |
| Client scripting | Plain JavaScript | SVG charts, live form progress, live comment mood (via `fetch`), table search/sort, command palette, confetti |
| Backend | Python 3 + Flask | Routing, sessions, validation, business logic |
| Security helpers | Werkzeug (installed with Flask) | `generate_password_hash`, `check_password_hash` |
| Database | SQLite 3 | Relational storage in one file (`instance/feedback.db`) |
| Testing | Python `unittest` | 37 automated tests |

## 12. Functional Requirements
**Authentication**
- FR1: Users log in by choosing a role (Student/Faculty/Admin) and entering their ID (roll number / email / username) and password.
- FR2: Invalid credentials show an error without revealing which part was wrong.
- FR3: Users can log out. Sessions expire after 60 minutes.
- FR4: Each role can access only its own pages. Other pages return "403 Access denied"; not being logged in redirects to the login page.

**Student**
- FR5: View a dashboard listing the subjects of their department and semester, with the assigned faculty and a status of Submitted, Pending or Unassigned.
- FR6: Submit feedback for a subject: five ratings (1–5) and an optional comment of up to 500 characters.
- FR7: Be prevented from submitting twice for the same subject in the same term, from rating subjects outside their semester, from rating unassigned subjects, and from submitting while the window is closed.
- FR8: View their feedback history.

**Faculty**
- FR9: View their own report for any term: score, per-criterion averages compared with the department, per-subject results, rating distribution, comments with sentiment, word cloud, change since the previous term, and insights.

**Administrator**
- FR10: Add, view, edit and delete students (with validation, unique roll number and email, and hashed passwords).
- FR11: Add, view, edit and delete faculty.
- FR12: Add, view, edit and delete subjects, and assign or unassign a faculty member.
- FR13: Deleting a record that already has feedback is blocked, so reports stay complete.
- FR14: View a dashboard showing:
  - counts and response rate;
  - submissions over the last 14 days;
  - institute radar chart and comment mood;
  - top faculty and subjects needing attention;
  - a live feed of recent feedback.
- FR15: View reports by term and department: subject heatmap, faculty leaderboard, criteria averages and rating distribution. Also view a detailed report per subject and per faculty member.
- FR16: Browse individual (anonymous) feedback with filters, and export it to CSV.
- FR17: Change the current term, institute name, and open or close the feedback window.

## 13. Non-Functional Requirements
- **Security:** salted password hashes, signed session cookies (HttpOnly, SameSite=Lax), CSRF token on every form, parameterised SQL queries, role checks on every protected route.
- **Usability:** consistent layout and navigation, clear success/error messages (toast notifications), validation messages next to fields, keyboard support, dark and light themes.
- **Performance:** all summaries are calculated with SQL aggregate functions, and indexes exist on the feedback table. Pages load instantly with the sample data.
- **Reliability and integrity:** foreign keys, `CHECK` constraints (ratings 1–5, semester 1–8) and a `UNIQUE` constraint enforce correct data even if application code had a bug.
- **Portability:** runs on Windows and Linux with only Flask installed. No internet connection is needed.
- **Maintainability:** code is split into small modules (routes per role, analytics, sentiment, db helpers) with comments.
- **Privacy:** reports and faculty views never display student identities.

## 14. System Architecture
A three-tier client–server architecture:

```
┌──────────────────────── Presentation tier (browser) ────────────────────────┐
│ HTML pages generated by Jinja2 · style.css · app.js / charts.js / feedback.js │
└───────────────┬──────────────────────────────────────────────▲──────────────┘
                │ HTTP GET / POST (forms), fetch() JSON          │ HTML / JSON / CSV
┌───────────────▼──────────────── Application tier (Flask) ─────┴──────────────┐
│ app.py → blueprints: auth · student · faculty · admin                          │
│ helpers.py (login_required, CSRF) · analytics.py · sentiment.py               │
└───────────────┬──────────────────────────────────────────────▲──────────────┘
                │ SQL via sqlite3 (parameterised queries)        │ rows
┌───────────────▼───────────────── Data tier (SQLite) ──────────┴──────────────┐
│ instance/feedback.db : admin · students · faculty · subjects · feedback · settings │
└───────────────────────────────────────────────────────────────────────────────┘
```
[INSERT DIAGRAM: redraw the architecture above neatly, e.g. in draw.io]

## 15. Module Descriptions
| Module | File(s) | Description |
|--------|---------|-------------|
| Authentication | `routes/auth.py`, `helpers.py` | Role-based login with hashed passwords, session handling, logout, `login_required` decorator, CSRF protection |
| Student | `routes/student.py`, `templates/student/*`, `static/js/feedback.js` | Dashboard with progress ring, feedback form with emoji rating scale, live average, live comment mood, history timeline |
| Faculty | `routes/faculty.py`, `templates/faculty/*`, `templates/shared/faculty_report.html` | Faculty's own anonymous report with comparison against the department and the previous term |
| Admin – Management | `routes/admin.py`, `templates/admin/*_form.html`, `students/faculty/subjects.html` | CRUD for students, faculty and subjects; faculty assignment; live search, filter and sort tables |
| Admin – Reports | `routes/admin.py`, `analytics.py`, `templates/admin/reports.html`, `subject_report.html`, `feedback.html` | Heatmap, leaderboard, subject and faculty reports, feedback explorer with filters, CSV export, print/PDF |
| Settings | `routes/admin.py`, `templates/admin/settings.html` | Current term, institute name, feedback window open/closed |
| Analytics | `analytics.py` | SQL aggregations, rating distribution, word frequency, previous-term comparison, insight sentences |
| Sentiment | `sentiment.py` | Rule-based classification of comments into Positive / Neutral / Negative |
| Database | `schema.sql`, `db.py`, `init_db.py` | Table definitions, connection helpers, sample data |
| UI helpers | `static/js/app.js`, `static/js/charts.js`, `static/css/style.css` | Theme switch, toasts, confirm dialog, command palette, SVG charts, responsive styling |

## 16. Database Design
Six tables (see `schema.sql`).

**admin**
| Column | Type | Constraints |
|--------|------|-------------|
| admin_id | INTEGER | PRIMARY KEY |
| username | TEXT | NOT NULL, UNIQUE |
| name | TEXT | NOT NULL |
| password_hash | TEXT | NOT NULL |

**faculty**
| Column | Type | Constraints |
|--------|------|-------------|
| faculty_id | INTEGER | PRIMARY KEY |
| name | TEXT | NOT NULL |
| email | TEXT | NOT NULL, UNIQUE (login ID) |
| department | TEXT | NOT NULL |
| designation | TEXT | NOT NULL |
| password_hash | TEXT | NOT NULL |

**students**
| Column | Type | Constraints |
|--------|------|-------------|
| student_id | INTEGER | PRIMARY KEY |
| roll_no | TEXT | NOT NULL, UNIQUE (login ID) |
| name | TEXT | NOT NULL |
| email | TEXT | NOT NULL, UNIQUE |
| department | TEXT | NOT NULL |
| semester | INTEGER | NOT NULL, CHECK 1–8 |
| password_hash | TEXT | NOT NULL |

**subjects**
| Column | Type | Constraints |
|--------|------|-------------|
| subject_id | INTEGER | PRIMARY KEY |
| code | TEXT | NOT NULL, UNIQUE |
| name | TEXT | NOT NULL |
| department | TEXT | NOT NULL |
| semester | INTEGER | NOT NULL, CHECK 1–8 |
| faculty_id | INTEGER | FOREIGN KEY → faculty, ON DELETE SET NULL (nullable = unassigned) |

**feedback**
| Column | Type | Constraints |
|--------|------|-------------|
| feedback_id | INTEGER | PRIMARY KEY |
| student_id | INTEGER | NOT NULL, FOREIGN KEY → students |
| subject_id | INTEGER | NOT NULL, FOREIGN KEY → subjects |
| faculty_id | INTEGER | NOT NULL, FOREIGN KEY → faculty |
| term | TEXT | NOT NULL (e.g. "2026-27 ODD") |
| teaching, knowledge, communication, punctuality, overall | INTEGER | NOT NULL, CHECK 1–5 |
| comment | TEXT | optional |
| sentiment_score | REAL | −1 to +1, NULL if no comment |
| sentiment_label | TEXT | CHECK in (Positive, Neutral, Negative), NULL if no comment |
| submitted_at | TEXT | NOT NULL, default current local time |
| — | — | **UNIQUE (student_id, subject_id, term)** |

**settings**
| Column | Type | Constraints |
|--------|------|-------------|
| key | TEXT | PRIMARY KEY (`current_term`, `feedback_open`, `institute_name`) |
| value | TEXT | NOT NULL |

**Indexes:** `feedback(term)`, `feedback(faculty_id, term)`, `feedback(subject_id, term)`.

**Sample data** (`init_db.py`, fixed random seed 42):
- 1 admin, 10 faculty and 15 subjects (CSE Sem 3, CSE Sem 5 and ECE Sem 3, with one subject unassigned);
- 44 students;
- 363 feedback records: 193 for the previous term "2025-26 EVEN" and 170 for the current term "2026-27 ODD".

## 17. Entity Relationship Diagram (ERD) Description
**Entities:** Admin, Student, Faculty, Subject, Feedback, Setting.

**Relationships:**
1. **Faculty – teaches – Subject** (1 : N). One faculty member can teach many subjects; each subject is taught by at most one faculty member (`subjects.faculty_id`, optional).
2. **Student – gives – Feedback** (1 : N). A student gives many feedback records; each feedback record belongs to exactly one student.
3. **Subject – receives – Feedback** (1 : N).
4. **Faculty – is evaluated in – Feedback** (1 : N). The faculty member is stored in feedback so that history stays correct after re-assignment.
5. Feedback is therefore an **associative entity** between Student and Subject, with attributes (term, five ratings, comment, sentiment, time).
   - Its business key is (student_id, subject_id, term).
6. **Student ↔ Subject** (implicit M : N). The link is that both share the same department and semester; there is no separate enrolment table.
7. **Admin** and **Setting** are independent entities with no relationships.

```
FACULTY ||──o{ SUBJECT          FACULTY ||──o{ FEEDBACK
STUDENT ||──o{ FEEDBACK         SUBJECT ||──o{ FEEDBACK
ADMIN (standalone)              SETTINGS (standalone)
```
[INSERT DIAGRAM: ERD drawn with crow's-foot notation]

## 18. Data Flow Diagrams
**Level 0 (Context diagram).** One process, *Student Feedback Management System*, with three external entities:
- **Student → System:** login credentials, ratings, comments. **System → Student:** subject list, submission status, confirmation, history.
- **Faculty → System:** login credentials, term selection. **System → Faculty:** own anonymous feedback report.
- **Admin → System:** login credentials; student, faculty and subject data; faculty assignments; term and window settings; report filters. **System → Admin:** dashboards, reports, feedback lists, CSV file.

[INSERT DIAGRAM: DFD Level 0]

**Level 1.** The data stores are D1 Students, D2 Faculty, D3 Subjects, D4 Feedback, D5 Settings and D6 Admin.

**P1 Authenticate User**
- Inputs: role, ID and password.
- Reads D1, D2 or D6 (depending on role).
- Output: a session containing the role and user id.

**P2 Display Student Subjects**
- Reads D1, D3, D2, D4 and D5.
- Shows the subjects of the student's department and semester, each with a Submitted or Pending status.

**P3 Submit Feedback**
- Inputs: ratings and comment.
- Validates them, and checks the window status (D5), duplicates (D4) and subject eligibility (D3).
- Runs sentiment analysis on the comment, then writes to D4.

**P4 Manage Records**
- Admin's add, edit and delete operations.
- Reads and writes D1, D2 and D3, and checks D4 before any delete.

**P5 Manage Settings**
- Admin reads and writes D5 (term, window, institute name).

**P6 Generate Reports**
- Reads D4, D3, D2 and D1.
- Produces aggregates, comparisons and insights for the admin (all reports) and for faculty (own report only).

**P7 Export Data**
- Reads D4, D3 and D2.
- Produces a CSV file for the admin.

[INSERT DIAGRAM: DFD Level 1]

## 19. Application Workflow
1. The user opens `http://127.0.0.1:5000`, which redirects to the login page.
2. The user selects a role and logs in. The password is checked against the stored hash, and the session is created.
3. **Student:**
   - The dashboard lists the semester's subjects.
   - Click **Give feedback**. The server checks eligibility, that the window is open, and that no feedback exists yet.
   - The form shows five criteria with five options each. JavaScript updates the progress bar and live average, and enables Submit only when all are answered.
   - While the comment is typed, JavaScript sends it to `/student/api/sentiment` and shows the detected mood.
   - On Submit, the server validates again, runs sentiment analysis and inserts the row.
   - The dashboard reloads with a success message and confetti.
4. **Faculty:** opens their report, can switch term, and can print it.
5. **Admin:**
   - The dashboard shows an overview. Records are managed from Students, Faculty and Subjects.
   - Faculty are assigned to subjects by editing a subject.
   - Reports show the heatmap and leaderboard. Clicking a subject or faculty member opens a detailed report.
   - The explorer gives filtered raw data and CSV export.
   - Settings opens or closes the window, or starts a new term.
6. Logout clears the session.

## 20. Algorithms / Logic Used
**A. Login check**
```
find user by ID in the table of the chosen role
if user exists AND check_password_hash(stored_hash, typed_password):
    clear session; store user_id, role, name; redirect to role dashboard
else:
    show "Invalid ID or password"
```

**B. Feedback submission (duplicate prevention)**
```
if subject not in student's department+semester → reject
if feedback window closed → reject
if subject has no faculty → reject
if feedback exists for (student, subject, current term) → reject
for each of 5 criteria: value must be an integer 1..5 → otherwise show error
comment length ≤ 500
sentiment ← analyse(comment)
INSERT feedback   (database UNIQUE constraint is a second safety net:
                   IntegrityError → "already recorded")
```

**C. Average score and summaries (SQL)**
- Score of one feedback = (teaching + knowledge + communication + punctuality + overall) / 5.
- Subject, faculty and department summaries use `AVG()`, `COUNT()` and `SUM()` with `GROUP BY` and `LEFT JOIN`, so subjects with no feedback still appear.
- Response rate = responses ÷ number of students in that department and semester × 100.
- Rating distribution: the five rating columns are stacked with `UNION ALL`, then counted with `GROUP BY value`.

**D. Rule-based sentiment analysis (`sentiment.py`)**
```
split comment into clauses at , . ; ! ? and "but"
for each word in each clause:
    +1 if in POSITIVE list, −1 if in NEGATIVE list, else skip
    if "not/never/no/…" appears in the 3 previous words of the clause → flip sign
    if previous word is "very/really/extremely/…" → multiply by 1.2–2.0
score = average of matched values, limited to −1..+1
label = Positive if score > 0.3, Negative if score < −0.3, else Neutral
```

**E. Change since last term**
- The previous term is the term whose earliest submission comes just before the selected term's earliest submission.
- Change = current average − previous average.

**F. Smart insights (`analytics.insights`)**
- Rule-based sentences built from the numbers:
  - the strongest and weakest criterion (flagged if below 3.5);
  - the comparison with the department average;
  - the change since the previous term;
  - the share of positive comments;
  - a warning if the response rate is below 60%.

**G. Word cloud**
- Count the words in the comments, ignoring stop-words and words of 3 letters or fewer.
- Scale font sizes 1–5 relative to the most frequent word.

## 21. Testing Methodology
- **Unit testing:** the sentiment analyser is tested with positive, negative, negated and neutral sentences.
- **Integration and functional testing:** Flask's test client simulates a browser against a fresh temporary copy of the sample database for every test. This covers login, roles, CSRF, validation, duplicate prevention, CRUD, deletion rules, settings and CSV export. Run it with `python -m unittest discover -s tests -v`.
- **Database constraint testing:** a duplicate row is inserted directly with SQL to confirm the `UNIQUE` constraint rejects it.
- **Manual UI testing:** every page was checked in a browser (Chromium) in dark and light themes and at mobile width, with no JavaScript console errors.
- **Black-box testing** with valid and invalid inputs, as listed in `docs/TESTING.md`.

## 22. Test Cases and Results
All 37 automated tests **passed** on the development machine (Python 3.13, Flask 3.1.3). The main cases:

| ID | Test case | Input | Expected result | Result |
|----|-----------|-------|-----------------|--------|
| TC01 | Valid student login | 25CSE001 / student123 | Redirect to student dashboard | Pass |
| TC02 | Valid faculty login | meera.iyer@college.edu / faculty123 | Redirect to faculty report | Pass |
| TC03 | Valid admin login | admin / admin123 | Redirect to admin dashboard | Pass |
| TC04 | Wrong password | 25CSE001 / wrong | "Invalid ID or password" | Pass |
| TC05 | Lower-case roll number | 25cse001 | Login succeeds | Pass |
| TC06 | Open protected page without login | /admin/dashboard | Redirect to login | Pass |
| TC07 | Student opens admin page | /admin/dashboard | 403 Access denied | Pass |
| TC08 | POST without CSRF token | login form without token | 400 Bad request | Pass |
| TC09 | Submit valid feedback | 5 ratings + comment | Saved, sentiment stored, success message | Pass |
| TC10 | Submit again for same subject | CS301 (already done) | "Already submitted" message, no new row | Pass |
| TC11 | Duplicate inserted directly in DB | same student, subject, term | IntegrityError (UNIQUE) | Pass |
| TC12 | Rating out of range | teaching = 9 | Error message, not saved | Pass |
| TC13 | Missing rating | no overall rating | Error, not saved | Pass |
| TC14 | Comment too long | 501 characters | Error message | Pass |
| TC15 | Subject from other semester | CS501 for a Sem 3 student | "Not part of your semester" | Pass |
| TC16 | Window closed | feedback_open = 0 | "Window is currently closed" | Pass |
| TC17 | Live sentiment API | "boring and confusing" | label = Negative | Pass |
| TC18 | Add student | valid data | Added; password stored as hash | Pass |
| TC19 | Add student invalid | bad email, semester 11 | Field error messages | Pass |
| TC20 | Duplicate roll number | 25CSE001 | "Already registered" | Pass |
| TC21 | Edit student | new name, blank password | Name updated, password unchanged | Pass |
| TC22 | Delete student with feedback | student 1 | Blocked with message | Pass |
| TC23 | Delete student without feedback | newly added student | Deleted | Pass |
| TC24 | Assign faculty to subject | CS506 → new faculty | subjects.faculty_id updated | Pass |
| TC25 | Delete faculty without feedback | faculty assigned to CS506 | Deleted; CS506 becomes unassigned | Pass |
| TC26 | Duplicate subject code | CS301 | "Already exists" | Pass |
| TC27 | CSV export | /admin/feedback/export.csv | text/csv with header row | Pass |
| TC28 | Start new term | 2026-27 EVEN | Students show 0/5 submitted | Pass |
| TC29 | Invalid term format | "next year" | Format error | Pass |
| TC30 | Faculty report anonymity | faculty report HTML | No student names present | Pass |
| TC31 | Sentiment negation | "never late, always punctual" | Positive | Pass |

[INSERT SCREENSHOT: terminal output of `python -m unittest discover -s tests -v` showing "OK"]

## 23. Screenshots to Capture for the Report
1. Login page (dark theme), with the role switcher visible
2. Login error message (wrong password)
3. Student dashboard, with the progress ring and the pending/submitted subject cards
4. Feedback form, part filled, showing the live average ring and progress bar
5. Comment box showing the live mood detection (one positive, one negative example)
6. Success message with confetti after submitting
7. "Already submitted" message when trying again
8. Student feedback history
9. Faculty report: stats, radar chart vs department, insights
10. Faculty report: comments, word cloud, mood donut
11. Admin dashboard (top half: stats, line chart, participation ring)
12. Admin dashboard (bottom half: leaderboard, needs attention, live feed)
13. Student management table, with search in use
14. Add student form showing validation errors
15. Delete confirmation dialog
16. Faculty management table
17. Subject management, and the edit-subject form showing faculty assignment
18. Reports page: subject heatmap
19. Reports page: faculty leaderboard and criteria averages
20. Subject report page
21. Feedback explorer with filters applied
22. Exported CSV opened in Excel or LibreOffice
23. Settings page, and the dashboard after closing the feedback window
24. Light theme (any page)
25. Mobile view (browser dev-tools device mode)
26. Ctrl+K command palette
27. 403 and 404 error pages
28. Automated test run output

## 24. Advantages
- Fast for students: about a minute per subject, from any device with a browser.
- Anonymous in all reports, which encourages honest feedback.
- Duplicate feedback is impossible: it is checked in code **and** enforced by the database.
- Results are available instantly. There is no manual counting.
- Rich but understandable analytics: heatmap, radar comparison, trends, comment mood, auto-insights.
- Faculty get their own report directly, which supports self-improvement.
- Data integrity: constraints and blocked deletion keep reports complete.
- Lightweight: one Python dependency, one database file, works offline.
- CSV export and print-to-PDF for official records.

## 25. Limitations
- Runs on Flask's development server. A production deployment would need a WSGI server (e.g. Gunicorn or Waitress) and HTTPS.
- SQLite is suitable for small institutions; heavy concurrent use would need MySQL or PostgreSQL.
- Student subjects are inferred from department and semester. Electives and individual enrolments are not modelled.
- Only one faculty member per subject.
- No password reset, email notifications or self-registration. The admin sets initial passwords and students cannot change them.
- The sentiment analyser is word-list based. It does not understand sarcasm, spelling mistakes or languages other than English.
- Anonymity is at the report level. The database still stores student_id, which is needed to prevent duplicates, so the database administrator could link feedback to students.
- No login rate-limiting or account lockout.

## 26. Future Enhancements
- Password change and reset by email (OTP).
- Bulk import of students and subjects from CSV or Excel.
- Enrolment table for electives and multiple faculty per subject.
- Custom questionnaires (admin-defined questions) per term.
- Email or SMS reminders to students with pending feedback.
- Stronger anonymity (e.g. storing a one-way hash of student and term instead of student_id).
- Downloadable PDF reports generated on the server.
- Deployment on a college server with HTTPS, and migration to MySQL or PostgreSQL.
- More accurate comment analysis using a trained NLP model.
- Mobile app or PWA.

## 27. Conclusion
The Student Feedback Management System meets its objectives:
- Students submit structured, anonymous feedback once per subject per term.
- Administrators manage all academic records and see clear, instant analytics.
- Faculty receive their own reports.

The project applies core concepts of web development and databases:
- HTTP request handling and sessions in Flask;
- relational design with primary, foreign, unique and check constraints;
- SQL aggregation with joins and grouping;
- password hashing and CSRF protection;
- client-side interactivity with plain JavaScript.

Replacing manual feedback with this system saves time, improves data quality, and gives the institution useful insight into teaching quality.

## 28. References
1. Flask Documentation (3.1). https://flask.palletsprojects.com/
2. Jinja2 Template Designer Documentation. https://jinja.palletsprojects.com/
3. Werkzeug Utilities: Password Hashing (`werkzeug.security`). https://werkzeug.palletsprojects.com/
4. Python 3 Documentation: `sqlite3`, DB-API 2.0 interface for SQLite. https://docs.python.org/3/library/sqlite3.html
5. Python 3 Documentation: `unittest`, Unit testing framework. https://docs.python.org/3/library/unittest.html
6. SQLite Documentation: CREATE TABLE, Foreign Key Support, Aggregate Functions. https://www.sqlite.org/docs.html
7. MDN Web Docs: HTML, CSS (Flexbox, Grid, Custom Properties), SVG, Fetch API. https://developer.mozilla.org/
8. OWASP Cheat Sheet Series: Cross-Site Request Forgery Prevention; Password Storage. https://cheatsheetseries.owasp.org/
9. Silberschatz, A., Korth, H. F., Sudarshan, S. *Database System Concepts*, McGraw-Hill.
10. Grinberg, M. *Flask Web Development*, O'Reilly Media.

---

### Assumptions (kept separate from requirements)
The faculty gave only a title, so these design decisions were made and must be stated in the report:
1. A student's subjects are all subjects with the same **department and semester** (no separate enrolment table).
2. Each subject has **at most one** faculty member.
3. Feedback is collected per **term** (e.g. "2026-27 ODD"), stored in settings and changeable by the admin. Starting a new term starts a new feedback round; old terms remain in reports.
4. Reports are **anonymous**. Faculty and admin views never show student names.
5. Accounts are created by the **admin**. There is no self-registration or password reset.
6. Records that already have feedback **cannot be deleted**, to keep reports complete.
7. Faculty login (a third role) was added so that teachers can see their own results. This was not in the original brief, but it is a natural use of the data.
8. Departments are fixed in `config.py` (CSE, ECE, ME, CE, EEE).
9. The application runs locally for demonstration.
10. The sample data is generated (fixed seed) and is not real student data.
