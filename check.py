import cv2
from deepface import DeepFace
import os

# Load known faces
known_faces = []
known_dir = "uploaded_videos"  # Folder with reference images
for img in os.listdir(known_dir):
    path = os.path.join(known_dir, img)
    roll = os.path.splitext(img)[0]
    known_faces.append((roll, path))

# Load video
video_path = "uploaded_videos/104.mp4"  # Replace with your video file path
cap = cv2.VideoCapture(video_path)

matched_rolls = set()

def recognize_face(frame):
    for roll, img_path in known_faces:
        try:
            result = DeepFace.verify(frame, img_path, enforce_detection=False)
            if result["verified"]:
                return roll
        except Exception as e:
            print(f"Error comparing with {roll}: {e}")
    return None

frame_count = 0

while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        break

    if frame_count % 30 == 0:  # Check every 30 frames
        roll = recognize_face(frame)
        if roll:
            matched_rolls.add(roll)
            print(f"Match found: {roll}")
    
    frame_count += 1

cap.release()

if matched_rolls:
    print("Recognized roll numbers:", matched_rolls)
else:
    print("No match found.")