"""
Diagnostic script to check for missing dependencies and errors
Run this to identify what's causing the error in your attendance system
"""

import sys
import os

# Fix Windows console encoding
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

print("="*60)
print("ATTENDANCE SYSTEM DIAGNOSTIC CHECK")
print("="*60)
print()

# Check Python version
print(f"[OK] Python Version: {sys.version}")
print()

# Check required modules
required_modules = [
    "customtkinter",
    "tkinter",
    "cv2",
    "PIL",
    "numpy",
    "mysql.connector"
]

print("Checking required modules...")
print("-" * 60)

missing_modules = []
for module_name in required_modules:
    try:
        if module_name == "cv2":
            import cv2
            print(f"[OK] OpenCV: {cv2.__version__}")

            # Check for cv2.face module (required for LBPH)
            try:
                _ = cv2.face.LBPHFaceRecognizer_create()
                print(f"  [OK] cv2.face module available (LBPH recognizer OK)")
            except AttributeError:
                print(f"  [ERROR] cv2.face module MISSING!")
                print(f"    FIX: pip uninstall opencv-python")
                print(f"         pip install opencv-contrib-python")
                missing_modules.append("opencv-contrib-python")

        elif module_name == "PIL":
            from PIL import Image, ImageTk
            import PIL
            print(f"[OK] PIL (Pillow): {PIL.__version__}")

        elif module_name == "mysql.connector":
            import mysql.connector
            print(f"[OK] MySQL Connector: {mysql.connector.__version__}")

        elif module_name == "customtkinter":
            import customtkinter as ctk
            print(f"[OK] CustomTkinter: {ctk.__version__}")

        elif module_name == "numpy":
            import numpy as np
            print(f"[OK] NumPy: {np.__version__}")

        elif module_name == "tkinter":
            import tkinter
            print(f"[OK] Tkinter: {tkinter.TkVersion}")

    except ImportError as e:
        print(f"[ERROR] {module_name}: NOT FOUND")
        print(f"  Error: {e}")
        missing_modules.append(module_name)

print()
print("-" * 60)

# Check required files
print("\nChecking required files...")
print("-" * 60)

script_dir = os.path.dirname(os.path.abspath(__file__))
required_files = [
    "haarcascade_frontalface_default.xml",
    "haarcascade_smile.xml",
    "haarcascade_eye.xml",
    "deploy.prototxt",
    "res10_300x300_ssd_iter_140000.caffemodel"
]

missing_files = []
for filename in required_files:
    filepath = os.path.join(script_dir, filename)
    if os.path.exists(filepath):
        size_mb = os.path.getsize(filepath) / (1024 * 1024)
        print(f"[OK] {filename} ({size_mb:.2f} MB)")
    else:
        print(f"[ERROR] {filename}: NOT FOUND")
        missing_files.append(filename)

# Check classifier
classifier_path = os.path.join(script_dir, "classifier.xml")
if os.path.exists(classifier_path):
    size_kb = os.path.getsize(classifier_path) / 1024
    print(f"[OK] classifier.xml ({size_kb:.2f} KB)")
else:
    print(f"[WARNING] classifier.xml: NOT FOUND (need to train first)")

# Check data folder
data_dir = os.path.join(script_dir, "data")
if os.path.exists(data_dir):
    image_count = len([f for f in os.listdir(data_dir) if f.endswith('.jpg')])
    print(f"[OK] data folder exists ({image_count} images)")
else:
    print(f"[WARNING] data folder: NOT FOUND (will be created when needed)")

print()
print("=" * 60)
print("SUMMARY")
print("=" * 60)

if missing_modules:
    print("\n[WARNING] MISSING MODULES DETECTED:")
    print("\nRun these commands to install missing modules:\n")

    if "opencv-contrib-python" in missing_modules:
        print("pip uninstall opencv-python")
        print("pip install opencv-contrib-python")

    for module in missing_modules:
        if module == "opencv-contrib-python":
            continue
        elif module == "customtkinter":
            print(f"pip install {module}")
        elif module == "PIL":
            print("pip install Pillow")
        elif module == "mysql.connector":
            print("pip install mysql-connector-python")
        elif module == "cv2":
            print("pip install opencv-contrib-python")
        else:
            print(f"pip install {module}")
else:
    print("\n[OK] All required modules are installed!")

if missing_files:
    print("\n[WARNING] MISSING FILES DETECTED:")
    for f in missing_files:
        print(f"  - {f}")
    print("\nThese files should be in the Attendance_System folder.")
else:
    print("\n[OK] All required model files are present!")

print("\n" + "=" * 60)
print("NEXT STEPS:")
print("=" * 60)

if missing_modules or missing_files:
    print("\n1. Install missing modules (see commands above)")
    print("2. Download missing model files if needed")
    print("3. Run main.py again")
else:
    print("\n[OK] System looks good! If you still have errors:")
    print("  1. Make sure MySQL is running")
    print("  2. Check database credentials in the code")
    print("  3. Train the model if classifier.xml is missing")
    print("  4. Share the exact error message for further help")

print("\n" + "=" * 60)
