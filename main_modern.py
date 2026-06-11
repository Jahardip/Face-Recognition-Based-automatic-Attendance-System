import os
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
import customtkinter as ctk
from PIL import Image
from tkinter import messagebox

# Import modules
from login import LoginFrame
from student import Student as StudentFrame
from train import TrainingModule
from face_recognition import RecognitionModule
from attendance import Attendance as AttendanceFrame
from analytics import Analytics as AnalyticsFrame

# Modern color scheme
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

class App(ctk.CTk):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.APP_WIDTH = 1600
        self.APP_HEIGHT = 900
        self.geometry(f"{self.APP_WIDTH}x{self.APP_HEIGHT}+0+0")
        self.title("Face Recognition Attendance System - Modern UI")

        # Configure grid
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)  # Main content area expands

        # Main container with sidebar
        self.sidebar = ModernSidebar(self, controller=self)
        self.sidebar.grid(row=0, column=0, sticky="nsew")

        # Content container
        content_container = ctk.CTkFrame(self, fg_color="#0d1117", corner_radius=0)
        content_container.grid(row=0, column=1, sticky="nsew")
        content_container.grid_rowconfigure(0, weight=1)
        content_container.grid_columnconfigure(0, weight=1)

        self.frames = {}

        # Create frames
        login_frame = LoginFrame(parent=content_container, controller=self)
        dashboard_frame = ModernDashboard(parent=content_container, controller=self)
        student_frame = StudentFrame(parent=content_container, controller=self)
        attendance_frame = AttendanceFrame(parent=content_container, controller=self)
        analytics_frame = AnalyticsFrame(parent=content_container, controller=self)

        self.frames["LoginFrame"] = login_frame
        self.frames["DashboardFrame"] = dashboard_frame
        self.frames["StudentFrame"] = student_frame
        self.frames["AttendanceFrame"] = attendance_frame
        self.frames["AnalyticsFrame"] = analytics_frame

        # Grid all frames
        login_frame.grid(row=0, column=0, sticky="nsew")
        dashboard_frame.grid(row=0, column=0, sticky="nsew")
        student_frame.grid(row=0, column=0, sticky="nsew")
        attendance_frame.grid(row=0, column=0, sticky="nsew")
        analytics_frame.grid(row=0, column=0, sticky="nsew")

        # Start with login
        self.show_frame("LoginFrame")

    def show_frame(self, frame_key):
        frame = self.frames[frame_key]
        frame.tkraise()
        # Update sidebar active state
        if hasattr(self, 'sidebar'):
            self.sidebar.update_active_button(frame_key)


class ModernSidebar(ctk.CTkFrame):
    """Modern gradient sidebar with navigation"""
    def __init__(self, parent, controller):
        super().__init__(parent, width=280, fg_color="#161b22", corner_radius=0)
        self.controller = controller
        self.grid_propagate(False)

        # Logo/Title Section
        logo_frame = ctk.CTkFrame(self, fg_color="transparent", height=100)
        logo_frame.pack(fill="x", pady=(20, 10), padx=15)
        logo_frame.pack_propagate(False)

        title_label = ctk.CTkLabel(
            logo_frame,
            text="🎓 Attendance",
            font=("Arial", 28, "bold"),
            text_color="#58a6ff"
        )
        title_label.pack(pady=10)

        subtitle = ctk.CTkLabel(
            logo_frame,
            text="AI Recognition System",
            font=("Arial", 12),
            text_color="#8b949e"
        )
        subtitle.pack()

        # Separator
        sep = ctk.CTkFrame(self, height=2, fg_color="#21262d")
        sep.pack(fill="x", padx=20, pady=15)

        # Navigation buttons
        self.nav_buttons = {}

        nav_items = [
            ("DashboardFrame", "🏠", "Dashboard", "#238636"),
            ("StudentFrame", "👥", "Students", "#1f6feb"),
            ("AttendanceFrame", "📋", "Attendance", "#8957e5"),
            ("AnalyticsFrame", "📊", "Analytics", "#d29922"),
        ]

        for frame_key, icon, text, color in nav_items:
            btn = self.create_nav_button(icon, text, frame_key, color)
            btn.pack(fill="x", padx=15, pady=5)
            self.nav_buttons[frame_key] = btn

        # Spacer
        spacer = ctk.CTkFrame(self, fg_color="transparent")
        spacer.pack(fill="both", expand=True)

        # Bottom section with actions
        bottom_frame = ctk.CTkFrame(self, fg_color="transparent")
        bottom_frame.pack(fill="x", padx=15, pady=15, side="bottom")

        # Train button
        train_btn = ctk.CTkButton(
            bottom_frame,
            text="🧠  Train Model",
            font=("Arial", 14, "bold"),
            fg_color="#da3633",
            hover_color="#bd2c00",
            height=45,
            corner_radius=10,
            command=self.train_model
        )
        train_btn.pack(fill="x", pady=5)

        # Face recognition button
        face_btn = ctk.CTkButton(
            bottom_frame,
            text="📸  Test Recognition",
            font=("Arial", 14, "bold"),
            fg_color="#6e7681",
            hover_color="#484f58",
            height=45,
            corner_radius=10,
            command=self.test_recognition
        )
        face_btn.pack(fill="x", pady=5)

    def create_nav_button(self, icon, text, frame_key, color):
        btn = ctk.CTkButton(
            self,
            text=f"{icon}  {text}",
            font=("Arial", 15, "bold"),
            fg_color="transparent",
            hover_color="#21262d",
            anchor="w",
            height=50,
            corner_radius=10,
            text_color="#c9d1d9",
            command=lambda: self.controller.show_frame(frame_key)
        )
        btn.color = color
        return btn

    def update_active_button(self, active_frame):
        for frame_key, btn in self.nav_buttons.items():
            if frame_key == active_frame:
                btn.configure(fg_color=btn.color, text_color="#ffffff")
            else:
                btn.configure(fg_color="transparent", text_color="#c9d1d9")

    def train_model(self):
        trainer = TrainingModule(parent=self.controller)
        trainer.run_training()

    def test_recognition(self):
        recognizer = RecognitionModule(parent=self.controller)
        recognizer.run_recognition()


class ModernDashboard(ctk.CTkFrame):
    """Modern colorful dashboard with statistics and quick actions"""
    def __init__(self, parent, controller):
        super().__init__(parent, fg_color="#0d1117")
        self.controller = controller

        # Scrollable frame
        scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=20, pady=20)

        # Header
        header_frame = ctk.CTkFrame(scroll, fg_color="transparent")
        header_frame.pack(fill="x", pady=(0, 20))

        welcome_label = ctk.CTkLabel(
            header_frame,
            text="Welcome to Attendance System Dashboard",
            font=("Arial", 32, "bold"),
            text_color="#c9d1d9"
        )
        welcome_label.pack(anchor="w")

        subtitle = ctk.CTkLabel(
            header_frame,
            text="Manage students, track attendance, and train AI models",
            font=("Arial", 14),
            text_color="#8b949e"
        )
        subtitle.pack(anchor="w", pady=(5, 0))

        # Statistics Cards Row
        stats_frame = ctk.CTkFrame(scroll, fg_color="transparent")
        stats_frame.pack(fill="x", pady=20)

        stats_frame.grid_columnconfigure(0, weight=1)
        stats_frame.grid_columnconfigure(1, weight=1)
        stats_frame.grid_columnconfigure(2, weight=1)
        stats_frame.grid_columnconfigure(3, weight=1)

        # Get statistics
        total_students, total_images = self.get_stats()

        self.create_stat_card(
            stats_frame, "👥", "Total Students",
            str(total_students), "#238636", "#2ea043"
        ).grid(row=0, column=0, padx=10, pady=10, sticky="nsew")

        self.create_stat_card(
            stats_frame, "📸", "Training Images",
            str(total_images), "#1f6feb", "#58a6ff"
        ).grid(row=0, column=1, padx=10, pady=10, sticky="nsew")

        self.create_stat_card(
            stats_frame, "🧠", "Model Status",
            "Trained" if os.path.exists(os.path.join(SCRIPT_DIR, "classifier.xml")) else "Not Trained",
            "#8957e5", "#a371f7"
        ).grid(row=0, column=2, padx=10, pady=10, sticky="nsew")

        self.create_stat_card(
            stats_frame, "✅", "System Status",
            "Ready", "#da3633", "#f85149"
        ).grid(row=0, column=3, padx=10, pady=10, sticky="nsew")

        # Quick Actions Grid
        actions_title = ctk.CTkLabel(
            scroll,
            text="Quick Actions",
            font=("Arial", 24, "bold"),
            text_color="#c9d1d9"
        )
        actions_title.pack(anchor="w", pady=(20, 10))

        actions_grid = ctk.CTkFrame(scroll, fg_color="transparent")
        actions_grid.pack(fill="both", expand=True, pady=10)

        actions_grid.grid_columnconfigure(0, weight=1)
        actions_grid.grid_columnconfigure(1, weight=1)
        actions_grid.grid_columnconfigure(2, weight=1)

        # Action cards
        self.create_action_card(
            actions_grid,
            "👥 Manage Students",
            "Add, edit, or remove student records",
            "#238636",
            "#2ea043",
            lambda: controller.show_frame("StudentFrame")
        ).grid(row=0, column=0, padx=10, pady=10, sticky="nsew")

        self.create_action_card(
            actions_grid,
            "📋 Take Attendance",
            "Record attendance with face recognition",
            "#1f6feb",
            "#58a6ff",
            lambda: controller.show_frame("AttendanceFrame")
        ).grid(row=0, column=1, padx=10, pady=10, sticky="nsew")

        self.create_action_card(
            actions_grid,
            "🧠 Train AI Model",
            "Train the face recognition model",
            "#8957e5",
            "#a371f7",
            self.train_model
        ).grid(row=0, column=2, padx=10, pady=10, sticky="nsew")

        self.create_action_card(
            actions_grid,
            "📸 Test Recognition",
            "Test face recognition accuracy",
            "#da3633",
            "#f85149",
            self.test_recognition
        ).grid(row=1, column=0, padx=10, pady=10, sticky="nsew")

        self.create_action_card(
            actions_grid,
            "📊 View Analytics",
            "View attendance trends and graphs",
            "#9e6a03",
            "#d29922",
            lambda: controller.show_frame("AnalyticsFrame")
        ).grid(row=1, column=1, padx=10, pady=10, sticky="nsew")

        self.create_action_card(
            actions_grid,
            "⚙️ Settings",
            "Configure system settings",
            "#6e7681",
            "#8b949e",
            lambda: messagebox.showinfo("Settings", "Settings feature coming soon!")
        ).grid(row=1, column=2, padx=10, pady=10, sticky="nsew")

    def get_stats(self):
        """Get system statistics"""
        try:
            import mysql.connector
            conn = mysql.connector.connect(
                host="localhost",
                username="root",
                password="jahardipmysql@123",
                database="face_recognizer"
            )
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM student")
            total_students = cursor.fetchone()[0]
            conn.close()
        except:
            total_students = 0

        # Count training images
        data_dir = os.path.join(SCRIPT_DIR, "data")
        total_images = 0
        if os.path.exists(data_dir):
            total_images = len([f for f in os.listdir(data_dir) if f.endswith('.jpg')])

        return total_students, total_images

    def create_stat_card(self, parent, icon, title, value, bg_color, hover_color):
        card = ctk.CTkFrame(
            parent,
            fg_color=bg_color,
            corner_radius=15,
            border_width=0
        )

        # Icon
        icon_label = ctk.CTkLabel(
            card,
            text=icon,
            font=("Arial", 40),
            text_color="#ffffff"
        )
        icon_label.pack(pady=(20, 5))

        # Title
        title_label = ctk.CTkLabel(
            card,
            text=title,
            font=("Arial", 14),
            text_color="#ffffff"
        )
        title_label.pack()

        # Value
        value_label = ctk.CTkLabel(
            card,
            text=value,
            font=("Arial", 32, "bold"),
            text_color="#ffffff"
        )
        value_label.pack(pady=(5, 20))

        return card

    def create_action_card(self, parent, title, description, bg_color, hover_color, command):
        card = ctk.CTkButton(
            parent,
            text="",
            fg_color=bg_color,
            hover_color=hover_color,
            corner_radius=15,
            height=150,
            border_width=0,
            command=command
        )

        # Content frame
        content = ctk.CTkFrame(card, fg_color="transparent")
        content.place(relx=0.5, rely=0.5, anchor="center")

        # Title
        title_label = ctk.CTkLabel(
            content,
            text=title,
            font=("Arial", 18, "bold"),
            text_color="#ffffff"
        )
        title_label.pack(pady=(10, 5))

        # Description
        desc_label = ctk.CTkLabel(
            content,
            text=description,
            font=("Arial", 12),
            text_color="#ffffff",
            wraplength=200
        )
        desc_label.pack(pady=(0, 10))

        return card

    def train_model(self):
        trainer = TrainingModule(parent=self.controller)
        trainer.run_training()

    def test_recognition(self):
        recognizer = RecognitionModule(parent=self.controller)
        recognizer.run_recognition()


if __name__ == "__main__":
    app = App()
    app.mainloop()
