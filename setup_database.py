# Database setup script - creates necessary tables
import mysql.connector
from tkinter import messagebox

def setup_database():
    """Create necessary database tables if they don't exist"""
    try:
        # Connect to MySQL
        conn = mysql.connector.connect(
            host="localhost",
            username="root",
            password="jahardipmysql@123"
        )
        cursor = conn.cursor()

        # Create database if not exists
        cursor.execute("CREATE DATABASE IF NOT EXISTS face_recognizer")
        cursor.execute("USE face_recognizer")

        # Create student table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS student (
                Student_id INT PRIMARY KEY,
                Name VARCHAR(100),
                Division VARCHAR(50),
                Roll VARCHAR(50),
                Gender VARCHAR(20),
                Dob VARCHAR(50),
                Email VARCHAR(100),
                Phone VARCHAR(50),
                Address TEXT,
                Teacher VARCHAR(100),
                PhotoSample INT,
                Dep VARCHAR(100)
            )
        """)

        # Create attendance table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS attendance (
                id INT AUTO_INCREMENT PRIMARY KEY,
                Student_id INT,
                Roll VARCHAR(50),
                Name VARCHAR(100),
                Department VARCHAR(100),
                Time VARCHAR(20),
                Date VARCHAR(50),
                Status VARCHAR(20),
                FOREIGN KEY (Student_id) REFERENCES student(Student_id)
            )
        """)

        conn.commit()
        conn.close()

        print("✓ Database setup completed successfully!")
        print("✓ Tables created: student, attendance")
        return True

    except Exception as e:
        print(f"✗ Database setup failed: {str(e)}")
        return False

if __name__ == "__main__":
    setup_database()
