"""Automated tests for TrashTracker."""

import io
import os
import sys

import pytest

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from backend.app import create_app
from db_utils import (
    add_points,
    authenticate_user,
    get_leaderboard,
    get_user_rank,
    init_db,
)
from video_utils import recognize_face_in_frame


@pytest.fixture()
def temp_env(tmp_path):
    db_file = str(tmp_path / "test_user.db")
    upload_dir = str(tmp_path / "uploads")
    init_db(db_path=db_file, seed=True)
    return db_file, upload_dir


def test_seed_auth_and_leaderboard(temp_env):
    db_file, _ = temp_env
    user = authenticate_user("24IT010", "12345", db_path=db_file)
    assert user is not None
    assert user["full_name"] == "Arjunan V"

    assert authenticate_user("24IT010", "wrong", db_path=db_file) is None

    top = get_leaderboard(limit=5, db_path=db_file)
    assert len(top) == 5
    assert top[0]["score"] >= top[1]["score"]
    assert get_user_rank(top[0]["roll_no"], db_path=db_file) == 1


def test_add_points_updates_score_and_rank(temp_env):
    db_file, _ = temp_env
    before = authenticate_user("24IT015", "12345", db_path=db_file)["score"]
    assert add_points("24IT015", points=10, db_path=db_file) is True
    after = authenticate_user("24IT015", "12345", db_path=db_file)["score"]
    assert after == before + 10


def test_recognize_face_in_frame_with_mock_verifier():
    known = [("24IT010", "arjun.jpeg"), ("24IT049", "kesavan.jpeg")]
    matched = recognize_face_in_frame(
        "probe.jpg",
        known,
        verifier=lambda target, ref: ref == "kesavan.jpeg",
    )
    assert matched == "24IT049"

    unmatched = recognize_face_in_frame(
        "probe.jpg",
        known,
        verifier=lambda target, ref: False,
    )
    assert unmatched is None


def test_flask_auth_profile_register_and_upload(temp_env):
    db_file, upload_dir = temp_env
    app = create_app(
        db_path=db_file,
        upload_folder=upload_dir,
        verifier=lambda target, ref: os.path.basename(ref) == "arjun.jpeg",
    )
    app.config["TESTING"] = True
    client = app.test_client()

    # Health check
    assert client.get("/health").get_json() == {"status": "ok"}

    # Register new student
    resp = client.post(
        "/register",
        data={"username": "24IT099", "full_name": "Test Student", "password": "secret"},
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"Test Student" in resp.data

    # Logout and login
    client.get("/logout")
    resp = client.post(
        "/login",
        data={"username": "24IT010", "password": "12345"},
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"Arjunan V" in resp.data

    # Upload image and award point to matched student (24IT010)
    before_score = authenticate_user("24IT010", "12345", db_path=db_file)["score"]
    resp = client.post(
        "/upload",
        data={"media": (io.BytesIO(b"fake-jpg-bytes"), "test.jpg")},
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"Recognized: 24IT010" in resp.data
    after_score = authenticate_user("24IT010", "12345", db_path=db_file)["score"]
    assert after_score == before_score + 1
