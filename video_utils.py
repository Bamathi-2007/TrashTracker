"""Face recognition utilities for images and videos using DeepFace and OpenCV."""

import os

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
VIDEO_EXTENSIONS = {".mp4", ".avi", ".mov", ".mkv", ".webm"}


def _default_verifier(target, reference_path):
    """Run DeepFace verification between a target image/frame and a reference image."""
    from deepface import DeepFace

    result = DeepFace.verify(target, reference_path, enforce_detection=False)
    return bool(result.get("verified"))


def is_video_file(filename):
    """Return True if filename has a supported video extension."""
    return os.path.splitext(filename.lower())[1] in VIDEO_EXTENSIONS


def is_image_file(filename):
    """Return True if filename has a supported image extension."""
    return os.path.splitext(filename.lower())[1] in IMAGE_EXTENSIONS


def recognize_face_in_frame(frame_or_path, known_faces, verifier=None):
    """Match a single image path or video frame against known (username, image_path) pairs."""
    verify_fn = verifier or _default_verifier
    for roll, img_path in known_faces:
        try:
            if verify_fn(frame_or_path, img_path):
                return roll
        except Exception as exc:
            print(f"Error comparing with {roll}: {exc}")
    return None


def recognize_faces_in_video(video_path, known_faces, frame_interval=30, verifier=None):
    """Sample frames from a video and return a set of recognized student roll numbers."""
    if not os.path.exists(video_path):
        raise FileNotFoundError(f"Video file not found: {video_path}")

    import cv2

    cap = cv2.VideoCapture(video_path)
    matched_rolls = set()
    frame_count = 0

    try:
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break
            if frame_count % frame_interval == 0:
                roll = recognize_face_in_frame(frame, known_faces, verifier=verifier)
                if roll:
                    matched_rolls.add(roll)
            frame_count += 1
    finally:
        cap.release()

    return matched_rolls
