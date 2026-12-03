"""SQLite connection and schema helpers."""
import sqlite3
from flask import current_app, g


def get_db():
    if "_database" not in g:
        g._database = sqlite3.connect(current_app.config["DATABASE"])
        g._database.row_factory = sqlite3.Row
        g._database.execute("PRAGMA foreign_keys = ON")
    return g._database


def init_db():
    db = get_db()
    db.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE COLLATE NOCASE,
            hash TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            title TEXT NOT NULL,
            category TEXT NOT NULL,
            due_date TEXT NOT NULL,
            priority TEXT NOT NULL CHECK(priority IN ('Low','Medium','High')),
            notes TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL DEFAULT 'Pending' CHECK(status IN ('Pending','Done')),
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            completed_at TEXT
        );
        CREATE INDEX IF NOT EXISTS tasks_owner_due ON tasks(user_id, due_date);
    """)
    db.commit()
