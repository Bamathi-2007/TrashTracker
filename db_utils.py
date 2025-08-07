# db_utils.py
import mysql.connector
from db_config import config

def get_connection():
    return mysql.connector.connect(**config)

def add_points(student_id, points=5):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE students SET points = points + %s WHERE id = %s", (points, student_id))
    conn.commit()
    conn.close()

def get_points(student_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT name, points FROM students WHERE id = %s", (student_id,))
    result = cursor.fetchone()
    conn.close()
    return result
