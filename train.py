# ======================= train.py =======================
# Enhanced training module with improved preprocessing and data augmentation

import os
import sys
import cv2
import numpy as np
from PIL import Image
from tkinter import messagebox
import traceback

# Fix Windows console encoding
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

# Absolute script directory
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(SCRIPT_DIR, "data")
CLASSIFIER_PATH = os.path.join(SCRIPT_DIR, "classifier.xml")

class TrainingModule:
    def __init__(self, parent=None):
        self.parent = parent

    def preprocess_image(self, img_array):
        """
        Enhanced image preprocessing for better recognition accuracy
        - Histogram equalization for consistent lighting
        - Noise reduction
        - Contrast enhancement
        """
        # Apply CLAHE (Contrast Limited Adaptive Histogram Equalization)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        img_enhanced = clahe.apply(img_array)

        # Noise reduction
        img_denoised = cv2.fastNlMeansDenoising(img_enhanced, None, 10, 7, 21)

        # Normalization
        img_normalized = cv2.normalize(img_denoised, None, 0, 255, cv2.NORM_MINMAX)

        return img_normalized

    def augment_image(self, img_array):
        """
        Data augmentation to improve model robustness
        Returns list of augmented images
        """
        augmented = [img_array]  # Original image

        # Slight rotation variations (-5 to +5 degrees)
        for angle in [-5, 5]:
            (h, w) = img_array.shape[:2]
            center = (w // 2, h // 2)
            M = cv2.getRotationMatrix2D(center, angle, 1.0)
            rotated = cv2.warpAffine(img_array, M, (w, h), borderMode=cv2.BORDER_REPLICATE)
            augmented.append(rotated)

        # Brightness variations
        for beta in [-20, 20]:  # Darker and brighter
            adjusted = cv2.convertScaleAbs(img_array, alpha=1.0, beta=beta)
            augmented.append(adjusted)

        # Horizontal flip (mirror)
        flipped = cv2.flip(img_array, 1)
        augmented.append(flipped)

        return augmented

    def run_training(self, use_augmentation=False):
        """
        Train the LBPH recognizer with optimized settings

        Args:
            use_augmentation: Not used anymore - kept for compatibility
        """
        try:
            if not os.path.exists(DATA_DIR):
                messagebox.showerror("Error", "No dataset found. Please collect samples first.", parent=self.parent)
                return

            faces = []
            ids = []
            image_count = 0
            student_count = {}

            # Get all image paths and group by student ID
            all_image_paths = [os.path.join(DATA_DIR, f) for f in os.listdir(DATA_DIR) if f.endswith('.jpg')]

            # Group images by student ID
            from collections import defaultdict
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

            print(f"\nTraining with {len(student_images)} students (using ALL images):")
            for sid in sorted(student_images.keys()):
                count = len([p for p in image_paths if f".{sid}." in p])
                print(f"  Student {sid}: {count} images")

            if len(image_paths) == 0:
                messagebox.showerror("Error", "No images found in data folder.", parent=self.parent)
                return

            print(f"\n{'='*60}")
            print(f"TRAINING - Using {len(image_paths)} total images")
            print(f"(All images per student for best accuracy)")
            print(f"{'='*60}\n")

            # Create progress window to show training progress
            import tkinter as tk
            from tkinter import ttk

            progress_window = tk.Toplevel(self.parent) if self.parent else tk.Tk()
            progress_window.title("Training Progress")
            progress_window.geometry("600x400")

            # Title
            title_label = tk.Label(progress_window, text="Training Model - Processing Images",
                                  font=("Arial", 14, "bold"))
            title_label.pack(pady=10)

            # Image display label
            img_label = tk.Label(progress_window, text="", bg="gray")
            img_label.pack(pady=10)

            # Progress info
            info_label = tk.Label(progress_window, text="Starting...",
                                 font=("Arial", 12))
            info_label.pack(pady=5)

            # Progress bar
            progress_bar = ttk.Progressbar(progress_window, length=500, mode='determinate')
            progress_bar.pack(pady=10)
            progress_bar['maximum'] = len(image_paths)

            # Details label
            details_label = tk.Label(progress_window, text="",
                                    font=("Arial", 10), fg="blue")
            details_label.pack(pady=5)

            progress_window.update()

            for idx, img_path in enumerate(image_paths):
                try:
                    # Load image
                    img = Image.open(img_path).convert('L')
                    img_np = np.array(img, 'uint8')

                    # Filename format: user.<id>.<count>.jpg
                    try:
                        student_id = int(os.path.split(img_path)[-1].split(".")[1])
                    except (IndexError, ValueError):
                        print(f"Skipping invalid filename: {os.path.basename(img_path)}")
                        continue

                    # OPTIMIZED: Resize to 100x100 for small classifier
                    img_resized = cv2.resize(img_np, (100, 100))

                    # Simple histogram equalization
                    img_eq = cv2.equalizeHist(img_resized)

                    # Add to training data
                    faces.append(img_eq)
                    ids.append(student_id)
                    image_count += 1

                    # Track student count
                    if student_id not in student_count:
                        student_count[student_id] = 0
                    student_count[student_id] += 1

                    # Update progress window
                    try:
                        # Display the image being processed
                        display_img = img.resize((200, 200))
                        from PIL import ImageTk
                        photo = ImageTk.PhotoImage(display_img)
                        img_label.config(image=photo)
                        img_label.image = photo  # Keep reference

                        # Update progress info
                        filename = os.path.basename(img_path)
                        info_label.config(text=f"Processing: {filename}")
                        details_label.config(text=f"Student ID: {student_id} | Image {idx + 1}/{len(image_paths)}")

                        # Update progress bar
                        progress_bar['value'] = idx + 1

                        # Update window
                        progress_window.update()

                    except Exception as display_error:
                        print(f"Display error: {display_error}")

                except Exception as e:
                    print(f"⚠️  Error processing {os.path.basename(img_path)}: {e}")
                    continue

            if len(faces) == 0:
                messagebox.showerror("Error", "No valid training data found.", parent=self.parent)
                return

            ids = np.array(ids)

            print(f"\n{'='*60}")
            print(f"TRAINING SUMMARY:")
            print(f"{'='*60}")
            print(f"✓ Total training samples: {image_count}")
            print(f"✓ Unique students: {len(student_count)}")
            for sid, count in sorted(student_count.items()):
                print(f"  - Student ID {sid}: {count} samples")
            print(f"{'='*60}\n")

            # Update progress window for training phase
            info_label.config(text="All images processed! Now training model...")
            details_label.config(text=f"Training with {image_count} images from {len(student_count)} students")
            progress_window.update()

            # Create and train LBPH recognizer with OPTIMIZED parameters
            # radius=1, neighbors=8 for smaller file size
            recognizer = cv2.face.LBPHFaceRecognizer_create(
                radius=1,
                neighbors=8
            )

            print("Training model (fast mode)...\n")
            recognizer.train(faces, ids)

            # Update window
            info_label.config(text="Training complete! Saving model...")
            progress_window.update()

            recognizer.write(CLASSIFIER_PATH)

            # Check file size
            size_kb = os.path.getsize(CLASSIFIER_PATH) / 1024
            size_mb = size_kb / 1024

            print(f"Training completed successfully!")
            print(f"Classifier saved to: {CLASSIFIER_PATH}")
            if size_mb < 1:
                print(f"File size: {size_kb:.2f} KB")
            else:
                print(f"File size: {size_mb:.2f} MB")
            print(f"{'='*60}\n")

            # Close progress window
            progress_window.destroy()

            messagebox.showinfo(
                "Success",
                f"Training completed successfully!\n\n"
                f"Images used: {image_count}\n"
                f"Students trained: {len(student_count)}\n"
                f"Classifier size: {size_kb:.0f} KB\n\n"
                f"Your model is ready to use!",
                parent=self.parent
            )

        except Exception as e:
            print(f"\n{'='*60}")
            print(f"TRAINING ERROR:")
            print(f"{'='*60}")
            traceback.print_exc()
            print(f"{'='*60}\n")
            messagebox.showerror("Training Error", f"Error: {str(e)}", parent=self.parent)
