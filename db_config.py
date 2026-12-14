"""Configuration for TrashTracker database and storage paths."""

import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.join(BASE_DIR, "backend")
STATIC_IMAGES_DIR = os.path.join(BACKEND_DIR, "static", "images")
UPLOAD_FOLDER = os.environ.get("TRASHTRACKER_UPLOAD_DIR", os.path.join(BASE_DIR, "uploads"))

DB_BACKEND = os.environ.get("TRASHTRACKER_DB_BACKEND", "sqlite").lower()
SQLITE_DB_PATH = os.environ.get("TRASHTRACKER_DB_PATH", os.path.join(BASE_DIR, "user.db"))

MYSQL_CONFIG = {
    "host": os.environ.get("MYSQL_HOST", "localhost"),
    "user": os.environ.get("MYSQL_USER", "root"),
    "password": os.environ.get("MYSQL_PASSWORD", ""),
    "database": os.environ.get("MYSQL_DATABASE", "trash_tracker"),
}
