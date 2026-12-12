# Pulse: Student Feedback Management System

A web application for collecting, managing and analysing student feedback on subjects and faculty.
Built with **Python Flask**, **SQLite**, **HTML/CSS** and **plain JavaScript**. There is no frontend framework and no CDN, so the whole app works offline.

| Role | What they can do |
|------|------------------|
| **Student** | Log in, see their subjects and faculty, rate each subject on 5 criteria (1–5), add a comment (with live mood detection), see their history |
| **Faculty** | See their own **anonymous** report: score, radar chart vs department, insights, comments, word cloud, change since last term |
| **Admin** | Dashboard with live charts. Add, edit and delete students, faculty and subjects, and assign faculty to subjects. Reports with a heatmap and leaderboard, a feedback explorer, CSV export, print/PDF, and opening or closing the feedback window and term |

---

## 1. Setup (Windows or Ubuntu)

You need **Python 3.9 or newer**. Check with `python --version` (Windows) or `python3 --version` (Ubuntu).

**Windows (Command Prompt / PowerShell)**
```bat
cd student-feedback-management-system
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python init_db.py
python app.py
```

**Ubuntu / Linux / macOS**
```bash
cd student-feedback-management-system
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python3 init_db.py
python3 app.py
```

Then open **http://127.0.0.1:5000** in a browser.

- `init_db.py` creates `instance/feedback.db` with sample data. Run it again any time to **reset** the database.
- If you skip it, `app.py` creates the database automatically on the first run.

## 2. Demo accounts

The login page has one-click buttons that fill these in.

| Role | Login ID | Password |
|------|----------|----------|
| Admin | `admin` | `admin123` |
| Student (demo) | `25CSE001` (Aarav Sharma, CSE Sem 3) | `student123` |
| Any student | `25CSE001`–`25CSE018`, `24CSE001`–`24CSE014`, `25ECE001`–`25ECE012` | `student123` |
| Faculty | `meera.iyer@college.edu` (or any faculty email) | `faculty123` |

The demo student has finished 2 of 5 subjects, so you can submit the other 3 live during the presentation.

## 3. Run the automated tests

```bash
python -m unittest discover -s tests -v
```
There are 37 tests covering login, roles, CSRF, validation, duplicate prevention, CRUD, CSV export, term change and sentiment. Each test uses a temporary database, so your data is never touched.

## 4. Project structure

```
student-feedback-management-system/
├── app.py              # Entry point: creates the Flask app, registers routes, error pages
├── config.py           # Settings: secret key, DB path, departments, rating criteria
├── db.py               # Database helpers: get_db(), query_one/all(), execute(), settings
├── schema.sql          # CREATE TABLE statements (6 tables)
├── init_db.py          # Builds the database + realistic sample data
├── analytics.py        # Averages, distributions, leaderboard, word cloud, "smart insights"
├── sentiment.py        # Rule-based comment mood detector (word lists + negation)
├── helpers.py          # login_required decorator, CSRF protection, icons, template filters
├── routes/
│   ├── auth.py         # /login, /logout
│   ├── student.py      # /student/...  dashboard, feedback form, history, sentiment API
│   ├── faculty.py      # /faculty/...  faculty's own report
│   └── admin.py        # /admin/...    dashboard, CRUD, reports, explorer, CSV, settings
├── templates/          # Jinja2 HTML templates (base layout + one file per page)
├── static/
│   ├── css/style.css   # All styling (dark + light theme, responsive, print)
│   └── js/             # app.js (UI), charts.js (SVG charts), feedback.js, confetti.js
├── tests/test_app.py   # Automated tests
└── docs/               # Report notes, testing checklist, viva preparation
```

## 5. Documentation

- [`docs/PROJECT_NOTES.md`](docs/PROJECT_NOTES.md): all 28 sections needed for the project report
- [`docs/TESTING.md`](docs/TESTING.md): testing checklist and test cases with results
- [`docs/VIVA.md`](docs/VIVA.md): how each module works, demo script, viva questions and answers

## 6. Troubleshooting

| Problem | Fix |
|---------|-----|
| `python` not found (Windows) | Reinstall Python and tick **"Add Python to PATH"** |
| `ModuleNotFoundError: flask` | Activate the venv, then `pip install -r requirements.txt` |
| Port 5000 already in use | Stop the other program, or change the last line of `app.py` to `app.run(debug=True, port=5001)` |
| "Your form has expired" | You were idle, or the server restarted. Refresh the page and try again |
| Want fresh sample data | `python init_db.py` |
