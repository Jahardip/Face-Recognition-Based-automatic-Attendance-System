# Quick training script with optimal settings
import os
import sys
import cv2
import numpy as np
from PIL import Image

# Fix Windows console encoding
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(SCRIPT_DIR, "data")
CLASSIFIER_PATH = os.path.join(SCRIPT_DIR, "classifier.xml")

print("="*60)
print("TRAINING WITH OPTIMAL SETTINGS")
print("="*60)

faces = []
ids = []

# Get all image paths and group by student ID for balanced training
from collections import defaultdict
all_image_paths = [os.path.join(DATA_DIR, f) for f in os.listdir(DATA_DIR) if f.endswith('.jpg')]

# Group images by student ID
student_images = defaultdict(list)
for img_path in all_image_paths:
    try:
        student_id = int(os.path.basename(img_path).split('.')[1])
        student_images[student_id].append(img_path)
    except:
        continue

# Use ALL images per student
image_paths = []
for student_id in sorted(student_images.keys()):
    images = sorted(student_images[student_id])  # ALL images per student
    image_paths.extend(images)

print(f"\nTraining with {len(student_images)} students ({len(image_paths)} total images):")
for sid in sorted(student_images.keys()):
    count = len([p for p in image_paths if f".{sid}." in p])
    print(f"  Student {sid}: {count} images")

for img_path in image_paths:
    try:
        # Load image
        img = Image.open(img_path).convert('L')
        img_np = np.array(img, 'uint8')

        # IMPORTANT: Resize to 100x100 for small classifier
        img_resized = cv2.resize(img_np, (100, 100))

        # Get ID from filename
        student_id = int(os.path.split(img_path)[-1].split(".")[1])

        # Simple equalization
        img_eq = cv2.equalizeHist(img_resized)

        faces.append(img_eq)
        ids.append(student_id)

    except Exception as e:
        print(f"Skipping {os.path.basename(img_path)}: {e}")
        continue

print(f"[OK] Processed {len(faces)} images")

# Create recognizer with OPTIMIZED parameters for small file size
recognizer = cv2.face.LBPHFaceRecognizer_create(
    radius=1,
    neighbors=8
)

# Train
print("\nTraining model...")
recognizer.train(faces, np.array(ids))

# Save
recognizer.write(CLASSIFIER_PATH)

# Check file size
size_kb = os.path.getsize(CLASSIFIER_PATH) / 1024
size_mb = size_kb / 1024

print(f"\n[OK] Training complete!")
print(f"[OK] Classifier saved: {CLASSIFIER_PATH}")
if size_mb < 1:
    print(f"[OK] File size: {size_kb:.2f} KB")
else:
    print(f"[OK] File size: {size_mb:.2f} MB")

print("="*60)
print("\nYou can now run: python main.py")
print("="*60)
