"""Flask web application for TrashTracker."""

import os
import sqlite3
import sys
import uuid

from flask import Flask, flash, jsonify, redirect, render_template, request, session, url_for
from werkzeug.utils import secure_filename

# Allow importing root-level db_config, db_utils, and video_utils when running from backend/
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from db_config import UPLOAD_FOLDER
from db_utils import (
    add_points,
    authenticate_user,
    create_user,
    get_known_faces,
    get_leaderboard,
    get_user_by_id,
    get_user_rank,
    init_db,
    log_recognition,
)
from video_utils import (
    is_image_file,
    is_video_file,
    recognize_face_in_frame,
    recognize_faces_in_video,
)


def create_app(db_path=None, upload_folder=None, verifier=None):
    """Create and configure the TrashTracker Flask application."""
    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.secret_key = os.environ.get("FLASK_SECRET_KEY", "trashtracker-dev-secret")
    app.config["DB_PATH"] = db_path
    app.config["UPLOAD_FOLDER"] = upload_folder or UPLOAD_FOLDER
    app.config["VERIFIER"] = verifier

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    init_db(db_path=app.config["DB_PATH"])

    @app.route("/health")
    def health():
        return jsonify({"status": "ok"})

    @app.route("/")
    def home():
        if "user_id" in session:
            return redirect(url_for("profile"))
        return redirect(url_for("login"))

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            username = request.form.get("username", "").strip()
            password = request.form.get("password", "")
            user = authenticate_user(username, password, db_path=app.config["DB_PATH"])
            if user:
                session["user_id"] = user["id"]
                return redirect(url_for("profile"))
            flash("Incorrect roll number or password.")
        return render_template("login.html")

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if request.method == "POST":
            username = request.form.get("username", "").strip()
            full_name = request.form.get("full_name", "").strip()
            password = request.form.get("password", "")

            if not username or not full_name or not password:
                flash("All fields are required.")
                return render_template("register.html")

            try:
                user_id = create_user(
                    username=username,
                    password=password,
                    full_name=full_name,
                    db_path=app.config["DB_PATH"],
                )
                session["user_id"] = user_id
                flash("Account created successfully!")
                return redirect(url_for("profile"))
            except sqlite3.IntegrityError:
                flash("That roll number is already registered.")

        return render_template("register.html")

    @app.route("/profile")
    def profile():
        if "user_id" not in session:
            return redirect(url_for("login"))

        user_data = get_user_by_id(session["user_id"], db_path=app.config["DB_PATH"])
        if not user_data:
            session.clear()
            return redirect(url_for("login"))

        top_five = get_leaderboard(limit=5, db_path=app.config["DB_PATH"])
        position = get_user_rank(user_data["username"], db_path=app.config["DB_PATH"])
        return render_template("profile.html", user=user_data, scores=top_five, position=position)

    @app.route("/upload", methods=["GET", "POST"])
    def upload():
        if "user_id" not in session:
            return redirect(url_for("login"))

        if request.method == "POST":
            file = request.files.get("media") or request.files.get("image")
            if not file or not file.filename:
                flash("Please select an image or video file to upload.")
                return render_template("index.html")

            safe_name = secure_filename(file.filename)
            if not (is_image_file(safe_name) or is_video_file(safe_name)):
                flash("Unsupported file format. Please upload an image or video.")
                return render_template("index.html")

            unique_name = f"{uuid.uuid4().hex}_{safe_name}"
            save_path = os.path.join(app.config["UPLOAD_FOLDER"], unique_name)
            file.save(save_path)

            known_faces = get_known_faces(db_path=app.config["DB_PATH"])
            custom_verifier = app.config["VERIFIER"]

            if is_video_file(safe_name):
                matched = recognize_faces_in_video(
                    save_path, known_faces, verifier=custom_verifier
                )
                points = 5
                for roll in matched:
                    add_points(roll, points=points, db_path=app.config["DB_PATH"])
                log_recognition(
                    safe_name,
                    "video",
                    matched,
                    points if matched else 0,
                    db_path=app.config["DB_PATH"],
                )
                if matched:
                    flash(f"Recognized in video: {', '.join(sorted(matched))} (+{points} pts each)")
                else:
                    flash("No matching student face found in video.")
            else:
                roll = recognize_face_in_frame(save_path, known_faces, verifier=custom_verifier)
                points = 1
                if roll:
                    add_points(roll, points=points, db_path=app.config["DB_PATH"])
                    log_recognition(
                        safe_name, "image", [roll], points, db_path=app.config["DB_PATH"]
                    )
                    flash(f"Recognized: {roll} (+{points} pt)")
                else:
                    log_recognition(safe_name, "image", [], 0, db_path=app.config["DB_PATH"])
                    flash("No matching student face found in image.")

        return render_template("index.html")

    @app.route("/logout")
    def logout():
        session.clear()
        flash("Logged out.")
        return redirect(url_for("login"))

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
