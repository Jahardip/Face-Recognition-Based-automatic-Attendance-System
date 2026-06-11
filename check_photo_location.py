"""Check where photos are saved"""
import os

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(SCRIPT_DIR, "data")

print("=" * 60)
print("PHOTO STORAGE LOCATION")
print("=" * 60)
print(f"\nScript Directory: {SCRIPT_DIR}")
print(f"\nData Directory: {DATA_DIR}")
print(f"\nData folder exists: {os.path.exists(DATA_DIR)}")

if os.path.exists(DATA_DIR):
    files = [f for f in os.listdir(DATA_DIR) if f.startswith("user.") and f.endswith(".jpg")]
    print(f"\nTotal photos in data folder: {len(files)}")

    # Group by student ID
    students = {}
    for f in files:
        parts = f.split(".")
        if len(parts) >= 3:
            student_id = parts[1]
            students[student_id] = students.get(student_id, 0) + 1

    print("\nPhotos per student:")
    for sid, count in sorted(students.items()):
        print(f"  Student ID {sid}: {count} photos")

    print(f"\nFull path to open in Explorer:")
    print(f"  {DATA_DIR}")
else:
    print("\nData folder does NOT exist yet. It will be created when you take the first photo sample.")

print("\n" + "=" * 60)
