"""
helpers.py - Code shared by all parts of the app:

  * login_required(role)  - decorator that protects pages by role
  * CSRF protection       - a secret token in every form
  * template helpers      - icons, avatar colours, number formatting
"""
import secrets
from datetime import datetime
from functools import wraps

from flask import abort, flash, redirect, request, session, url_for
from markupsafe import Markup

import config
from analytics import grade
from db import get_setting


# ------------------------------------------------------------- access control
def login_required(role):
    """
    Use above a route:   @login_required("admin")
    - not logged in     -> sent to the login page
    - wrong role        -> 403 Forbidden page
    """
    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            if "role" not in session:
                flash("Please log in to continue.", "warning")
                return redirect(url_for("auth.login"))
            if session["role"] != role:
                abort(403)
            return view(*args, **kwargs)
        return wrapper
    return decorator


# ------------------------------------------------------------- CSRF protection
# CSRF = another website tricking your browser into submitting one of our forms.
# Every form we render contains a random token stored in the user's session.
# A POST request without the correct token is rejected.
def csrf_token():
    if "_csrf" not in session:
        session["_csrf"] = secrets.token_hex(16)
    return session["_csrf"]


def check_csrf():
    if request.method == "POST":
        sent = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token")
        if not sent or sent != session.get("_csrf"):
            abort(400, description="Your form has expired. Please go back, refresh the page and try again.")


# ------------------------------------------------------------- template helpers
ICONS = {
    "home": '<path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><polyline points="9 22 9 12 15 12 15 22"/>',
    "users": '<path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
    "user": '<path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/>',
    "book": '<path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"/><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"/>',
    "chart": '<line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/>',
    "message": '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>',
    "settings": '<line x1="4" y1="21" x2="4" y2="14"/><line x1="4" y1="10" x2="4" y2="3"/><line x1="12" y1="21" x2="12" y2="12"/><line x1="12" y1="8" x2="12" y2="3"/><line x1="20" y1="21" x2="20" y2="16"/><line x1="20" y1="12" x2="20" y2="3"/><line x1="1" y1="14" x2="7" y2="14"/><line x1="9" y1="8" x2="15" y2="8"/><line x1="17" y1="16" x2="23" y2="16"/>',
    "logout": '<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><polyline points="16 17 21 12 16 7"/><line x1="21" y1="12" x2="9" y2="12"/>',
    "check": '<polyline points="20 6 9 17 4 12"/>',
    "clock": '<circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/>',
    "star": '<polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/>',
    "download": '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/>',
    "search": '<circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/>',
    "plus": '<line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/>',
    "edit": '<path d="M12 20h9"/><path d="M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z"/>',
    "trash": '<polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>',
    "sun": '<circle cx="12" cy="12" r="5"/><line x1="12" y1="1" x2="12" y2="3"/><line x1="12" y1="21" x2="12" y2="23"/><line x1="4.22" y1="4.22" x2="5.64" y2="5.64"/><line x1="18.36" y1="18.36" x2="19.78" y2="19.78"/><line x1="1" y1="12" x2="3" y2="12"/><line x1="21" y1="12" x2="23" y2="12"/><line x1="4.22" y1="19.78" x2="5.64" y2="18.36"/><line x1="18.36" y1="5.64" x2="19.78" y2="4.22"/>',
    "moon": '<path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/>',
    "command": '<path d="M18 3a3 3 0 0 0-3 3v12a3 3 0 0 0 3 3 3 3 0 0 0 3-3 3 3 0 0 0-3-3H6a3 3 0 0 0-3 3 3 3 0 0 0 3 3 3 3 0 0 0 3-3V6a3 3 0 0 0-3-3 3 3 0 0 0-3 3 3 3 0 0 0 3 3h12a3 3 0 0 0 3-3 3 3 0 0 0-3-3z"/>',
    "award": '<circle cx="12" cy="8" r="7"/><polyline points="8.21 13.89 7 23 12 20 17 23 15.79 13.88"/>',
    "alert": '<path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/>',
    "menu": '<line x1="3" y1="12" x2="21" y2="12"/><line x1="3" y1="6" x2="21" y2="6"/><line x1="3" y1="18" x2="21" y2="18"/>',
    "layers": '<polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/>',
    "zap": '<polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/>',
    "trend": '<polyline points="23 6 13.5 15.5 8.5 10.5 1 18"/><polyline points="17 6 23 6 23 12"/>',
    "send": '<line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/>',
    "lock": '<rect x="3" y="11" width="18" height="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
    "unlock": '<rect x="3" y="11" width="18" height="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 9.9-1"/>',
    "printer": '<polyline points="6 9 6 2 18 2 18 9"/><path d="M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2"/><rect x="6" y="14" width="12" height="8"/>',
    "back": '<line x1="19" y1="12" x2="5" y2="12"/><polyline points="12 19 5 12 12 5"/>',
    "list": '<line x1="8" y1="6" x2="21" y2="6"/><line x1="8" y1="12" x2="21" y2="12"/><line x1="8" y1="18" x2="21" y2="18"/><line x1="3" y1="6" x2="3.01" y2="6"/><line x1="3" y1="12" x2="3.01" y2="12"/><line x1="3" y1="18" x2="3.01" y2="18"/>',
    "x": '<line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>',
    "eyeoff": '<path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19m-6.72-1.07a3 3 0 1 1-4.24-4.24"/><line x1="1" y1="1" x2="23" y2="23"/>',
    "shield": '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>',
    "target": '<circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/>',
    "grid": '<rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/>',
    "pulse": '<polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/>',
}


def icon(name, size=18):
    """Return an inline SVG icon for use in templates:  {{ icon('home') }}"""
    return Markup(
        f'<svg class="icon" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
        f'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" '
        f'aria-hidden="true">{ICONS.get(name, "")}</svg>'
    )


AVATAR_COLOURS = ["#7c5cff", "#22d3ee", "#f472b6", "#34d399", "#fbbf24", "#60a5fa", "#fb7185", "#a78bfa"]


def avatar_colour(name):
    """Same name -> always the same colour."""
    return AVATAR_COLOURS[sum(ord(c) for c in (name or "")) % len(AVATAR_COLOURS)]


def initials(name):
    """'Dr. Meera Iyer' -> 'MI'"""
    parts = [p for p in (name or "").replace(".", " ").split() if p.lower() not in ("dr", "prof", "mr", "mrs", "ms")]
    return "".join(p[0] for p in parts[:2]).upper() or "?"


def fmt(value, digits=2):
    """Format a number; show a dash when there is no data."""
    if value is None:
        return "—"
    return f"{value:.{digits}f}"


def heat(value):
    """Background colour for heatmap cells: red (1) -> amber (3) -> green (5)."""
    if value is None:
        return "transparent"
    hue = max(0, min(130, (value - 1) / 4 * 130))
    return f"hsla({hue:.0f}, 75%, 45%, 0.85)"


def time_ago(text):
    """'2026-12-10 14:00:00' -> '2 days ago'"""
    try:
        then = datetime.strptime(text, "%Y-%m-%d %H:%M:%S")
    except (TypeError, ValueError):
        return text
    seconds = (datetime.now() - then).total_seconds()
    if seconds < 60:
        return "just now"
    for unit, size in (("day", 86400), ("hour", 3600), ("minute", 60)):
        if seconds >= size:
            n = int(seconds // size)
            return f"{n} {unit}{'s' if n > 1 else ''} ago"
    return text


def palette_items():
    """Shortcuts shown in the Ctrl+K command palette, depending on the role."""
    role = session.get("role")
    items = {
        "student": [
            ("Dashboard", "student.dashboard"), ("My Feedback History", "student.history"),
        ],
        "faculty": [("My Feedback Report", "faculty.dashboard")],
        "admin": [
            ("Dashboard", "admin.dashboard"), ("Students", "admin.students"),
            ("Add Student", "admin.add_student"), ("Faculty", "admin.faculty"),
            ("Add Faculty", "admin.add_faculty"), ("Subjects", "admin.subjects"),
            ("Add Subject", "admin.add_subject"), ("Reports & Analytics", "admin.reports"),
            ("Feedback Explorer", "admin.feedback_list"), ("Export Feedback CSV", "admin.export_csv"),
            ("Settings", "admin.settings"),
        ],
    }.get(role, [])
    result = [{"label": label, "url": url_for(endpoint)} for label, endpoint in items]
    if role:
        result.append({"label": "Log out", "url": url_for("auth.logout")})
    return result


def register_helpers(app):
    """Connect everything above to the Flask app (called once from app.py)."""
    app.before_request(check_csrf)

    @app.context_processor
    def inject_globals():
        # These variables are available in EVERY template.
        return {
            "csrf_token": csrf_token,
            "icon": icon,
            "palette_items": palette_items,
            "current_term": get_setting("current_term", "—"),
            "feedback_open": get_setting("feedback_open", "0") == "1",
            "institute_name": get_setting("institute_name", ""),
            "APP_NAME": config.APP_NAME,
            "APP_TAGLINE": config.APP_TAGLINE,
            "CRITERIA": config.CRITERIA,
            "RATING_SCALE": config.RATING_SCALE,
            "DEPARTMENTS": config.DEPARTMENTS,
        }

    app.jinja_env.filters["initials"] = initials
    app.jinja_env.filters["avatar_colour"] = avatar_colour
    app.jinja_env.filters["fmt"] = fmt
    app.jinja_env.filters["heat"] = heat
    app.jinja_env.filters["time_ago"] = time_ago
    app.jinja_env.filters["grade"] = grade
    # {'teaching': 4.1, ...} -> [4.1, ...] in criteria order (for the radar chart)
    app.jinja_env.filters["criteria_values"] = lambda averages: [averages[k] for k in config.CRITERIA_KEYS]
