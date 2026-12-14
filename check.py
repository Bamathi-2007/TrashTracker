"""CLI utility for recognizing faces in a video and awarding points."""

import argparse
import os

from db_utils import add_points, get_known_faces, init_db, log_recognition
from video_utils import recognize_faces_in_video


def process_video(video_path, points=5, frame_interval=30, db_path=None, verifier=None):
    """Recognize students in a video and award points to each matched student."""
    init_db(db_path=db_path)
    known_faces = get_known_faces(db_path=db_path)
    matched_rolls = recognize_faces_in_video(
        video_path,
        known_faces,
        frame_interval=frame_interval,
        verifier=verifier,
    )
    for roll in matched_rolls:
        add_points(roll, points=points, db_path=db_path)
    log_recognition(
        os.path.basename(video_path),
        "video",
        matched_rolls,
        points if matched_rolls else 0,
        db_path=db_path,
    )
    return matched_rolls


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Recognize student faces from a video.")
    parser.add_argument("video", help="Path to the video file.")
    parser.add_argument("--points", type=int, default=5, help="Points per recognized student.")
    parser.add_argument("--interval", type=int, default=30, help="Frame sampling interval.")
    args = parser.parse_args()

    rolls = process_video(args.video, points=args.points, frame_interval=args.interval)
    if rolls:
        print("Recognized roll numbers:", sorted(rolls))
    else:
        print("No match found.")
