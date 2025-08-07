import os
import mysql.connector
from deepface import DeepFace
# Constants
PHOTO_TO_CHECK = 'uploaded_images/104.jpg'  # Replace this with your photo path
KNOWN_FOLDER = 'uploaded_images' # Folder for known images
DB_HOST = 'localhost'
DB_USER = 'root' # Replace with your MySQL username
DB_PASSWORD = '175369' # Replace with your MySQL password
DB_NAME = 'trash_tracker'
# Connect to MySQL
conn = mysql.connector.connect(
    host=DB_HOST,
    user=DB_USER,
    password=DB_PASSWORD,
    database=DB_NAME
)
cursor = conn.cursor()
# Get known faces from database
def get_known_faces():
    cursor.execute("SELECT id, image_path FROM students")
    return cursor.fetchall()

# Match photo against known faces
def recognize_face(PHOTO_TO_CHECK):
    known_faces = get_known_faces()
    for roll, img_path in known_faces:
        try:
            res=DeepFace.verify(PHOTO_TO_CHECK,img_path)
            if res['verified']:
                return roll
        except Exception as e:
            print(f"Error comparing with {roll}: {e}")
    return None

# Update points if matched
def update_points(id):
    cursor.execute("UPDATE students SET points = points + 1 WHERE id = %s", (id,))
    conn.commit()
    print(f"Points updated for: {id}")

# Main execution
if __name__ == '__main__':
    if not os.path.exists(PHOTO_TO_CHECK):
        print("Input photo not found.")
    else:
        matched_roll = recognize_face(PHOTO_TO_CHECK)
        print(matched_roll)
        if matched_roll:
            update_points(matched_roll)
            print(f"Recognized: {matched_roll}")
        else:
            print("No match found.")


