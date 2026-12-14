"""Database utilities for TrashTracker (SQLite default with optional MySQL)."""

import os
import sqlite3
from werkzeug.security import check_password_hash, generate_password_hash

from db_config import DB_BACKEND, MYSQL_CONFIG, SQLITE_DB_PATH, STATIC_IMAGES_DIR

SEED_STUDENTS = [
    ("24IT010", "12345", "Arjunan V", 10, "/static/images/arjun.jpeg"),
    ("24IT011", "12345", "Arunachalam S", 16, "/static/images/koti.jpeg"),
    ("24IT015", "12345", "Bamathi G", 12, "/static/images/logo.jpeg"),
    ("24IT017", "12345", "Chetana G S", 8, "/static/images/logo.jpeg"),
    ("24IT029", "12345", "Esshwar", 14, "/static/images/essh.jpeg"),
    ("24IT048", "12345", "Keerthana", 9, "/static/images/keet.jpeg"),
    ("24IT049", "12345", "Kesavamoorthy R", 11, "/static/images/kesavan.jpeg"),
    ("24IT053", "12345", "Krishna Prasana C", 15, "/static/images/krishna.jpeg"),
    ("24IT063", "12345", "Mohammed Ayub A", 7, "/static/images/logo.jpeg"),
]


def get_connection(db_path=None):
    """Return a database connection configured for row/dict access."""
    if DB_BACKEND == "mysql" and db_path is None:
        import mysql.connector

        return mysql.connector.connect(**MYSQL_CONFIG)

    path = db_path or SQLITE_DB_PATH
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path=None, seed=True):
    """Create required tables and optionally seed initial student accounts."""
    conn = get_connection(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                full_name TEXT NOT NULL,
                score INTEGER NOT NULL DEFAULT 0,
                image_path TEXT NOT NULL DEFAULT '/static/images/logo.jpeg'
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS recognition_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL,
                media_type TEXT NOT NULL,
                recognized_roll_numbers TEXT,
                points_awarded INTEGER NOT NULL DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        if seed:
            cur.execute("SELECT COUNT(*) FROM users")
            count = cur.fetchone()[0]
            if count == 0:
                for username, raw_pw, full_name, score, image_path in SEED_STUDENTS:
                    cur.execute(
                        """
                        INSERT INTO users (username, password, full_name, score, image_path)
                        VALUES (?, ?, ?, ?, ?)
                        """,
                        (username, generate_password_hash(raw_pw), full_name, score, image_path),
                    )
        conn.commit()
    finally:
        conn.close()


def _verify_password(stored_password, candidate_password):
    """Verify hashed passwords while supporting legacy plaintext rows."""
    if stored_password.startswith(("pbkdf2:", "scrypt:")):
        return check_password_hash(stored_password, candidate_password)
    return stored_password == candidate_password


def authenticate_user(username, password, db_path=None):
    """Return user dict if credentials are valid, otherwise None."""
    conn = get_connection(db_path)
    try:
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        if row and _verify_password(row["password"], password):
            return dict(row)
        return None
    finally:
        conn.close()


def create_user(username, password, full_name, image_path="/static/images/logo.jpeg", db_path=None):
    """Register a new student account. Raises sqlite3.IntegrityError on duplicate username."""
    conn = get_connection(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO users (username, password, full_name, score, image_path)
            VALUES (?, ?, ?, 0, ?)
            """,
            (username, generate_password_hash(password), full_name, image_path),
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def get_user_by_id(user_id, db_path=None):
    """Fetch a single user profile by primary key."""
    conn = get_connection(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT id, username, full_name, score, image_path FROM users WHERE id = ?",
            (user_id,),
        )
        row = cur.fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def get_leaderboard(limit=5, db_path=None):
    """Return top users ordered by score descending."""
    conn = get_connection(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT username, full_name, score FROM users ORDER BY score DESC, username ASC LIMIT ?",
            (limit,),
        )
        return [
            {"roll_no": row["username"], "name": row["full_name"], "score": row["score"]}
            for row in cur.fetchall()
        ]
    finally:
        conn.close()


def get_user_rank(username, db_path=None):
    """Compute dense rank position for a given username."""
    conn = get_connection(db_path)
    try:
        cur = conn.cursor()
        cur.execute("SELECT username, score FROM users ORDER BY score DESC, username ASC")
        rows = cur.fetchall()
        rank = 1
        for i, row in enumerate(rows):
            if i > 0 and row["score"] < rows[i - 1]["score"]:
                rank = i + 1
            if row["username"] == username:
                return rank
        return None
    finally:
        conn.close()


def get_known_faces(db_path=None):
    """Return list of (username, filesystem_image_path) for face recognition."""
    conn = get_connection(db_path)
    try:
        cur = conn.cursor()
        cur.execute("SELECT username, image_path FROM users")
        faces = []
        for row in cur.fetchall():
            rel_path = row["image_path"]
            filename = os.path.basename(rel_path)
            fs_path = os.path.join(STATIC_IMAGES_DIR, filename)
            if os.path.exists(fs_path) and filename != "logo.jpeg":
                faces.append((row["username"], fs_path))
        return faces
    finally:
        conn.close()


def add_points(username, points=1, db_path=None):
    """Increment reward points for a recognized student."""
    conn = get_connection(db_path)
    try:
        cur = conn.cursor()
        cur.execute("UPDATE users SET score = score + ? WHERE username = ?", (points, username))
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()


def log_recognition(filename, media_type, recognized_rolls, points_awarded, db_path=None):
    """Persist a recognition event in recognition_logs."""
    conn = get_connection(db_path)
    try:
        cur = conn.cursor()
        rolls_str = ",".join(sorted(recognized_rolls)) if recognized_rolls else ""
        cur.execute(
            """
            INSERT INTO recognition_logs (filename, media_type, recognized_roll_numbers, points_awarded)
            VALUES (?, ?, ?, ?)
            """,
            (filename, media_type, rolls_str, points_awarded),
        )
        conn.commit()
    finally:
        conn.close()
