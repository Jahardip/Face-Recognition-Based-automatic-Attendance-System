# Check database structure
import mysql.connector

try:
    conn = mysql.connector.connect(
        host="localhost",
        username="root",
        password="jahardipmysql@123",
        database="face_recognizer"
    )
    cursor = conn.cursor()

    # Check if attendance table exists
    cursor.execute("SHOW TABLES")
    tables = cursor.fetchall()
    print("Tables in database:")
    for table in tables:
        print(f"  - {table[0]}")

    # Check attendance table structure
    print("\nAttendance table structure:")
    cursor.execute("DESCRIBE attendance")
    columns = cursor.fetchall()
    for col in columns:
        print(f"  {col[0]}: {col[1]}")

    # Check sample data
    print("\nSample attendance records:")
    cursor.execute("SELECT * FROM attendance LIMIT 5")
    records = cursor.fetchall()
    for rec in records:
        print(f"  {rec}")

    conn.close()
    print("\nDatabase check completed!")

except Exception as e:
    print(f"Error: {e}")
