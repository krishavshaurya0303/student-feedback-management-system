"""
db.py - Small helper functions for talking to the SQLite database.

Every request gets ONE connection, stored in Flask's `g` object.
The connection is closed automatically when the request ends (close_db).
"""
import sqlite3

from flask import current_app, g


def get_db():
    """Return the database connection for the current request (open it if needed)."""
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row            # rows behave like dictionaries: row["name"]
        g.db.execute("PRAGMA foreign_keys = ON")  # SQLite needs this to enforce foreign keys
    return g.db


def close_db(error=None):
    """Called by Flask after every request."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def query_all(sql, params=()):
    """Run a SELECT and return all rows."""
    return get_db().execute(sql, params).fetchall()


def query_one(sql, params=()):
    """Run a SELECT and return the first row (or None)."""
    return get_db().execute(sql, params).fetchone()


def execute(sql, params=()):
    """Run INSERT / UPDATE / DELETE and save (commit) the change."""
    db = get_db()
    cursor = db.execute(sql, params)
    db.commit()
    return cursor


def get_setting(key, default=None):
    """Read one value from the settings table (e.g. the current term)."""
    row = query_one("SELECT value FROM settings WHERE key = ?", (key,))
    return row["value"] if row else default


def set_setting(key, value):
    """Insert or update one value in the settings table."""
    execute(
        "INSERT INTO settings (key, value) VALUES (?, ?) "
        "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (key, str(value)),
    )
