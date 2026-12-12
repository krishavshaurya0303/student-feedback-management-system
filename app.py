"""
app.py - Entry point of the Student Feedback Management System.

Run:  python app.py      then open  http://127.0.0.1:5000

The routes (pages) are split into four "blueprints" (groups of routes):
    routes/auth.py     -> login, logout
    routes/student.py  -> /student/...
    routes/faculty.py  -> /faculty/...
    routes/admin.py    -> /admin/...
"""
import os

from flask import Flask, render_template

import config
from db import close_db
from helpers import register_helpers
from init_db import init_database
from routes.admin import admin_bp
from routes.auth import auth_bp
from routes.faculty import faculty_bp
from routes.student import student_bp

app = Flask(__name__)
app.config.from_object(config)          # load SECRET_KEY, DATABASE ... from config.py

app.teardown_appcontext(close_db)       # close the DB connection after each request
register_helpers(app)                   # CSRF check, icons, template filters

app.register_blueprint(auth_bp)
app.register_blueprint(student_bp)
app.register_blueprint(faculty_bp)
app.register_blueprint(admin_bp)


# ---------------------------------------------------------------- error pages
@app.errorhandler(400)
def bad_request(error):
    return render_template("errors/error.html", code=400, title="Bad request",
                           message=error.description), 400


@app.errorhandler(403)
def forbidden(error):
    return render_template("errors/error.html", code=403, title="Access denied",
                           message="You do not have permission to open this page."), 403


@app.errorhandler(404)
def not_found(error):
    return render_template("errors/error.html", code=404, title="Page not found",
                           message="The page you are looking for does not exist."), 404


# Create the database with sample data the first time the app starts.
if not os.path.exists(app.config["DATABASE"]):
    init_database(app.config["DATABASE"])


if __name__ == "__main__":
    app.run(debug=True)
