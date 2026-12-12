# Viva & Demo Preparation

## 1. Architecture in 30 seconds
```
 Browser ──(1) request──▶ Flask route ──(2) SQL──▶ SQLite
    ▲                         │
    └──(4) HTML page ◀──(3) render_template(data)
```
**Memory hook: "Ask, Query, Fill, Show".**
1. **Ask:** the browser sends a request (open a link or submit a form).
2. **Query:** the Flask route checks login and then runs SQL.
3. **Fill:** Jinja2 puts the data into an HTML template.
4. **Show:** the browser displays the page. CSS styles it and JavaScript adds interactivity.

The one exception is the live comment mood. There, JavaScript uses `fetch()` to send the comment to `/student/api/sentiment`, and Flask returns **JSON** instead of a page.

---

## 2. How each module works

### 2.1 Login (`routes/auth.py`)
- **What:** one login page for three roles.
- **How:**
  - The role picks the table: student → `students` by `roll_no`, faculty → `faculty` by `email`, admin → `admin` by `username`.
  - `check_password_hash(stored_hash, typed)` compares the passwords. The plain password is never stored.
  - On success, `session["user_id"]`, `session["role"]` and `session["name"]` are set. The session is a cookie signed with `SECRET_KEY`, so the user cannot edit it.
- **Tables:** students, faculty, admin.
- **Protecting pages:** `@login_required("student")` in `helpers.py` runs before the route.
  - Not logged in → redirect to login.
  - Wrong role → 403.
  - For admin pages, a `before_request` on the admin blueprint protects **every** admin route at once.

### 2.2 Student module (`routes/student.py`)
- **`dashboard()`:**
  - `my_subjects()` runs one SQL query: `subjects LEFT JOIN faculty LEFT JOIN feedback` (for this student and this term).
  - If `feedback_id` is NULL, that subject is pending.
- **`give_feedback(subject_id)`:**
  - GET shows the form. POST saves it.
  - Checks in order: right semester → window open → faculty assigned → not already submitted.
  - Then validates the 5 ratings (integers 1–5) and the comment (≤ 500), runs `analyse(comment)`, and runs the `INSERT`.
  - If the database still says duplicate (`IntegrityError`), it shows a friendly message.
- **`history()`:** lists all feedback of the logged-in student.
- **`api_sentiment()`:** receives JSON and returns JSON. It is used while the student types.
- **Tables:** students, subjects, faculty, feedback, settings.
- **Frontend:** `feedback.js` counts the answered criteria, shows the live average, enables Submit, and calls the sentiment API.

### 2.3 Faculty module (`routes/faculty.py`)
- `faculty_report(faculty, term)` builds everything the report needs:
  - this faculty member's summary;
  - the department's summary (for comparison);
  - the previous term's summary (for the ▲/▼ change);
  - per-subject numbers, comments, word cloud and insights.
- The same function is reused by the admin's faculty report page, so there is one piece of logic and two pages.
- **Anonymity:** the SQL never selects student names.

### 2.4 Admin module (`routes/admin.py`)
- **CRUD pattern** (the same for students, faculty and subjects). Memory hook: **"List, Read-form, Validate, Save"**:
  - `students()`: SELECT list.
  - `add_student()`: GET shows an empty form. POST runs `read_student_form()` (validate) then `INSERT`.
  - `edit_student(id)`: same as add, but with `UPDATE`. A blank password means "keep the old one".
  - `delete_student(id)`: POST only, with a JavaScript confirm dialog. If feedback exists, the foreign key raises `IntegrityError` → "cannot delete".
- **Assign faculty:** edit a subject and choose a faculty member. This sets `subjects.faculty_id`.
- **Reports:** `analytics.py` does the maths with SQL `AVG / COUNT / SUM ... GROUP BY`.
- **Explorer and CSV:** `feedback_filters()` builds a WHERE clause from the chosen filters. Values always go in as `?` parameters. `export_csv()` writes the same rows with Python's `csv` module.
- **Settings:** stored as key/value rows in the `settings` table (`current_term`, `feedback_open`, `institute_name`).

### 2.5 Analytics (`analytics.py`) and Sentiment (`sentiment.py`)
- `summarise(where, params)`: one SELECT with AVG of each criterion, the overall score, and sentiment counts. A `UNION ALL` query gives the 1★–5★ distribution.
- `subject_rows()` and `faculty_rows()`: one row per subject or faculty member using `LEFT JOIN` + `GROUP BY`. LEFT JOIN means subjects with no feedback still appear.
- `insights()`: if/else rules that turn numbers into sentences.
- `analyse(text)`: word lists, then negation, then intensifier, then average, then label. Memory hook: **"Split, Score, Flip, Boost, Average"**.

---

## 3. Most important code to understand (read these first)
| # | Where | Why it matters |
|---|-------|----------------|
| 1 | `schema.sql`: `feedback` table | Foreign keys, CHECK 1–5, **UNIQUE(student_id, subject_id, term)** |
| 2 | `routes/auth.py`: `login()` | Password hash check + session |
| 3 | `helpers.py`: `login_required()` | Role-based access (a decorator) |
| 4 | `helpers.py`: `csrf_token()`, `check_csrf()` | CSRF protection |
| 5 | `routes/student.py`: `give_feedback()` | Validation + duplicate prevention + insert |
| 6 | `routes/student.py`: `my_subjects()` | LEFT JOIN to find pending vs submitted |
| 7 | `routes/admin.py`: `add_student()` / `read_student_form()` | CRUD + server-side validation pattern |
| 8 | `routes/admin.py`: `delete_student()` | Why delete is blocked (foreign key) |
| 9 | `analytics.py`: `summarise()` | SQL aggregate functions |
| 10 | `sentiment.py`: `analyse()` | The comment mood algorithm |
| 11 | `db.py`: `get_db()` | One connection per request, `row_factory`, `PRAGMA foreign_keys` |
| 12 | `templates/base.html` | Template inheritance (`{% extends %}`, `{% block %}`) |

---

## 4. Demo script (about 4 minutes)
**Before you start:** run `python init_db.py`, then `python app.py`, and open the login page in the browser at full screen.

| Time | Do this | Say this |
|------|---------|----------|
| 0:00 | Login page | "Pulse is a Student Feedback Management System in Flask and SQLite. Three roles: student, faculty, admin. Passwords are hashed." |
| 0:20 | Click 🎓 Student → Sign in | "The student sees only their semester's subjects. The ring shows 2 of 5 done." |
| 0:40 | Open **CS303** and rate the criteria | "Five criteria, 1 to 5. Submit stays locked until all five are rated, and the average updates live." |
| 1:10 | Type "very clear but classes start late" in the comment | "As I type, JavaScript sends the comment to Flask, which detects the mood with a rule-based analyser I wrote. No AI API." |
| 1:30 | Submit → confetti | "Saved. Now the ring says 3/5." |
| 1:40 | Paste the CS303 feedback URL again | "A duplicate is blocked twice: once in the code, and again by a UNIQUE constraint in the database." |
| 2:00 | Log in as 👩‍🏫 Faculty | "Faculty see only anonymous averages: a radar chart against the department, change since last term, comments, word cloud." |
| 2:40 | Log in as 🛡️ Admin, dashboard | "Admin sees the response rate, submissions per day, top faculty, and subjects needing attention." |
| 3:00 | Reports → heatmap → click CS305 | "The heatmap shows weak areas at a glance. CS305 has a punctuality problem, and the insights say so automatically." |
| 3:30 | Students → Add (show a validation error) → try deleting 25CSE001 | "Full CRUD with server-side validation. Students who already gave feedback can't be deleted, which keeps reports correct." |
| 3:50 | Subjects → edit CS506 → assign faculty | "Assigning faculty is just choosing from this list." |
| 4:05 | Explorer → CSV export, then Settings → close window | "Raw data exports to Excel. The admin controls when feedback is open. Thank you." |

**Backup plan:** if something breaks during the demo, run `python init_db.py` and restart the app.

---

## 5. Likely viva questions and answers

**Q1. Why did you choose Flask?**
It is a lightweight Python framework. You add only what you need: routing, templates, sessions. For a small project it is easier to understand than Django, and Python is easy to read.

**Q2. What is a route?**
A function linked to a URL with `@bp.route("/path")`. When the browser requests that URL, Flask runs the function and returns its result, which can be an HTML page, a redirect, JSON or a CSV file.

**Q3. What is a Blueprint?**
A group of related routes. We have four: `auth`, `student` (`/student/...`), `faculty` and `admin` (`/admin/...`). They keep `app.py` small and organised by role.

**Q4. Why SQLite and not MySQL?**
SQLite needs no server: the whole database is one file, and it is built into Python. That is ideal for a local academic project. For many simultaneous users in production, we would move to MySQL or PostgreSQL. The SQL is almost the same.

**Q5. Explain your database relationships.**
- Faculty 1–N Subjects, through `subjects.faculty_id`.
- Student 1–N Feedback.
- Subject 1–N Feedback.
- Faculty 1–N Feedback.

Feedback connects a student, a subject and the faculty member for one term.

**Q6. How do you prevent duplicate feedback?**
In two layers:
1. Before inserting, the route checks whether a row exists for (student, subject, current term).
2. The table has `UNIQUE(student_id, subject_id, term)`, so even if two requests arrive together, the database rejects the second. We catch `sqlite3.IntegrityError` and show a message.

**Q7. Why store faculty_id in feedback when subjects already have it?**
Faculty can be re-assigned to a different subject later. Storing who taught at the time of feedback keeps historical reports correct.

**Q8. How are passwords stored?**
As salted hashes, using Werkzeug's `generate_password_hash`. Login uses `check_password_hash`. A hash is one-way, so even we cannot see the original password. The salt means two equal passwords get different hashes.

**Q9. What is a session?**
Flask stores `user_id`, `role` and `name` in a cookie signed with `SECRET_KEY`. The user can read it but cannot change it without breaking the signature. Logout clears it, and it expires after 60 minutes.

**Q10. How does role-based access work?**
The `login_required(role)` decorator wraps a route. If there is no session, it redirects to login. If the role does not match, it returns 403. All admin routes are protected at once with a `before_request` on the admin blueprint.

**Q11. What is CSRF and how did you handle it?**
Cross-Site Request Forgery is when another website tricks your logged-in browser into submitting our form. Every form includes a random token stored in the session, and each POST is rejected (400) if the token is missing or wrong.

**Q12. How do you prevent SQL injection?**
We never put user input directly into SQL strings. Values are passed as `?` parameters, for example `execute("... WHERE roll_no = ?", (roll,))`, and SQLite treats them as data, never as code.

**Q13. Where is validation done?**
In both places:
- **Client side:** JavaScript disables Submit until all 5 ratings are chosen, and the textarea has a 500-character limit. This only improves convenience.
- **Server side:** this is the real check. Ratings must be integers 1–5, the comment ≤ 500 characters, the email in a valid format, and the semester between 1 and 8. The database also has CHECK constraints.

**Q14. How is the average calculated?**
- One feedback's score = (teaching + knowledge + communication + punctuality + overall) / 5.
- Subject or faculty averages use SQL `AVG()` with `GROUP BY`.
- Response rate = responses ÷ students in that department and semester.

**Q15. Why LEFT JOIN instead of JOIN in reports?**
LEFT JOIN keeps every subject even if it has no feedback yet, which shows as "—". A plain JOIN would hide those subjects.

**Q16. How does sentiment analysis work? Is it AI?**
No, it is rule-based:
1. Two word lists, positive and negative.
2. Each word found scores +1 or −1.
3. "not", "never" and similar words within 3 words flip the sign.
4. "very", "really" and similar words make a word stronger.
5. The average of the matches gives a score from −1 to +1. Above 0.3 is Positive, below −0.3 is Negative, otherwise Neutral.

Its limitation is that it cannot understand sarcasm.

**Q17. How does the live mood update without reloading the page?**
JavaScript `fetch()` sends a POST with JSON `{"text": ...}` to `/student/api/sentiment`. Flask returns JSON, and JavaScript updates the label. It waits 350 ms after typing stops (debounce) so it doesn't send a request for every key.

**Q18. How are the charts made? Did you use Chart.js?**
No library. `charts.js` draws SVG:
- **Radar:** a `<polygon>` whose points are calculated with cos and sin.
- **Donut:** `<circle>` elements with `stroke-dasharray`.
- **Line chart:** a `<path>`.

The data comes from the template in `data-*` attributes as JSON.

**Q19. What is template inheritance?**
`base.html` holds the common layout: sidebar, top bar, toasts and scripts. Each page `{% extends 'base.html' %}` and fills `{% block content %}`, so the layout is written once.

**Q20. Why can't the admin delete a student who has given feedback?**
`feedback.student_id` is a foreign key to `students`. With `PRAGMA foreign_keys = ON`, SQLite refuses the delete, and we show a message. This keeps reports complete and correct.

**Q21. How is anonymity maintained?**
No report or faculty query selects student names. Faculty see only averages and comments. The database does keep student_id, because it is needed to block duplicates. That limitation is stated in the report.

**Q22. What happens when a new term starts?**
The admin changes `current_term` in Settings. Duplicate checks use the current term, so students can give fresh feedback. Old feedback stays under its own term and can still be selected in Reports.

**Q23. What are the limitations / future scope?**
- No password reset or email.
- Only one faculty member per subject.
- Rule-based sentiment.
- SQLite and the development server are not meant for large production use.

Future work: CSV import, custom questions, email reminders, deployment with HTTPS.

**Q24. How did you test the project?**
- 37 automated tests with Python `unittest` and Flask's test client, each on a fresh temporary database.
- Manual browser testing in both themes and at mobile width.
- The test case table is in the report.
