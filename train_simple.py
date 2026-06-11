# Simple training without CLAHE to avoid file bloat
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
print("SIMPLE TRAINING - No augmentation, basic preprocessing")
print("="*60)

faces = []
ids = []

# Get all images
image_paths = [os.path.join(DATA_DIR, f) for f in os.listdir(DATA_DIR) if f.endswith('.jpg')]

print(f"\nProcessing {len(image_paths)} images...")

for img_path in image_paths:
    try:
        # Load image
        img = Image.open(img_path).convert('L')
        img_np = np.array(img, 'uint8')

        # Get ID from filename
        student_id = int(os.path.split(img_path)[-1].split(".")[1])

        # Simple histogram equalization only
        img_eq = cv2.equalizeHist(img_np)

        faces.append(img_eq)
        ids.append(student_id)

    except Exception as e:
        print(f"Skipping {os.path.basename(img_path)}: {e}")
        continue

print(f"✓ Processed {len(faces)} images")

# Create recognizer
recognizer = cv2.face.LBPHFaceRecognizer_create(radius=2, neighbors=16, grid_x=8, grid_y=8)

# Train
print("\nTraining model...")
recognizer.train(faces, np.array(ids))

# Save
recognizer.write(CLASSIFIER_PATH)

# Check file size
size_kb = os.path.getsize(CLASSIFIER_PATH) / 1024
print(f"\n✓ Training complete!")
print(f"✓ Classifier saved: {CLASSIFIER_PATH}")
print(f"✓ File size: {size_kb:.2f} KB")
print("="*60)
