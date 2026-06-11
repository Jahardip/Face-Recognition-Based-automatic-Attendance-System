# Create attendance table
import mysql.connector

try:
    conn = mysql.connector.connect(
        host="localhost",
        username="root",
        password="jahardipmysql@123",
        database="face_recognizer"
    )
    cursor = conn.cursor()

    # Create attendance table (without foreign key to avoid compatibility issues)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS attendance (
            id INT AUTO_INCREMENT PRIMARY KEY,
            Student_id INT,
            Roll VARCHAR(50),
            Name VARCHAR(100),
            Department VARCHAR(100),
            Time VARCHAR(20),
            Date VARCHAR(50),
            Status VARCHAR(20)
        )
    """)

    conn.commit()
    conn.close()

    print("Success! Attendance table created.")
    print("\nTable structure:")
    print("  - id (INT, AUTO_INCREMENT, PRIMARY KEY)")
    print("  - Student_id (INT)")
    print("  - Roll (VARCHAR)")
    print("  - Name (VARCHAR)")
    print("  - Department (VARCHAR)")
    print("  - Time (VARCHAR)")
    print("  - Date (VARCHAR)")
    print("  - Status (VARCHAR)")

except Exception as e:
    print(f"Error: {e}")
