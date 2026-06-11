# ======================= analytics.py =======================
# Analytics module with matplotlib visualization for attendance trends

import os
import sys
import customtkinter as ctk
from tkinter import ttk, messagebox
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import mysql.connector
from datetime import datetime, timedelta
from collections import defaultdict

# Fix Windows console encoding
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))


class Analytics(ctk.CTkFrame):
    """Analytics page with student attendance visualization"""

    def __init__(self, parent, controller):
        super().__init__(parent, fg_color="#0d1117")
        self.controller = controller

        # Main container
        main_container = ctk.CTkFrame(self, fg_color="transparent")
        main_container.pack(fill="both", expand=True, padx=20, pady=20)

        # Header
        header_frame = ctk.CTkFrame(main_container, fg_color="transparent")
        header_frame.pack(fill="x", pady=(0, 20))

        # Header top row with title and back button
        header_top = ctk.CTkFrame(header_frame, fg_color="transparent")
        header_top.pack(fill="x", pady=(0, 5))

        # Title on left
        title_label = ctk.CTkLabel(
            header_top,
            text="📊 Attendance Analytics",
            font=("Arial", 32, "bold"),
            text_color="#c9d1d9"
        )
        title_label.pack(side="left")

        # Back button on right
        back_btn = ctk.CTkButton(
            header_top,
            text="← Back to Dashboard",
            font=("Arial", 14, "bold"),
            fg_color="#21262d",
            hover_color="#30363d",
            text_color="#58a6ff",
            height=40,
            width=180,
            command=lambda: controller.show_frame("DashboardFrame")
        )
        back_btn.pack(side="right")

        subtitle = ctk.CTkLabel(
            header_frame,
            text="View student attendance trends and statistics",
            font=("Arial", 14),
            text_color="#8b949e"
        )
        subtitle.pack(anchor="w", pady=(5, 0))

        # Content area - split into left (student list) and right (graph)
        content_frame = ctk.CTkFrame(main_container, fg_color="transparent")
        content_frame.pack(fill="both", expand=True)

        content_frame.grid_columnconfigure(0, weight=1)
        content_frame.grid_columnconfigure(1, weight=2)
        content_frame.grid_rowconfigure(0, weight=1)

        # Left panel - Student list with attendance percentage
        left_panel = ctk.CTkFrame(content_frame, fg_color="#161b22", corner_radius=15)
        left_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 10))

        # Left panel header
        left_header = ctk.CTkFrame(left_panel, fg_color="#21262d", corner_radius=10)
        left_header.pack(fill="x", padx=15, pady=15)

        ctk.CTkLabel(
            left_header,
            text="Students & Attendance %",
            font=("Arial", 18, "bold"),
            text_color="#c9d1d9"
        ).pack(pady=10)

        # Refresh button
        refresh_btn = ctk.CTkButton(
            left_panel,
            text="🔄 Refresh Data",
            font=("Arial", 13, "bold"),
            fg_color="#238636",
            hover_color="#2ea043",
            height=35,
            command=self.load_student_data
        )
        refresh_btn.pack(fill="x", padx=15, pady=(0, 10))

        # Student list with scrollbar
        list_frame = ctk.CTkFrame(left_panel, fg_color="transparent")
        list_frame.pack(fill="both", expand=True, padx=15, pady=(0, 15))

        # Treeview for student list
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Students.Treeview",
            background="#0d1117",
            foreground="#c9d1d9",
            fieldbackground="#0d1117",
            borderwidth=0,
            rowheight=40
        )
        style.configure(
            "Students.Treeview.Heading",
            background="#21262d",
            foreground="#58a6ff",
            borderwidth=0,
            font=("Arial", 11, "bold")
        )
        style.map("Students.Treeview", background=[("selected", "#1f6feb")])

        # Scrollbar
        scrollbar = ttk.Scrollbar(list_frame, orient="vertical")
        scrollbar.pack(side="right", fill="y")

        # Student table
        self.student_table = ttk.Treeview(
            list_frame,
            columns=("ID", "Name", "Attendance"),
            show="headings",
            style="Students.Treeview",
            yscrollcommand=scrollbar.set
        )
        scrollbar.config(command=self.student_table.yview)

        self.student_table.heading("ID", text="Student ID")
        self.student_table.heading("Name", text="Name")
        self.student_table.heading("Attendance", text="Attendance %")

        self.student_table.column("ID", width=100, anchor="center")
        self.student_table.column("Name", width=150, anchor="w")
        self.student_table.column("Attendance", width=120, anchor="center")

        self.student_table.pack(fill="both", expand=True)

        # Bind selection event
        self.student_table.bind("<<TreeviewSelect>>", self.on_student_select)

        # Right panel - Graph area
        right_panel = ctk.CTkFrame(content_frame, fg_color="#161b22", corner_radius=15)
        right_panel.grid(row=0, column=1, sticky="nsew")

        # Right panel header
        right_header = ctk.CTkFrame(right_panel, fg_color="#21262d", corner_radius=10)
        right_header.pack(fill="x", padx=15, pady=15)

        self.graph_title = ctk.CTkLabel(
            right_header,
            text="Select a student to view attendance trend",
            font=("Arial", 18, "bold"),
            text_color="#c9d1d9"
        )
        self.graph_title.pack(pady=10)

        # Graph canvas container
        self.graph_container = ctk.CTkFrame(right_panel, fg_color="transparent")
        self.graph_container.pack(fill="both", expand=True, padx=15, pady=(0, 15))

        # Matplotlib figure
        self.figure = None
        self.canvas = None

        # Load initial data
        self.load_student_data()

    def get_db_connection(self):
        """Create database connection"""
        try:
            conn = mysql.connector.connect(
                host="localhost",
                username="root",
                password="jahardipmysql@123",
                database="face_recognizer"
            )
            return conn
        except Exception as e:
            messagebox.showerror("Database Error", f"Failed to connect to database:\n{str(e)}")
            return None

    def load_student_data(self):
        """Load all students with their attendance percentage"""
        # Clear existing data
        for item in self.student_table.get_children():
            self.student_table.delete(item)

        conn = self.get_db_connection()
        if not conn:
            return

        try:
            cursor = conn.cursor()

            # Get all students
            cursor.execute("SELECT Student_id, Name FROM student ORDER BY Name")
            students = cursor.fetchall()

            if not students:
                messagebox.showinfo("No Data", "No students found in database.")
                conn.close()
                return

            # For each student, calculate attendance percentage
            for student_id, name in students:
                # Get total days with attendance records
                cursor.execute("""
                    SELECT COUNT(DISTINCT Date) as total_days
                    FROM attendance
                """)
                result = cursor.fetchone()
                total_days = result[0] if result and result[0] else 0

                if total_days == 0:
                    attendance_pct = 0.0
                else:
                    # Get days student was present
                    cursor.execute("""
                        SELECT COUNT(DISTINCT Date) as present_days
                        FROM attendance
                        WHERE Student_id=%s AND Status='Present'
                    """, (student_id,))
                    result = cursor.fetchone()
                    present_days = result[0] if result and result[0] else 0

                    attendance_pct = (present_days / total_days) * 100 if total_days > 0 else 0.0

                # Insert into table with color coding
                self.student_table.insert(
                    "",
                    "end",
                    values=(student_id, name, f"{attendance_pct:.1f}%"),
                    tags=(self._get_attendance_tag(attendance_pct),)
                )

            # Configure tag colors
            self.student_table.tag_configure("excellent", foreground="#2ea043")  # Green
            self.student_table.tag_configure("good", foreground="#58a6ff")  # Blue
            self.student_table.tag_configure("average", foreground="#d29922")  # Yellow
            self.student_table.tag_configure("poor", foreground="#f85149")  # Red

            conn.close()

        except Exception as e:
            messagebox.showerror("Error", f"Failed to load student data:\n{str(e)}")
            conn.close()

    def _get_attendance_tag(self, percentage):
        """Get color tag based on attendance percentage"""
        if percentage >= 90:
            return "excellent"
        elif percentage >= 75:
            return "good"
        elif percentage >= 60:
            return "average"
        else:
            return "poor"

    def on_student_select(self, event):
        """Handle student selection and display graph"""
        selection = self.student_table.selection()
        if not selection:
            return

        # Get selected student data
        item = self.student_table.item(selection[0])
        student_id = item['values'][0]
        student_name = item['values'][1]

        # Update graph title
        self.graph_title.configure(text=f"Attendance Trend - {student_name} (ID: {student_id})")

        # Generate and display graph
        self.show_attendance_graph(student_id, student_name)

    def show_attendance_graph(self, student_id, student_name):
        """Generate and display attendance trend graph"""
        conn = self.get_db_connection()
        if not conn:
            return

        try:
            cursor = conn.cursor()

            # Get attendance records for last 30 days
            cursor.execute("""
                SELECT Date, Status, Time
                FROM attendance
                WHERE Student_id=%s
                ORDER BY Date ASC, Time ASC
            """, (student_id,))

            records = cursor.fetchall()
            conn.close()

            if not records:
                self._show_no_data_message(student_name)
                return

            # Process data for graph
            dates_dict = defaultdict(list)
            for date_str, status, time_str in records:
                # Convert date string to datetime
                try:
                    if isinstance(date_str, str):
                        date_obj = datetime.strptime(date_str, "%Y-%m-%d")
                    else:
                        date_obj = date_str

                    dates_dict[date_obj.strftime("%Y-%m-%d")].append(status)
                except Exception as e:
                    print(f"Error parsing date: {date_str}, {e}")
                    continue

            if not dates_dict:
                self._show_no_data_message(student_name)
                return

            # Calculate daily attendance (1 for present, 0 for absent)
            dates = sorted(dates_dict.keys())
            attendance_values = []

            for date in dates:
                statuses = dates_dict[date]
                # If any record is Present, count as present for the day
                is_present = any(s.lower() == 'present' for s in statuses)
                attendance_values.append(1 if is_present else 0)

            # Calculate cumulative attendance percentage
            cumulative_pct = []
            for i in range(len(attendance_values)):
                total = i + 1
                present_count = sum(attendance_values[:i+1])
                pct = (present_count / total) * 100
                cumulative_pct.append(pct)

            # Create the graph
            self._create_matplotlib_graph(dates, attendance_values, cumulative_pct, student_name)

        except Exception as e:
            messagebox.showerror("Error", f"Failed to generate graph:\n{str(e)}")
            if conn:
                conn.close()

    def _create_matplotlib_graph(self, dates, attendance_values, cumulative_pct, student_name):
        """Create matplotlib graph with attendance data"""
        # Clear previous canvas
        if self.canvas:
            self.canvas.get_tk_widget().destroy()

        # Create new figure
        self.figure = Figure(figsize=(8, 6), facecolor='#161b22')

        # Create subplots
        ax1 = self.figure.add_subplot(211)
        ax2 = self.figure.add_subplot(212)

        # Format dates for display
        date_labels = [datetime.strptime(d, "%Y-%m-%d").strftime("%m/%d") for d in dates]

        # Plot 1: Daily attendance (bar chart)
        colors = ['#2ea043' if v == 1 else '#f85149' for v in attendance_values]
        ax1.bar(range(len(dates)), attendance_values, color=colors, width=0.6)
        ax1.set_ylabel('Attendance', color='#c9d1d9', fontsize=12)
        ax1.set_title(f'Daily Attendance - {student_name}', color='#58a6ff', fontsize=14, fontweight='bold', pad=15)
        ax1.set_ylim(0, 1.2)
        ax1.set_yticks([0, 1])
        ax1.set_yticklabels(['Absent', 'Present'], color='#c9d1d9')
        ax1.set_xticks(range(len(dates)))
        ax1.set_xticklabels(date_labels, rotation=45, ha='right', color='#c9d1d9', fontsize=9)
        ax1.set_facecolor('#0d1117')
        ax1.spines['bottom'].set_color('#21262d')
        ax1.spines['top'].set_color('#21262d')
        ax1.spines['left'].set_color('#21262d')
        ax1.spines['right'].set_color('#21262d')
        ax1.tick_params(colors='#c9d1d9')
        ax1.grid(True, alpha=0.2, color='#21262d')

        # Plot 2: Cumulative attendance percentage (line chart)
        ax2.plot(range(len(dates)), cumulative_pct, marker='o', color='#58a6ff', linewidth=2, markersize=6)
        ax2.fill_between(range(len(dates)), cumulative_pct, alpha=0.3, color='#58a6ff')
        ax2.set_ylabel('Attendance %', color='#c9d1d9', fontsize=12)
        ax2.set_xlabel('Date', color='#c9d1d9', fontsize=12)
        ax2.set_title('Cumulative Attendance Percentage', color='#58a6ff', fontsize=14, fontweight='bold', pad=15)
        ax2.set_ylim(0, 105)
        ax2.set_xticks(range(len(dates)))
        ax2.set_xticklabels(date_labels, rotation=45, ha='right', color='#c9d1d9', fontsize=9)
        ax2.set_facecolor('#0d1117')
        ax2.spines['bottom'].set_color('#21262d')
        ax2.spines['top'].set_color('#21262d')
        ax2.spines['left'].set_color('#21262d')
        ax2.spines['right'].set_color('#21262d')
        ax2.tick_params(colors='#c9d1d9')
        ax2.grid(True, alpha=0.2, color='#21262d')

        # Add horizontal reference lines
        ax2.axhline(y=90, color='#2ea043', linestyle='--', alpha=0.5, linewidth=1)
        ax2.axhline(y=75, color='#d29922', linestyle='--', alpha=0.5, linewidth=1)
        ax2.axhline(y=60, color='#f85149', linestyle='--', alpha=0.5, linewidth=1)

        # Add legend for reference lines
        ax2.text(len(dates)-1, 91, '90% (Excellent)', color='#2ea043', fontsize=8, ha='right')
        ax2.text(len(dates)-1, 76, '75% (Good)', color='#d29922', fontsize=8, ha='right')
        ax2.text(len(dates)-1, 61, '60% (Average)', color='#f85149', fontsize=8, ha='right')

        # Adjust layout
        self.figure.tight_layout(pad=2.0)

        # Create canvas
        self.canvas = FigureCanvasTkAgg(self.figure, master=self.graph_container)
        self.canvas.draw()
        self.canvas.get_tk_widget().pack(fill="both", expand=True)

    def _show_no_data_message(self, student_name):
        """Show message when no attendance data is available"""
        # Clear previous canvas
        if self.canvas:
            self.canvas.get_tk_widget().destroy()

        # Create figure with message
        self.figure = Figure(figsize=(8, 6), facecolor='#161b22')
        ax = self.figure.add_subplot(111)
        ax.text(
            0.5, 0.5,
            f"No attendance data available for {student_name}",
            ha='center', va='center',
            fontsize=16,
            color='#8b949e',
            transform=ax.transAxes
        )
        ax.set_facecolor('#0d1117')
        ax.axis('off')

        # Create canvas
        self.canvas = FigureCanvasTkAgg(self.figure, master=self.graph_container)
        self.canvas.draw()
        self.canvas.get_tk_widget().pack(fill="both", expand=True)


# ======================= END FILE =======================
