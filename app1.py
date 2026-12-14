"""CLI utility for recognizing faces in a photo and awarding points."""

import argparse
import os

from db_utils import add_points, get_known_faces, init_db, log_recognition
from video_utils import recognize_face_in_frame


def process_photo(photo_path, points=1, db_path=None, verifier=None):
    """Recognize a student in photo_path and award points if matched."""
    if not os.path.exists(photo_path):
        raise FileNotFoundError(f"Input photo not found: {photo_path}")

    init_db(db_path=db_path)
    known_faces = get_known_faces(db_path=db_path)
    matched_roll = recognize_face_in_frame(photo_path, known_faces, verifier=verifier)
    if matched_roll:
        add_points(matched_roll, points=points, db_path=db_path)
        log_recognition(os.path.basename(photo_path), "image", [matched_roll], points, db_path=db_path)
    else:
        log_recognition(os.path.basename(photo_path), "image", [], 0, db_path=db_path)
    return matched_roll


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Recognize a student face from an image.")
    parser.add_argument("photo", help="Path to the photo to check.")
    parser.add_argument("--points", type=int, default=1, help="Points to award on match.")
    args = parser.parse_args()

    roll = process_photo(args.photo, points=args.points)
    if roll:
        print(f"Recognized: {roll} (+{args.points} points)")
    else:
        print("No match found.")
