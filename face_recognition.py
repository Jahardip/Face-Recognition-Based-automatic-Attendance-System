# ======================= face_recognition.py =======================
# Enhanced face recognition module with improved preprocessing

import os
import cv2
import numpy as np
import mysql.connector
from tkinter import messagebox

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DNN_PROTO = os.path.join(SCRIPT_DIR, "deploy.prototxt")
DNN_MODEL = os.path.join(SCRIPT_DIR, "res10_300x300_ssd_iter_140000.caffemodel")
CLASSIFIER_PATH = os.path.join(SCRIPT_DIR, "classifier.xml")
HAAR_PATH = os.path.join(SCRIPT_DIR, "haarcascade_frontalface_default.xml")

class RecognitionModule:
    def __init__(self, parent):
        self.parent = parent

        # Load DNN if available (more accurate)
        self.net = None
        try:
            if os.path.exists(DNN_PROTO) and os.path.exists(DNN_MODEL):
                self.net = cv2.dnn.readNetFromCaffe(DNN_PROTO, DNN_MODEL)
                print("✓ DNN model loaded successfully")
        except Exception as e:
            print(f"⚠️  DNN load failed: {e}")
            self.net = None

        # Haar fallback
        self.face_cascade = cv2.CascadeClassifier(HAAR_PATH)
        if self.face_cascade.empty():
            self.face_cascade = None
            print("⚠️  Haar cascade not loaded")

    def preprocess_face(self, face_roi):
        """
        Apply same preprocessing as training for consistency
        This is critical for accurate recognition
        """
        # CLAHE for contrast enhancement
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        face_enhanced = clahe.apply(face_roi)

        # Noise reduction
        face_denoised = cv2.fastNlMeansDenoising(face_enhanced, None, 10, 7, 21)

        # Normalization
        face_normalized = cv2.normalize(face_denoised, None, 0, 255, cv2.NORM_MINMAX)

        return face_normalized

    def _dnn_detect(self, frame, conf_threshold=0.6):
        """DNN face detection - more accurate than Haar"""
        if self.net is None:
            return []

        (h, w) = frame.shape[:2]
        blob = cv2.dnn.blobFromImage(cv2.resize(frame, (300, 300)), 1.0,
                                     (300, 300), (104.0, 177.0, 123.0))
        self.net.setInput(blob)
        detections = self.net.forward()

        boxes = []
        for i in range(0, detections.shape[2]):
            confidence = float(detections[0, 0, i, 2])
            if confidence > conf_threshold:
                box = detections[0, 0, i, 3:7] * np.array([w, h, w, h])
                (startX, startY, endX, endY) = box.astype("int")
                startX = max(0, startX)
                startY = max(0, startY)
                endX = min(w - 1, endX)
                endY = min(h - 1, endY)
                boxes.append((startX, startY, endX - startX, endY - startY))
        return boxes

    def _haar_detect(self, gray, minSize=(50, 50)):
        """Haar cascade face detection - fallback"""
        if self.face_cascade is None:
            return []
        faces = self.face_cascade.detectMultiScale(
            gray, scaleFactor=1.1, minNeighbors=6, minSize=minSize
        )
        return faces

    def run_recognition(self):
        """Run face recognition with enhanced preprocessing"""
        try:
            if not os.path.exists(CLASSIFIER_PATH):
                messagebox.showerror("Error", "classifier.xml not found. Train first.", parent=self.parent)
                return

            # Load recognizer with same parameters as training
            recognizer = cv2.face.LBPHFaceRecognizer_create(
                radius=1,
                neighbors=8
            )
            recognizer.read(CLASSIFIER_PATH)

            # Open camera
            cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
            if not cap.isOpened():
                cap = cv2.VideoCapture(0)
            if not cap.isOpened():
                messagebox.showerror("Error", "Cannot open camera.", parent=self.parent)
                return

            # Database connection
            conn = mysql.connector.connect(
                host="localhost",
                username="root",
                password="jahardipmysql@123",
                database="face_recognizer"
            )
            cursor = conn.cursor()

        except Exception as e:
            messagebox.showerror("Initialization Error", str(e), parent=self.parent)
            return

        try:
            window_name = "Face Recognition (Press Q to Exit)"
            cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)

            # Recognition parameters
            STABILITY_FRAMES = 3
            UNKNOWN_THRESHOLD = 80  # Lower = more strict (adjusted for better preprocessing)
            recent_ids = []

            print(f"\n{'='*60}")
            print(f"FACE RECOGNITION STARTED")
            print(f"Detection: {'DNN' if self.net else 'Haar Cascade'}")
            print(f"Threshold: {UNKNOWN_THRESHOLD}")
            print(f"{'='*60}\n")

            while True:
                ret, frame = cap.read()
                if not ret:
                    break

                frame = cv2.flip(frame, 1)
                display = frame.copy()
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

                # Detect faces
                faces = self._dnn_detect(frame) if self.net is not None else []
                if not faces:
                    faces = self._haar_detect(gray)

                for (x, y, w, h) in faces:
                    cv2.rectangle(display, (x, y), (x + w, y + h), (0, 255, 0), 2)

                    try:
                        # Extract and preprocess face ROI
                        face_roi = gray[y:y + h, x:x + w]
                        face_roi = cv2.resize(face_roi, (100, 100))  # Match training size

                        # Simple equalization (match training)
                        face_roi = cv2.equalizeHist(face_roi)

                    except Exception:
                        continue

                    try:
                        id_pred, distance = recognizer.predict(face_roi)
                        print(f"Predicted ID: {id_pred}, Distance: {distance:.2f}")
                    except Exception:
                        continue

                    if distance > UNKNOWN_THRESHOLD:
                        cv2.putText(display, "UNKNOWN", (x, y - 10),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 255), 2)
                        cv2.putText(display, f"Dist: {distance:.1f}", (x, y - 35),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
                        recent_ids.clear()
                        continue

                    recent_ids.append(id_pred)
                    if len(recent_ids) > STABILITY_FRAMES:
                        recent_ids.pop(0)

                    stable_id = max(set(recent_ids), key=recent_ids.count)
                    stable_count = recent_ids.count(stable_id)

                    if stable_count < STABILITY_FRAMES:
                        cv2.putText(display, "SCANNING...", (x, y - 10),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
                        cv2.putText(display, f"{stable_count}/{STABILITY_FRAMES}", (x, y - 35),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
                        continue

                    # Fetch student info
                    cursor.execute("SELECT Name, Roll, Dep FROM student WHERE Student_id=%s", (str(stable_id),))
                    row = cursor.fetchone()

                    if row:
                        name, roll, dep = row
                        cv2.putText(display, f"Name: {name}", (x, y - 70),
                                    cv2.FONT_HERSHEY_COMPLEX, 0.8, (0, 255, 0), 2)
                        cv2.putText(display, f"Roll: {roll}", (x, y - 40),
                                    cv2.FONT_HERSHEY_COMPLEX, 0.8, (0, 255, 0), 2)
                        cv2.putText(display, f"Dep: {dep}", (x, y - 10),
                                    cv2.FONT_HERSHEY_COMPLEX, 0.8, (0, 255, 0), 2)
                        cv2.putText(display, f"Confidence: {100 - distance:.1f}%", (x, y + h + 25),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
                        print(f"✓ Recognized: {name} (ID: {stable_id}, Confidence: {100 - distance:.1f}%)")
                    else:
                        cv2.putText(display, "NOT IN DATABASE", (x, y - 10),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 165, 255), 2)

                cv2.imshow(window_name, display)
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break

        except Exception as e:
            messagebox.showerror("Runtime Error", str(e), parent=self.parent)

        finally:
            cap.release()
            cv2.destroyAllWindows()
            try:
                conn.close()
            except:
                pass
            print(f"\n{'='*60}")
            print(f"FACE RECOGNITION STOPPED")
            print(f"{'='*60}\n")
