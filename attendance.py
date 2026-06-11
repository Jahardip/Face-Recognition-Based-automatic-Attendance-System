# ======================= attendance.py =======================

import customtkinter as ctk
from tkinter import ttk, messagebox, filedialog
import cv2
import os
import csv
import threading
import time
import random
from datetime import datetime
import numpy as np
from PIL import Image, ImageTk
import mysql.connector

# ---------------- PATHS ----------------
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CLASSIFIER_PATH = os.path.join(SCRIPT_DIR, "classifier.xml")
HAAR_FACE = os.path.join(SCRIPT_DIR, "haarcascade_frontalface_default.xml")
HAAR_SMILE = os.path.join(SCRIPT_DIR, "haarcascade_smile.xml")
HAAR_EYE = os.path.join(SCRIPT_DIR, "haarcascade_eye.xml")
DNN_PROTO = os.path.join(SCRIPT_DIR, "deploy.prototxt")
DNN_MODEL = os.path.join(SCRIPT_DIR, "res10_300x300_ssd_iter_140000.caffemodel")

# ---------------- CONSTANTS ----------------
FACE_SIZE = (160, 160)
CONF_THRESHOLD = 80  # Lowered for better preprocessing (80 works better with CLAHE)
STABLE_FRAMES = 3  # Reduced for faster recognition
LIVENESS_WAIT_TIME = 12.0
FRAME_CHECK_INTERVAL = 3
MOTION_THRESHOLD = 1000  # Lower = more sensitive (1000 is very lenient)
ENABLE_ANTI_SPOOFING = False  # Set to True to enable photo/video detection
UI_FPS = 30

# =============================================================
class Attendance(ctk.CTkFrame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller

        # ---------------- STATE ----------------
        self.state = "SEARCHING"
        self.running = False

        self.stable_ids = []
        self.current_sid = None
        self.current_name = None
        self.current_roll = None
        self.current_dep = None

        self.liveness_task = None
        self.liveness_start_time = None
        self.last_face_time = None

        self.marked_ids = set()
        self.all_student_ids = set()

        # Frame difference for liveness
        self.prev_frame = None
        self.motion_detected = False

        # ---------------- VARIABLES ----------------
        self.var_id = ctk.StringVar()
        self.var_roll = ctk.StringVar()
        self.var_name = ctk.StringVar()
        self.var_dep = ctk.StringVar()
        self.var_subject = ctk.StringVar()
        self.var_date = ctk.StringVar(value=datetime.now().strftime("%Y-%m-%d"))

        # ---------------- MODELS ----------------
        # DNN face detector (faster and more accurate)
        self.net = None
        try:
            if os.path.exists(DNN_PROTO) and os.path.exists(DNN_MODEL):
                self.net = cv2.dnn.readNetFromCaffe(DNN_PROTO, DNN_MODEL)
        except Exception as e:
            print("DNN load failed:", e)
            self.net = None

        # Haar cascade fallback
        self.face_cascade = cv2.CascadeClassifier(HAAR_FACE)
        if self.face_cascade.empty():
            self.face_cascade = None

        if os.path.exists(HAAR_SMILE):
            self.smile_cascade = cv2.CascadeClassifier(HAAR_SMILE)
        else:
            self.smile_cascade = None

        if os.path.exists(HAAR_EYE):
            self.eye_cascade = cv2.CascadeClassifier(HAAR_EYE)
        else:
            self.eye_cascade = None

        if os.path.exists(CLASSIFIER_PATH):
            # Use SAME parameters as training for consistency
            self.recognizer = cv2.face.LBPHFaceRecognizer_create(
                radius=1, neighbors=8
            )
            self.recognizer.read(CLASSIFIER_PATH)
        else:
            self.recognizer = None
            messagebox.showwarning("Warning", "Classifier not found. Please train the model first.")

        # ---------------- UI ----------------
        self._build_ui()

        # Liveness is auto-triggered on recognition (no SPACE needed)

        # R key binding for retry
        self.bind("r", self._on_retry)
        self.bind("R", self._on_retry)
        self.controller.bind("r", self._on_retry)
        self.controller.bind("R", self._on_retry)

        # Ensure focus
        self.after(200, lambda: self.controller.focus_force())
        self.after(400, lambda: self.focus_force())

    # =========================================================
    def preprocess_face(self, face_roi):
        """
        Apply SAME preprocessing as training for consistency
        This dramatically improves recognition accuracy
        """
        # CLAHE for contrast enhancement
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        face_enhanced = clahe.apply(face_roi)

        # Noise reduction
        face_denoised = cv2.fastNlMeansDenoising(face_enhanced, None, 10, 7, 21)

        # Normalization
        face_normalized = cv2.normalize(face_denoised, None, 0, 255, cv2.NORM_MINMAX)

        return face_normalized

    # =========================================================
    def _on_space(self, event=None):
        """Trigger liveness detection when space is pressed"""
        _ = event  # Mark as intentionally unused
        if self.running and self.state == "RECOGNIZED":
            print("SPACEBAR PRESSED - Starting liveness check")  # Debug
            self.state = "LIVENESS_CHECK"
            self.liveness_task = self._get_random_task()
            self.liveness_start_time = time.time()
            self.last_face_time = time.time()
            self.liveness_need_baseline = True  # Capture baseline on next camera frame
        return "break"  # Prevent event from propagating

    # =========================================================
    def _on_retry(self, event=None):
        """Allow student to retry after being marked absent"""
        _ = event  # Mark as intentionally unused
        if not self.running:
            return "break"

        # Remove student from marked_ids to allow retry
        if hasattr(self, 'current_sid') and self.current_sid in self.marked_ids:
            print(f"RETRY PRESSED - Removing {self.current_sid} from marked list")
            self.marked_ids.remove(self.current_sid)

            # Remove the last entry from the table if it matches this student
            children = self.table.get_children()
            if children:
                last_item = children[-1]
                values = self.table.item(last_item)['values']
                if values and values[0] == self.current_sid:
                    self.table.delete(last_item)
                    print(f"Removed attendance record for {self.current_name}")

            # Reset state
            self.state = "SEARCHING"
            self.stable_ids.clear()
            if hasattr(self, 'initial_face_x'):
                delattr(self, 'initial_face_x')
                delattr(self, 'initial_face_y')

            print(f"Student {self.current_name} can retry now!")
        return "break"

    # =========================================================
    def _get_random_task(self):
        """Get a random liveness task"""
        tasks = ["SMILE", "LOOK_LEFT", "LOOK_RIGHT"]
        return random.choice(tasks)

    # =========================================================
    def _dnn_detect(self, frame, conf_threshold=0.5):
        """DNN-based face detection (faster)"""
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

    def _haar_detect(self, gray, minSize=(40, 40)):
        """Haar cascade face detection (fallback)"""
        if self.face_cascade is None:
            return []
        faces = self.face_cascade.detectMultiScale(
            gray, scaleFactor=1.05, minNeighbors=5, minSize=minSize
        )
        return faces

    # =========================================================
    def _build_ui(self):
        main = ctk.CTkFrame(self)
        main.pack(fill="both", expand=True, padx=12, pady=12)

        left = ctk.CTkFrame(main, width=320)
        left.pack(side="left", fill="y", padx=8)

        right = ctk.CTkFrame(main)
        right.pack(side="right", fill="both", expand=True, padx=8)

        ctk.CTkLabel(left, text="Attendance", font=("Helvetica", 16, "bold")).pack(pady=10)

        for label, var in [
            ("Subject", self.var_subject),
            ("Date", self.var_date),
            ("Student ID", self.var_id),
            ("Roll", self.var_roll),
            ("Name", self.var_name),
            ("Department", self.var_dep)
        ]:
            ctk.CTkLabel(left, text=label).pack(anchor="w")
            ctk.CTkEntry(left, textvariable=var).pack(fill="x", pady=3)

        ctk.CTkButton(left, text="Start Attendance",
                      fg_color="green",
                      command=self.start_attendance).pack(fill="x", pady=6)

        ctk.CTkButton(left, text="Stop Attendance",
                      fg_color="red",
                      command=self.stop_attendance).pack(fill="x", pady=4)

        # Instruction label for spacebar
        instruction_label = ctk.CTkLabel(
            left,
            text="Liveness check starts\nautomatically on recognition",
            font=("Helvetica", 12, "bold"),
            text_color="yellow"
        )
        instruction_label.pack(pady=10)

        ctk.CTkButton(left, text="Reset", command=self.reset_attendance).pack(fill="x", pady=4)
        ctk.CTkButton(left, text="Load from Database", command=self.load_from_database, fg_color="#1f6feb").pack(fill="x", pady=4)
        ctk.CTkButton(left, text="Import CSV", command=self.import_csv).pack(fill="x", pady=4)
        ctk.CTkButton(left, text="Export CSV", command=self.export_csv, fg_color="#238636").pack(fill="x", pady=4)
        ctk.CTkButton(left, text="Edit Selected", command=self.edit_selected).pack(fill="x", pady=4)
        ctk.CTkButton(left, text="Back to Dashboard",
                      command=lambda: self.controller.show_frame("DashboardFrame")).pack(fill="x", pady=4)

        self.camera_label = ctk.CTkLabel(right, text="")
        self.camera_label.pack(pady=5)

        self.table = ttk.Treeview(
            right,
            columns=("id", "roll", "name", "dep", "time", "date", "status"),
            show="headings"
        )
        for col in self.table["columns"]:
            self.table.heading(col, text=col.upper())
            self.table.column(col, width=110)

        self.table.pack(fill="both", expand=True)
        self.table.bind("<<TreeviewSelect>>", self.get_cursor)

    # =========================================================
    def start_attendance(self):
        if not self.var_subject.get().strip():
            messagebox.showerror("Error", "Enter subject first")
            return
        if self.running:
            return

        if not self.recognizer:
            messagebox.showerror("Error", "Classifier not found. Please train the model first.")
            return

        # Load all student IDs from database
        self.load_all_students()

        self.running = True
        threading.Thread(target=self._camera_loop, daemon=True).start()

    def stop_attendance(self):
        """Stop attendance camera"""
        self.running = False
        self.camera_label.configure(image="")

        # Ask user if they want to mark remaining students as absent
        if self.all_student_ids and len(self.marked_ids) < len(self.all_student_ids):
            response = messagebox.askyesno(
                "Mark Absent Students",
                f"Marked: {len(self.marked_ids)} students\n"
                f"Remaining: {len(self.all_student_ids) - len(self.marked_ids)} students\n\n"
                "Mark remaining students as absent?",
                parent=self
            )
            if response:
                self.mark_absent_students()

    def reset_attendance(self):
        self.running = False
        self.state = "SEARCHING"
        self.stable_ids.clear()
        self.marked_ids.clear()
        self.all_student_ids.clear()
        self.table.delete(*self.table.get_children())
        self.camera_label.configure(image="")

    # =========================================================
    def load_all_students(self):
        """Load all student IDs from database"""
        try:
            conn = mysql.connector.connect(
                host="localhost",
                username="root",
                password="jahardipmysql@123",
                database="face_recognizer"
            )
            cursor = conn.cursor()
            cursor.execute("SELECT Student_id FROM student")
            rows = cursor.fetchall()

            self.all_student_ids = {int(row[0]) for row in rows}

            cursor.close()
            conn.close()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load students: {e}")

    def mark_absent_students(self):
        """Mark students who didn't appear as absent"""
        absent_students = self.all_student_ids - self.marked_ids

        if not absent_students:
            return

        try:
            conn = mysql.connector.connect(
                host="localhost",
                username="root",
                password="jahardipmysql@123",
                database="face_recognizer"
            )
            cursor = conn.cursor()

            t = datetime.now().strftime("%H:%M:%S")
            date = self.var_date.get()

            for sid in absent_students:
                cursor.execute(
                    "SELECT Name, Roll, Dep FROM student WHERE Student_id=%s",
                    (str(sid),)
                )
                row = cursor.fetchone()
                if row:
                    name, roll, dep = row
                    record = [sid, roll, name, dep, t, date, "Absent"]
                    self.table.insert("", "end", values=record)

                    # Save to attendance database
                    cursor.execute(
                        "INSERT INTO attendance (Student_id, Roll, Name, Department, Time, Date, Status) VALUES (%s, %s, %s, %s, %s, %s, %s)",
                        (sid, roll, name, dep, t, date, "Absent")
                    )

            conn.commit()
            cursor.close()
            conn.close()

            messagebox.showinfo("Info", f"Marked {len(absent_students)} students as absent")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to mark absent: {e}")

    # =========================================================
    def _camera_loop(self):
        # Use CAP_DSHOW for Windows to prevent flickering
        cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        if not cap.isOpened():
            cap = cv2.VideoCapture(0)

        try:
            conn = mysql.connector.connect(
                host="localhost",
                username="root",
                password="jahardipmysql@123",
                database="face_recognizer"
            )
            cursor = conn.cursor()

            frame_count = 0

            while self.running:
                ret, frame = cap.read()
                if not ret:
                    continue

                frame = cv2.flip(frame, 1)
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                gray = cv2.equalizeHist(gray)

                # Capture baseline frame at start of head-turn liveness challenge
                if getattr(self, 'liveness_need_baseline', False):
                    self.liveness_start_frame = frame.copy()  # Raw BGR, no equalization
                    self.liveness_need_baseline = False
                    print(f"Baseline captured for {self.liveness_task}")

                # During head-turn liveness: force Haar-only (DNN detects turned faces, Haar doesn't)
                head_turn_liveness = (self.state == "LIVENESS_CHECK" and
                                      self.liveness_task in ["LOOK_LEFT", "LOOK_RIGHT"])
                if head_turn_liveness:
                    faces = self._haar_detect(gray)
                else:
                    faces = self._dnn_detect(frame) if self.net is not None else []
                    if not faces:
                        faces = self._haar_detect(gray)

                frame_count += 1

                # Anti-spoofing: Check for motion every few frames (if enabled)
                if ENABLE_ANTI_SPOOFING and frame_count % FRAME_CHECK_INTERVAL == 0:
                    self.motion_detected = self._check_motion(gray)
                else:
                    self.motion_detected = True  # Always pass if disabled

                # ---------------- SEARCHING ----------------
                if self.state == "SEARCHING":
                    cv2.putText(frame, "SEARCHING FACE...", (20, 40),
                                cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 255), 2)

                # Reset if no face detected
                if len(faces) == 0:
                    if self.state == "LIVENESS_CHECK" and self.liveness_task in ["LOOK_LEFT", "LOOK_RIGHT"]:
                        pass  # face disappearing is expected — head-turn check below handles it
                    elif self.state in ["RECOGNIZED", "LIVENESS_CHECK"]:
                        print("No face detected - resetting to SEARCHING")
                        self.state = "SEARCHING"
                        self.stable_ids.clear()

                recognized_any = False
                for (x, y, w, h) in faces:
                    # Draw rectangle for all detected faces
                    cv2.rectangle(frame, (x, y), (x+w, y+h), (255, 0, 0), 2)
                    try:
                        face_roi = gray[y:y+h, x:x+w]
                        face_roi = cv2.resize(face_roi, (100, 100))  # Match training size

                        # Simple equalization (match training)
                        face_roi = cv2.equalizeHist(face_roi)
                    except Exception:
                        continue

                    sid, dist = self.recognizer.predict(face_roi)

                    # Debug: print recognition results
                    print(f"Recognized ID: {sid}, Distance: {dist:.2f} (threshold: {CONF_THRESHOLD})")

                    if dist > CONF_THRESHOLD:
                        print(f"  -> Rejected (distance too high)")
                        # Show UNKNOWN for unrecognized faces
                        cv2.putText(frame, "UNKNOWN", (x, y-10),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
                        cv2.putText(frame, f"Dist: {dist:.1f}", (x, y+h+25),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
                        continue

                    recognized_any = True

                    # ---------- STABILIZATION ----------
                    if self.state == "SEARCHING":
                        self.stable_ids.append(sid)
                        if len(self.stable_ids) > STABLE_FRAMES:
                            self.stable_ids.pop(0)

                        if self.stable_ids.count(sid) == STABLE_FRAMES:
                            cursor.execute(
                                "SELECT Name, Roll, Dep FROM student WHERE Student_id=%s",
                                (str(sid),)
                            )
                            row = cursor.fetchone()
                            if row:
                                self.current_sid = sid
                                self.current_name, self.current_roll, self.current_dep = row

                                # Check if already marked
                                if self.current_sid in self.marked_ids:
                                    cv2.putText(frame, f"ALREADY MARKED!", (x, y-70),
                                                cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 165, 255), 2)
                                    cv2.putText(frame, f"Name: {self.current_name}", (x, y-40),
                                                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 165, 0), 2)
                                    cv2.putText(frame, f"Roll: {self.current_roll}", (x, y-10),
                                                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 165, 0), 2)
                                    cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 165, 255), 2)
                                    self._update_camera(frame)
                                    time.sleep(2)
                                    self.stable_ids.clear()
                                    continue
                                else:
                                    # Auto-start liveness immediately on recognition
                                    self.state = "LIVENESS_CHECK"
                                    self.liveness_task = self._get_random_task()
                                    self.liveness_start_time = time.time()
                                    self.last_face_time = time.time()
                                    self.liveness_need_baseline = True
                                    print(f"Auto-starting liveness for {self.current_name}: {self.liveness_task}")

                    # ---------- LIVENESS CHECK ----------
                    if self.state == "LIVENESS_CHECK":
                        # Check if this is still the same person
                        if sid != self.current_sid:
                            # Different person appeared during liveness check, reset
                            print(f"Different person during liveness check! Expected: {self.current_sid}, Got: {sid}")
                            self.state = "SEARCHING"
                            self.stable_ids.clear()
                            continue

                        self.last_face_time = time.time()
                        elapsed = time.time() - self.liveness_start_time

                        task_passed = False

                        # Store initial face position if not set
                        if not hasattr(self, 'initial_face_x'):
                            self.initial_face_x = x + w // 2
                            self.initial_face_y = y + h // 2

                        face_center_x = x + w // 2
                        face_center_y = y + h // 2

                        # Show name and roll BELOW the face box (always visible)
                        name_y = min(y + h + 25, frame.shape[0] - 50)
                        cv2.putText(frame, f"{self.current_name}  |  {self.current_roll}", (x, name_y),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 255, 0), 2)

                        # Display the task prominently
                        if self.liveness_task == "SMILE":
                            cv2.putText(frame, f"*** SMILE NOW! ***", (50, 100),
                                        cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 255, 255), 3)
                            cv2.putText(frame, f"Time: {int(LIVENESS_WAIT_TIME - elapsed)}s", (50, 150),
                                        cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 0), 2)
                            cv2.putText(frame, f"Open mouth wide!", (50, 350),
                                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)

                            if self.smile_cascade:
                                # Extract lower half of face for smile detection
                                face_lower_half = frame[y+h//2:y+h, x:x+w]
                                gray_roi = cv2.cvtColor(face_lower_half, cv2.COLOR_BGR2GRAY)

                                # Apply histogram equalization for better smile detection
                                gray_roi = cv2.equalizeHist(gray_roi)

                                smiles = self.smile_cascade.detectMultiScale(
                                    gray_roi,
                                    scaleFactor=1.1,
                                    minNeighbors=5,   # Very lenient - even a hint of smile passes
                                    minSize=(15, 15)
                                )
                                if len(smiles) > 0:
                                    cv2.putText(frame, f"SMILE DETECTED!", (50, 200),
                                                cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 255, 0), 3)
                                    task_passed = True
                                else:
                                    cv2.putText(frame, f"Smile wider!", (50, 200),
                                                cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 255, 0), 2)


                        # Mark face rectangle during liveness check
                        cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 255), 3)

                        # Check if task completed
                        if task_passed:
                            # Task passed immediately!
                            cv2.putText(frame, f"TASK PASSED!", (50, 250),
                                        cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 255, 0), 3)
                            cv2.putText(frame, f"MARKED PRESENT", (50, 300),
                                        cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 255, 0), 2)
                            cv2.putText(frame, f"Move away to continue...", (50, 350),
                                        cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 0), 2)
                            self._update_camera(frame)
                            time.sleep(2)

                            # Mark present
                            if self.current_sid not in self.marked_ids:
                                t = datetime.now().strftime("%H:%M:%S")
                                record = [
                                    self.current_sid,
                                    self.current_roll,
                                    self.current_name,
                                    self.current_dep,
                                    t,
                                    self.var_date.get(),
                                    "Present"
                                ]
                                self.table.insert("", "end", values=record)
                                self.marked_ids.add(self.current_sid)

                                # Save to database
                                try:
                                    db_conn = mysql.connector.connect(
                                        host="localhost",
                                        username="root",
                                        password="jahardipmysql@123",
                                        database="face_recognizer"
                                    )
                                    db_cursor = db_conn.cursor()
                                    db_cursor.execute(
                                        "INSERT INTO attendance (Student_id, Roll, Name, Department, Time, Date, Status) VALUES (%s, %s, %s, %s, %s, %s, %s)",
                                        (self.current_sid, self.current_roll, self.current_name, self.current_dep, t, self.var_date.get(), "Present")
                                    )
                                    db_conn.commit()
                                    db_cursor.close()
                                    db_conn.close()
                                    print(f"✓ Saved to database: {self.current_name} marked PRESENT")
                                except Exception as e:
                                    print(f"✗ Database save failed: {e}")

                            # Reset to SEARCHING state to allow next student
                            print(f"Attendance marked PRESENT for {self.current_name}. Ready for next student.")
                            self.state = "SEARCHING"
                            self.stable_ids.clear()
                            if hasattr(self, 'initial_face_x'):
                                delattr(self, 'initial_face_x')
                                delattr(self, 'initial_face_y')
                            if hasattr(self, 'liveness_start_frame'):
                                delattr(self, 'liveness_start_frame')
                            break  # Exit face loop to prevent duplicate marking

                        elif elapsed > LIVENESS_WAIT_TIME:
                            # Time's up - task failed
                            cv2.putText(frame, f"TASK FAILED!", (50, 250),
                                        cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 0, 255), 3)
                            cv2.putText(frame, f"MARKED ABSENT", (50, 300),
                                        cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 255), 2)
                            cv2.putText(frame, f"Press R to retry or move away...", (50, 350),
                                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 0), 2)
                            self._update_camera(frame)
                            time.sleep(2)

                            # Task failed - mark absent
                            if self.current_sid not in self.marked_ids:
                                t = datetime.now().strftime("%H:%M:%S")
                                record = [
                                    self.current_sid,
                                    self.current_roll,
                                    self.current_name,
                                    self.current_dep,
                                    t,
                                    self.var_date.get(),
                                    "Absent"
                                ]
                                self.table.insert("", "end", values=record)
                                self.marked_ids.add(self.current_sid)

                                # Save to database
                                try:
                                    db_conn = mysql.connector.connect(
                                        host="localhost",
                                        username="root",
                                        password="jahardipmysql@123",
                                        database="face_recognizer"
                                    )
                                    db_cursor = db_conn.cursor()
                                    db_cursor.execute(
                                        "INSERT INTO attendance (Student_id, Roll, Name, Department, Time, Date, Status) VALUES (%s, %s, %s, %s, %s, %s, %s)",
                                        (self.current_sid, self.current_roll, self.current_name, self.current_dep, t, self.var_date.get(), "Absent")
                                    )
                                    db_conn.commit()
                                    db_cursor.close()
                                    db_conn.close()
                                    print(f"✓ Saved to database: {self.current_name} marked ABSENT")
                                except Exception as e:
                                    print(f"✗ Database save failed: {e}")

                            # Reset to SEARCHING state to allow retry or next student
                            print(f"Task failed for {self.current_name}. Press R to retry or move away for next student.")
                            self.state = "SEARCHING"
                            self.stable_ids.clear()
                            if hasattr(self, 'initial_face_x'):
                                delattr(self, 'initial_face_x')
                                delattr(self, 'initial_face_y')
                            if hasattr(self, 'liveness_start_frame'):
                                delattr(self, 'liveness_start_frame')
                            break  # Exit face loop to prevent duplicate marking

                    # Draw green rectangle for recognized faces
                    if self.state in ["RECOGNIZED", "LIVENESS_CHECK"]:
                        pass  # Already drawn in state-specific code
                    else:
                        cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 0), 2)

                # ---- HEAD TURN LIVENESS ----
                if self.state == "LIVENESS_CHECK" and self.liveness_task in ["LOOK_LEFT", "LOOK_RIGHT"]:
                    elapsed = time.time() - self.liveness_start_time
                    face_gone_for = time.time() - self.last_face_time

                    label = "LOOK LEFT!" if self.liveness_task == "LOOK_LEFT" else "LOOK RIGHT!"
                    arrow_start = (400, 300) if self.liveness_task == "LOOK_LEFT" else (200, 300)
                    arrow_end   = (100, 300) if self.liveness_task == "LOOK_LEFT" else (500, 300)
                    cv2.putText(frame, f"*** {label} ***", (50, 80), cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 255, 255), 3)
                    cv2.putText(frame, f"Time: {int(LIVENESS_WAIT_TIME - elapsed)}s", (50, 130), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 0), 2)
                    cv2.putText(frame, "Turn head until face disappears", (50, 175), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                    cv2.arrowedLine(frame, arrow_start, arrow_end, (0, 255, 255), 5, tipLength=0.3)

                    if len(faces) > 0:
                        # Draw green box so user can see face is still detected
                        for (fx, fy, fw, fh) in faces:
                            cv2.rectangle(frame, (fx, fy), (fx+fw, fy+fh), (0, 255, 0), 3)
                        cv2.putText(frame, f"Face visible - keep turning...", (50, 215), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 200, 255), 2)
                    else:
                        cv2.putText(frame, f"Face gone: {face_gone_for:.1f}s / 0.5s", (50, 215), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)

                    passed = elapsed > 0.5 and face_gone_for >= 0.5
                    timed_out = elapsed > LIVENESS_WAIT_TIME

                    if passed or timed_out:
                        status = "Present" if passed else "Absent"
                        color  = (0, 255, 0) if passed else (0, 0, 255)
                        msg    = "TURN DETECTED! PASSED!" if passed else "TIME UP! FAILED!"
                        cv2.putText(frame, msg, (50, 260), cv2.FONT_HERSHEY_SIMPLEX, 1.2, color, 3)
                        cv2.putText(frame, f"MARKED {status.upper()}", (50, 305), cv2.FONT_HERSHEY_SIMPLEX, 1.2, color, 2)
                        self._update_camera(frame)
                        time.sleep(2)
                        if self.current_sid and self.current_sid not in self.marked_ids:
                            t = datetime.now().strftime("%H:%M:%S")
                            self.table.insert("", "end", values=[self.current_sid, self.current_roll, self.current_name, self.current_dep, t, self.var_date.get(), status])
                            self.marked_ids.add(self.current_sid)
                            try:
                                db_conn = mysql.connector.connect(host="localhost", username="root", password="jahardipmysql@123", database="face_recognizer")
                                db_cursor = db_conn.cursor()
                                db_cursor.execute("INSERT INTO attendance (Student_id, Roll, Name, Department, Time, Date, Status) VALUES (%s,%s,%s,%s,%s,%s,%s)",
                                    (self.current_sid, self.current_roll, self.current_name, self.current_dep, t, self.var_date.get(), status))
                                db_conn.commit(); db_cursor.close(); db_conn.close()
                                print(f"✓ Marked {status}: {self.current_name} (head turn)")
                            except Exception as e:
                                print(f"✗ DB error: {e}")
                        self.state = "SEARCHING"
                        self.stable_ids.clear()
                        for attr in ['initial_face_x', 'initial_face_y', 'liveness_start_frame', 'liveness_need_baseline']:
                            if hasattr(self, attr): delattr(self, attr)

                self._update_camera(frame)

            cap.release()
            cursor.close()
            conn.close()

            # Clear camera display and reset state
            self.camera_label.configure(image="")
            self.state = "SEARCHING"
            self.stable_ids.clear()
            print("Camera stopped. Ready for next student.")

        except Exception as e:
            messagebox.showerror("Error", f"Camera error: {e}")
            cap.release()
            self.camera_label.configure(image="")

    # =========================================================
    def _check_motion(self, current_frame):
        """Check for motion between frames to detect liveness"""
        if self.prev_frame is None:
            self.prev_frame = current_frame.copy()
            return True

        # Calculate frame difference
        diff = cv2.absdiff(self.prev_frame, current_frame)
        _, thresh = cv2.threshold(diff, 25, 255, cv2.THRESH_BINARY)
        motion_pixels = np.sum(thresh) / 255

        self.prev_frame = current_frame.copy()

        # If enough motion detected, it's likely a live person
        # Lower threshold for more sensitivity (easier to pass)
        is_motion = motion_pixels > MOTION_THRESHOLD

        # Debug: print motion level
        if motion_pixels > 0:
            print(f"Motion pixels: {motion_pixels:.0f} (threshold: {MOTION_THRESHOLD}) - {'LIVE' if is_motion else 'STATIC'}")

        return is_motion

    # =========================================================
    def _update_camera(self, frame):
        """Update camera display without flickering"""
        try:
            # Convert to RGB
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            # Resize
            resized = cv2.resize(rgb_frame, (720, 400), interpolation=cv2.INTER_LINEAR)
            # Convert to PhotoImage
            img = ImageTk.PhotoImage(Image.fromarray(resized))
            # Update label
            self.camera_label.imgtk = img
            self.camera_label.configure(image=img)
        except Exception as e:
            print(f"Camera update error: {e}")

    # =========================================================
    def get_cursor(self, event=None):
        _ = event  # Mark as intentionally unused
        selected = self.table.focus()
        if not selected:
            return
        values = self.table.item(selected, "values")
        if values:
            self.var_id.set(values[0])
            self.var_roll.set(values[1])
            self.var_name.set(values[2])
            self.var_dep.set(values[3])
            self.var_date.set(values[5])

    # =========================================================
    def import_csv(self):
        """Import CSV file and populate table with editable data"""
        file = filedialog.askopenfilename(filetypes=[("CSV Files", "*.csv")])
        if not file:
            return

        try:
            self.table.delete(*self.table.get_children())
            with open(file, newline="", encoding="utf-8") as f:
                reader = csv.reader(f)
                # Skip header if exists
                first_row = next(reader, None)
                if first_row and first_row[0].lower() != "studentid":
                    self.table.insert("", "end", values=first_row)

                for row in reader:
                    if len(row) >= 7:
                        self.table.insert("", "end", values=row)

            messagebox.showinfo("Success", "CSV imported successfully. You can now edit the entries.")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to import CSV: {e}")

    def load_from_database(self):
        """Load ALL attendance records from database into the table"""
        try:
            # Connect to database
            conn = mysql.connector.connect(
                host="localhost",
                username="root",
                password="jahardipmysql@123",
                database="face_recognizer"
            )
            cursor = conn.cursor()

            # Fetch ALL attendance records from database
            cursor.execute("SELECT Student_id, Roll, Name, Department, Time, Date, Status FROM attendance ORDER BY Date DESC, Time DESC")
            rows = cursor.fetchall()

            conn.close()

            if not rows:
                messagebox.showinfo("Info", "No attendance records found in database")
                return

            # Clear current table
            self.table.delete(*self.table.get_children())

            # Load all records into table
            for row in rows:
                self.table.insert("", "end", values=row)

            messagebox.showinfo("Success", f"Loaded {len(rows)} attendance records from database")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to load from database: {e}")

    def export_csv(self):
        """Export ALL attendance data from database to CSV"""
        try:
            # Connect to database
            conn = mysql.connector.connect(
                host="localhost",
                username="root",
                password="jahardipmysql@123",
                database="face_recognizer"
            )
            cursor = conn.cursor()

            # Fetch ALL attendance records from database
            cursor.execute("SELECT Student_id, Roll, Name, Department, Time, Date, Status FROM attendance ORDER BY Date DESC, Time DESC")
            rows = cursor.fetchall()

            conn.close()

            if not rows:
                messagebox.showerror("Error", "No attendance data found in database")
                return

            # Ask where to save
            file = filedialog.asksaveasfilename(
                defaultextension=".csv",
                filetypes=[("CSV Files", "*.csv")],
                initialfile=f"attendance_all_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            )
            if not file:
                return

            # Write to CSV
            with open(file, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(
                    ["StudentID", "Roll", "Name", "Department", "Time", "Date", "Status"]
                )
                writer.writerows(rows)

            messagebox.showinfo("Success", f"Exported {len(rows)} attendance records to:\n{file}")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to export CSV: {e}")

    def edit_selected(self):
        """Edit selected row in the table"""
        selected = self.table.focus()
        if not selected:
            messagebox.showwarning("Warning", "Please select a row to edit")
            return

        values = self.table.item(selected, "values")
        if not values:
            return

        # Create edit dialog
        edit_window = ctk.CTkToplevel(self)
        edit_window.title("Edit Attendance Record")
        edit_window.geometry("400x400")
        edit_window.transient(self)
        edit_window.grab_set()

        fields = ["Student ID", "Roll", "Name", "Department", "Time", "Date", "Status"]
        entries = {}

        for i, (field, value) in enumerate(zip(fields, values)):
            ctk.CTkLabel(edit_window, text=field).grid(row=i, column=0, padx=10, pady=5, sticky="w")

            if field == "Status":
                var = ctk.StringVar(value=value)
                combo = ctk.CTkComboBox(
                    edit_window,
                    values=["Present", "Absent"],
                    variable=var
                )
                combo.grid(row=i, column=1, padx=10, pady=5, sticky="ew")
                entries[field] = var
            else:
                var = ctk.StringVar(value=value)
                entry = ctk.CTkEntry(edit_window, textvariable=var)
                entry.grid(row=i, column=1, padx=10, pady=5, sticky="ew")
                entries[field] = var

        def save_changes():
            new_values = [entries[field].get() for field in fields]
            self.table.item(selected, values=new_values)
            edit_window.destroy()
            messagebox.showinfo("Success", "Record updated successfully")

        ctk.CTkButton(edit_window, text="Save", command=save_changes).grid(
            row=len(fields), column=0, columnspan=2, pady=20
        )

# ======================= END FILE =======================
