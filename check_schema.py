import mysql.connector

# Database config
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': 'jahardipmysql@123',
    'database': 'face_recognizer'
}

try:
    conn = mysql.connector.connect(**DB_CONFIG)
    cursor = conn.cursor()

    # Get table structure
    cursor.execute("DESCRIBE student")
    columns = cursor.fetchall()

    print("\n" + "="*60)
    print("STUDENT TABLE SCHEMA:")
    print("="*60)
    for col in columns:
        print(f"Column: {col[0]:<15} Type: {col[1]:<20} Null: {col[2]}")
    print("="*60 + "\n")

    cursor.close()
    conn.close()

except Exception as e:
    print(f"Error: {e}")
