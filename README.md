# TrashTracker

TrashTracker is a student waste-management reward platform powered by **Flask**, **SQLite** (with optional MySQL support), **OpenCV**, and **DeepFace** facial recognition.

## Features
- **Student Login & Sign Up**: Roll-number authentication with hashed passwords (`werkzeug.security`).
- **Reward Dashboard**: Displays the student's profile, reward points, rank position, and Top 5 leaderboard.
- **Image & Video Face Recognition**: Upload an image (`+1 pt`) or video (`+5 pts` per matched student) via `/upload`, or run the CLI tools (`app1.py`, `check.py`) to match faces against registered student photos using **DeepFace**.
- **Automatic Database Initialization**: Creates `users` and `recognition_logs` tables in SQLite (`user.db`) and seeds initial student accounts on first run.

## Project Structure
- `backend/app.py` — Flask web application (`/login`, `/register`, `/profile`, `/upload`, `/logout`, `/health`)
- `backend/templates/` — HTML templates (`login.html`, `register.html`, `profile.html`, `index.html`)
- `backend/static/` — Stylesheets and reference student images
- `db_config.py` — Database and upload path configuration (env-var driven)
- `db_utils.py` — Database schema initialization, auth, leaderboard, and point-awarding helpers
- `video_utils.py` — DeepFace image/video frame recognition helpers
- `app1.py` — CLI tool to recognize a student in a single image
- `check.py` — CLI tool to sample video frames and recognize students
- `tests/test_app.py` — Automated test suite

## Setup & Run
```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python backend/app.py
```
Then open `http://127.0.0.1:5000` in your browser.

### Environment Variables (Optional)
- `TRASHTRACKER_DB_PATH`: Custom SQLite database path (defaults to `user.db`).
- `TRASHTRACKER_DB_BACKEND`: Set to `mysql` to use MySQL instead of SQLite.
- `MYSQL_HOST`, `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_DATABASE`: MySQL connection settings.
- `FLASK_SECRET_KEY`: Secret key for Flask sessions.

## Running Tests
```bash
pytest
```
