import customtkinter as ctk
from tkinter import ttk, messagebox
import mysql.connector
import cv2
import os
import traceback
import numpy as np

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(SCRIPT_DIR, "data")

class Student(ctk.CTkFrame):
    def __init__(self, parent, controller):
        super().__init__(parent)

        self.controller = controller
        self.configure(fg_color="transparent")

        # Variables - Updated fields
        self.var_std_id = ctk.StringVar()
        self.var_std_name = ctk.StringVar()
        self.var_roll = ctk.StringVar()
        self.var_dep = ctk.StringVar()
        self.var_semester = ctk.StringVar()
        self.var_section = ctk.StringVar()
        self.var_phone = ctk.StringVar()
        self.var_email = ctk.StringVar()
        self.var_gender = ctk.StringVar()
        self.var_dob = ctk.StringVar()
        self.var_radio1 = ctk.StringVar(value="No")
        self.var_search_by = ctk.StringVar(value="Select")
        self.var_search_text = ctk.StringVar()

        # Legacy variables for backward compatibility
        self.var_div = self.var_section
        self.var_course = ctk.StringVar()
        self.var_year = ctk.StringVar()
        self.var_address = ctk.StringVar()
        self.var_teacher = ctk.StringVar()

        COLOR_TEXT = ("#000000", "#E8E0FF")
        COLOR_CARD = ("#FFFFFF", "#3E3557")
        COLOR_CARD_BORDER = ("#D0D0D0", "#4A40D0")

        content_frame = ctk.CTkFrame(self, fg_color="transparent")
        content_frame.pack(fill="both", expand=True, padx=50, pady=20)

        content_frame.grid_columnconfigure(0, minsize=730)
        content_frame.grid_columnconfigure(1, weight=1)
        content_frame.grid_rowconfigure(1, weight=1)

        # Title Bar
        title_frame = ctk.CTkFrame(content_frame, fg_color=COLOR_CARD,
                                   border_width=2, border_color=COLOR_CARD_BORDER)
        title_frame.grid(row=0, column=0, columnspan=2, sticky="ew", pady=15)

        back_btn = ctk.CTkButton(title_frame, text="← Back",
                                 command=lambda: controller.show_frame("DashboardFrame"))
        back_btn.grid(row=0, column=0, padx=10, pady=15)

        title_lbl = ctk.CTkLabel(title_frame,
                                 text="STUDENT MANAGEMENT SYSTEM",
                                 font=("Times New Roman", 32, "bold"),
                                 text_color=COLOR_TEXT)
        title_lbl.grid(row=0, column=1, pady=15)

        # Left Panel
        Left_frame = ctk.CTkFrame(content_frame, fg_color=COLOR_CARD,
                                  border_width=2, border_color=COLOR_CARD_BORDER)
        Left_frame.grid(row=1, column=0, sticky="nsew", padx=(0, 10))
        Left_frame.grid_propagate(False)
        Left_frame.configure(width=730)

        # -----------------------------
        # Student Information Form
        # -----------------------------
        info_frame = ctk.CTkFrame(Left_frame, fg_color="transparent")
        info_frame.pack(pady=10, padx=10, fill="x")

        ctk.CTkLabel(info_frame, text="Student Information",
                     font=("Arial", 15, "bold"), text_color=COLOR_TEXT).grid(
            row=0, column=0, columnspan=4, sticky="w", pady=10)

        # Helper function for text entries
        def entry(label, var, r, c, placeholder=""):
            ctk.CTkLabel(info_frame, text=label, font=("Arial", 12)).grid(row=r, column=c, sticky="w", padx=10, pady=5)
            ent = ctk.CTkEntry(info_frame, textvariable=var, placeholder_text=placeholder)
            ent.grid(row=r, column=c + 1, sticky="ew", padx=10, pady=5)

        # Helper function for dropdowns - click anywhere to open
        def combo_box(label, var, values, r, c):
            ctk.CTkLabel(info_frame, text=label, font=("Arial", 12)).grid(row=r, column=c, sticky="w", padx=10, pady=5)

            # Wrapper frame to capture all clicks
            wrapper = ctk.CTkFrame(info_frame, fg_color="transparent")
            wrapper.grid(row=r, column=c + 1, sticky="ew", padx=10, pady=5)

            cb = ctk.CTkComboBox(wrapper, variable=var, values=values, state="readonly")
            cb.pack(fill="both", expand=True)
            cb.set(values[0])  # Set default

            # Capture all clicks on the wrapper and trigger dropdown
            def on_click(event):
                # Programmatically open the dropdown
                cb._open_dropdown_menu()
                return "break"

            # Bind to wrapper frame
            wrapper.bind("<Button-1>", on_click)

            # Also bind to combobox itself and all its children
            def bind_recursive(widget):
                widget.bind("<Button-1>", on_click)
                for child in widget.winfo_children():
                    bind_recursive(child)

            def apply_bindings():
                try:
                    bind_recursive(cb)
                except:
                    pass

            cb.after(300, apply_bindings)

            return cb

        # Date picker helper function
        def date_picker(label, var, r, c):
            ctk.CTkLabel(info_frame, text=label, font=("Arial", 12)).grid(row=r, column=c, sticky="w", padx=10, pady=5)

            date_frame = ctk.CTkFrame(info_frame, fg_color="transparent")
            date_frame.grid(row=r, column=c + 1, sticky="ew", padx=10, pady=5)

            # Day dropdown (1-31)
            day_var = ctk.StringVar(value="DD")
            day_cb = ctk.CTkComboBox(date_frame, variable=day_var,
                                     values=["DD"] + [str(i).zfill(2) for i in range(1, 32)],
                                     width=70, state="readonly")
            day_cb.pack(side="left", padx=2)

            # Month dropdown
            month_var = ctk.StringVar(value="MM")
            month_cb = ctk.CTkComboBox(date_frame, variable=month_var,
                                       values=["MM"] + [str(i).zfill(2) for i in range(1, 13)],
                                       width=70, state="readonly")
            month_cb.pack(side="left", padx=2)

            # Year dropdown (1990-2015)
            year_var = ctk.StringVar(value="YYYY")
            year_cb = ctk.CTkComboBox(date_frame, variable=year_var,
                                      values=["YYYY"] + [str(i) for i in range(2015, 1989, -1)],
                                      width=90, state="readonly")
            year_cb.pack(side="left", padx=2)

            # Update main variable when any dropdown changes
            def update_date(*args):
                if day_var.get() != "DD" and month_var.get() != "MM" and year_var.get() != "YYYY":
                    var.set(f"{year_var.get()}-{month_var.get()}-{day_var.get()}")

            day_var.trace('w', update_date)
            month_var.trace('w', update_date)
            year_var.trace('w', update_date)

            # Make each date dropdown fully clickable with recursive binding
            for combo in [day_cb, month_cb, year_cb]:
                def setup_clickable(cb=combo):
                    def on_date_click(event, dropdown=cb):
                        dropdown._open_dropdown_menu()
                        return "break"

                    # Recursively bind to all widgets
                    def bind_all(widget):
                        widget.bind("<Button-1>", on_date_click)
                        for child in widget.winfo_children():
                            bind_all(child)

                    try:
                        bind_all(cb)
                    except:
                        pass

                combo.after(300, setup_clickable)

        # Row 1: Name and Roll No
        entry("Name:", self.var_std_name, 1, 0, "Enter full name")
        entry("Roll No:", self.var_roll, 1, 2, "Enter roll number")

        # Row 2: Department and Semester
        combo_box("Department:", self.var_dep,
                  ["Computer Science", "Information Technology", "Electronics", "Mechanical", "Civil", "Other"],
                  2, 0)
        combo_box("Semester:", self.var_semester,
                  ["1", "2", "3", "4", "5", "6"],
                  2, 2)

        # Row 3: Section and Gender
        combo_box("Section:", self.var_section,
                  ["A", "B", "C", "D"],
                  3, 0)
        combo_box("Gender:", self.var_gender,
                  ["Male", "Female", "Other"],
                  3, 2)

        # Row 4: Phone and Email
        entry("Phone Number:", self.var_phone, 4, 0, "10-digit number")
        entry("Email:", self.var_email, 4, 2, "student@example.com")

        # Row 5: Date of Birth (with picker) and Student ID
        date_picker("Date of Birth:", self.var_dob, 5, 0)
        entry("Student ID:", self.var_std_id, 5, 2, "Enter unique ID")

        # Configure grid columns to expand evenly
        for i in range(4):
            info_frame.grid_columnconfigure(i, weight=1)

        # Photo sample choice
        radio_frame = ctk.CTkFrame(Left_frame, fg_color="transparent")
        radio_frame.pack(pady=5, padx=10, fill="x")

        ctk.CTkRadioButton(radio_frame, text="Take Photo Sample",
                           variable=self.var_radio1, value="Yes").grid(row=0, column=0, pady=5)
        ctk.CTkRadioButton(radio_frame, text="No Photo Sample",
                           variable=self.var_radio1, value="No").grid(row=0, column=1, pady=5)

        # Buttons
        bf = ctk.CTkFrame(Left_frame, fg_color="transparent")
        bf.pack(pady=5, padx=10, fill="x")

        ctk.CTkButton(bf, text="Save", command=self.add_data).grid(row=0, column=0, padx=5, sticky="ew")
        ctk.CTkButton(bf, text="Update", command=self.update_data).grid(row=0, column=1, padx=5, sticky="ew")
        ctk.CTkButton(bf, text="Delete", fg_color="#D9534F",
                      hover_color="#C9302C", command=self.delete_data).grid(row=0, column=2, padx=5, sticky="ew")
        ctk.CTkButton(bf, text="Reset", fg_color="#5bc0de",
                      hover_color="#31b0d5", command=self.reset_data).grid(row=0, column=3, padx=5, sticky="ew")

        for i in range(4):
            bf.grid_columnconfigure(i, weight=1)

        # Photo buttons
        photo_frame = ctk.CTkFrame(Left_frame, fg_color="transparent")
        photo_frame.pack(pady=5, padx=10, fill="x")

        ctk.CTkButton(photo_frame, text="Take Photo Sample",
                      command=self.generate_dataset).grid(row=0, column=0, padx=5, sticky="ew")

        # -----------------------------
        # TABLE (Right Panel)
        # -----------------------------
        Right_frame = ctk.CTkFrame(content_frame, fg_color=COLOR_CARD,
                                   border_width=2, border_color=COLOR_CARD_BORDER)
        Right_frame.grid(row=1, column=1, sticky="nsew")

        table_frame = ctk.CTkFrame(Right_frame, fg_color="transparent")
        table_frame.pack(fill="both", expand=True, padx=10, pady=10)

        columns = ("dep", "course", "year", "sem", "id", "name", "div", "roll",
                   "gender", "dob", "email", "phone", "address", "teacher", "photo")

        self.student_table = ttk.Treeview(table_frame, columns=columns, show="headings")
        self.student_table.pack(fill="both", expand=True)

        for col in columns:
            self.student_table.heading(col, text=col.capitalize())
            self.student_table.column(col, width=120)

        self.student_table.bind("<ButtonRelease>", self.get_cursor)

        self.fetch_data()  # Load immediately

    # -----------------------------
    # DATABASE FUNCTIONS
    # -----------------------------

    def add_data(self):
        if (self.var_dep.get() == "Select Department" or
            self.var_std_id.get() == "" or
            self.var_std_name.get() == ""):
            messagebox.showerror("Error", "All fields are required", parent=self)
            return

        try:
            conn = mysql.connector.connect(
                host="localhost", username="root",
                password="jahardipmysql@123", database="face_recognizer")
            cursor = conn.cursor()

            cursor.execute("INSERT INTO student VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                           (self.var_dep.get(), self.var_course.get(), self.var_year.get(),
                            self.var_semester.get(), self.var_std_id.get(),
                            self.var_std_name.get(), self.var_div.get(),
                            self.var_roll.get(), self.var_gender.get(),
                            self.var_dob.get(), self.var_email.get(),
                            self.var_phone.get(), self.var_address.get(),
                            self.var_teacher.get(), self.var_radio1.get()))

            conn.commit()
            self.fetch_data()
            conn.close()
            messagebox.showinfo("Success", "Student added successfully", parent=self)

        except mysql.connector.Error as err:
            messagebox.showerror("Error", str(err), parent=self)

    def fetch_data(self):
        try:
            conn = mysql.connector.connect(
                host="localhost", username="root",
                password="jahardipmysql@123", database="face_recognizer")
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM student")
            rows = cursor.fetchall()

            self.student_table.delete(*self.student_table.get_children())
            for row in rows:
                self.student_table.insert("", "end", values=row)

            conn.close()
        except:
            pass

    def get_cursor(self, event=""):
        cursor_row = self.student_table.focus()
        contents = self.student_table.item(cursor_row)
        data = contents["values"]
        if data:
            (self.var_dep.set(data[0]),
             self.var_course.set(data[1]),
             self.var_year.set(data[2]),
             self.var_semester.set(data[3]),
             self.var_std_id.set(data[4]),
             self.var_std_name.set(data[5]),
             self.var_div.set(data[6]),
             self.var_roll.set(data[7]),
             self.var_gender.set(data[8]),
             self.var_dob.set(data[9]),
             self.var_email.set(data[10]),
             self.var_phone.set(data[11]),
             self.var_address.set(data[12]),
             self.var_teacher.set(data[13]),
             self.var_radio1.set(data[14]))

    def update_data(self):
        try:
            conn = mysql.connector.connect(
                host="localhost", username="root",
                password="jahardipmysql@123", database="face_recognizer")
            cursor = conn.cursor()

            cursor.execute("""UPDATE student SET Dep=%s, Course=%s, Year=%s, Semester=%s,
                              Name=%s, Division=%s, Roll=%s, Gender=%s, Dob=%s, Email=%s,
                              Phone=%s, Address=%s, Teacher=%s, PhotoSample=%s 
                              WHERE Student_id=%s""",
                           (self.var_dep.get(), self.var_course.get(), self.var_year.get(),
                            self.var_semester.get(), self.var_std_name.get(),
                            self.var_div.get(), self.var_roll.get(), self.var_gender.get(),
                            self.var_dob.get(), self.var_email.get(), self.var_phone.get(),
                            self.var_address.get(), self.var_teacher.get(),
                            self.var_radio1.get(), self.var_std_id.get()))

            conn.commit()
            self.fetch_data()
            conn.close()
            messagebox.showinfo("Success", "Student updated successfully", parent=self)

        except mysql.connector.Error as err:
            messagebox.showerror("Error", str(err), parent=self)

    def delete_data(self):
        if self.var_std_id.get() == "":
            messagebox.showerror("Error", "Student ID required", parent=self)
            return

        try:
            conn = mysql.connector.connect(
                host="localhost", username="root",
                password="jahardipmysql@123", database="face_recognizer")
            cursor = conn.cursor()

            cursor.execute("DELETE FROM student WHERE Student_id=%s",
                           (self.var_std_id.get(),))

            conn.commit()
            conn.close()
            self.fetch_data()
            self.reset_data()
            messagebox.showinfo("Deleted", "Student removed", parent=self)

        except Exception as e:
            messagebox.showerror("Error", str(e), parent=self)

    def reset_data(self):
        self.var_dep.set("Select Department")
        self.var_course.set("Select Course")
        self.var_year.set("Select Year")
        self.var_semester.set("Select Semester")
        self.var_std_id.set("")
        self.var_std_name.set("")
        self.var_div.set("Select Division")
        self.var_roll.set("")
        self.var_gender.set("Select Gender")
        self.var_dob.set("")
        self.var_email.set("")
        self.var_phone.set("")
        self.var_address.set("")
        self.var_teacher.set("")
        self.var_radio1.set("No")

    # -----------------------------
    # DATASET GENERATION
    # -----------------------------
    def generate_dataset(self):
        """Enhanced dataset generation with quality checks and DNN detection"""
        if self.var_std_id.get() == "" or self.var_std_name.get() == "":
            messagebox.showerror("Error", "Fill all required fields", parent=self)
            return

        os.makedirs(DATA_DIR, exist_ok=True)

        # Try to load DNN model for better face detection
        dnn_proto = os.path.join(SCRIPT_DIR, "deploy.prototxt")
        dnn_model = os.path.join(SCRIPT_DIR, "res10_300x300_ssd_iter_140000.caffemodel")
        net = None

        try:
            if os.path.exists(dnn_proto) and os.path.exists(dnn_model):
                net = cv2.dnn.readNetFromCaffe(dnn_proto, dnn_model)
                print("✓ Using DNN for face detection")
        except:
            print("⚠️  DNN not available, using Haar cascade")

        # Haar cascade fallback
        face_classifier = cv2.CascadeClassifier(
            os.path.join(SCRIPT_DIR, "haarcascade_frontalface_default.xml"))

        def dnn_detect_face(frame):
            """DNN-based face detection"""
            if net is None:
                return None
            (h, w) = frame.shape[:2]
            blob = cv2.dnn.blobFromImage(cv2.resize(frame, (300, 300)), 1.0,
                                         (300, 300), (104.0, 177.0, 123.0))
            net.setInput(blob)
            detections = net.forward()

            for i in range(0, detections.shape[2]):
                confidence = float(detections[0, 0, i, 2])
                if confidence > 0.7:  # High confidence
                    box = detections[0, 0, i, 3:7] * np.array([w, h, w, h])
                    (startX, startY, endX, endY) = box.astype("int")
                    startX, startY = max(0, startX), max(0, startY)
                    endX, endY = min(w - 1, endX), min(h - 1, endY)
                    return frame[startY:endY, startX:endX]
            return None

        def haar_detect_face(frame):
            """Haar cascade face detection (fallback)"""
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = face_classifier.detectMultiScale(gray, 1.2, 6, minSize=(100, 100))
            if len(faces) > 0:
                (x, y, w, h) = faces[0]  # Take the largest/first face
                return frame[y:y+h, x:x+w]
            return None

        def is_quality_good(face_img):
            """Check if face image has good quality"""
            if face_img is None or face_img.size == 0:
                return False

            # Check size
            h, w = face_img.shape[:2]
            if h < 80 or w < 80:
                return False

            # Check blur (Laplacian variance)
            gray = cv2.cvtColor(face_img, cv2.COLOR_BGR2GRAY) if len(face_img.shape) == 3 else face_img
            blur_score = cv2.Laplacian(gray, cv2.CV_64F).var()
            if blur_score < 50:  # Too blurry
                return False

            return True

        cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        if not cap.isOpened():
            cap = cv2.VideoCapture(0)

        img_id = 0
        skipped = 0
        quality_instruction = ""

        print(f"\n{'='*60}")
        print(f"DATASET COLLECTION STARTED")
        print(f"Student ID: {self.var_std_id.get()}")
        print(f"Target: 100 high-quality images")
        print(f"{'='*60}\n")

        while True:
            ret, frame = cap.read()
            if not ret:
                break

            frame = cv2.flip(frame, 1)
            display = frame.copy()

            # Detect face
            cropped = dnn_detect_face(frame) if net else None
            if cropped is None:
                cropped = haar_detect_face(frame)

            if cropped is not None and is_quality_good(cropped):
                img_id += 1

                # Convert to grayscale and resize
                face = cv2.resize(cropped, (450, 450))
                face_gray = cv2.cvtColor(face, cv2.COLOR_BGR2GRAY)

                # Save image
                file_path = os.path.join(DATA_DIR, f"user.{self.var_std_id.get()}.{img_id}.jpg")
                cv2.imwrite(file_path, face_gray)

                quality_instruction = "Good quality! Keep steady"

                # Visual feedback
                cv2.rectangle(display, (20, 20), (display.shape[1] - 20, 100), (0, 255, 0), -1)
                cv2.putText(display, f"Captured: {img_id}/100", (30, 60),
                            cv2.FONT_HERSHEY_SIMPLEX, 1.2, (255, 255, 255), 3)

            elif cropped is not None:
                skipped += 1
                quality_instruction = "Low quality - move closer or improve lighting"

            # Instructions
            cv2.putText(display, quality_instruction, (20, display.shape[0] - 70),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
            cv2.putText(display, "Press ENTER to finish early | ESC to cancel", (20, display.shape[0] - 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

            # Progress bar
            progress = int((img_id / 100) * (display.shape[1] - 40))
            cv2.rectangle(display, (20, display.shape[0] - 100), (20 + progress, display.shape[0] - 85), (0, 255, 0), -1)
            cv2.rectangle(display, (20, display.shape[0] - 100), (display.shape[1] - 20, display.shape[0] - 85), (255, 255, 255), 2)

            cv2.imshow("Photo Capture - Look at camera", display)

            key = cv2.waitKey(1)
            if key == 13 or img_id >= 100:  # ENTER or 100 images
                break
            elif key == 27:  # ESC
                cap.release()
                cv2.destroyAllWindows()
                messagebox.showwarning("Cancelled", "Dataset collection cancelled", parent=self)
                return

        cap.release()
        cv2.destroyAllWindows()

        print(f"\n{'='*60}")
        print(f"DATASET COLLECTION COMPLETED")
        print(f"Images captured: {img_id}")
        print(f"Images skipped (low quality): {skipped}")
        print(f"{'='*60}\n")

        if img_id < 20:
            messagebox.showwarning("Warning",
                                   f"Only {img_id} images captured. Minimum 20 recommended for good accuracy.",
                                   parent=self)
        else:
            messagebox.showinfo("Success",
                                f"Dataset created successfully!\n\n"
                                f"✓ {img_id} high-quality images saved\n"
                                f"✗ {skipped} low-quality images skipped\n\n"
                                f"You can now train the model.",
                                parent=self)
