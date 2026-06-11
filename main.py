import os
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
import customtkinter as ctk
from PIL import Image
from tkinter import messagebox


# ##### <--- NEW LINE 1: Import the login page class
from login import LoginFrame

from student import Student as StudentFrame
from train import TrainingModule
from face_recognition import RecognitionModule
from attendance import Attendance as AttendanceFrame
from analytics import Analytics as AnalyticsFrame

# Set the appearance mode and default color theme 
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

class App(ctk.CTk):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.APP_WIDTH = 1530
        self.APP_HEIGHT = 790
        self.geometry(f"{self.APP_WIDTH}x{self.APP_HEIGHT}+0+0")
        self.title("Face Recognition Based Automated Attendance System")
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)
        
        try:
            img_data = Image.open("bg_blur.jpg")
            self.bg_image = ctk.CTkImage(light_image=img_data, dark_image=img_data,
                                         size=(self.APP_WIDTH, self.APP_HEIGHT))
            bg_lbl = ctk.CTkLabel(self, text="", image=self.bg_image)
            bg_lbl.place(x=0, y=0, relwidth=1.0, relheight=1.0)
        except Exception as e:
            print(f"Warning: bg_blur.jpg not found. Falling back to solid color. {e}")
            self.configure(fg_color="#181426")
            
        container = ctk.CTkFrame(self, fg_color="transparent")
        container.grid(row=0, column=0, sticky="nsew")
        container.grid_rowconfigure(0, weight=1)
        container.grid_columnconfigure(0, weight=1)

        self.frames = {}
        
        # ##### <--- NEW LINE 2: Create the LoginFrame instance
        login_frame = LoginFrame(parent=container, controller=self)
        
        dashboard_frame = DashboardFrame(parent=container, controller=self)
        student_frame = StudentFrame(parent=container, controller=self)
        attendance_frame = AttendanceFrame(parent=container, controller=self)
        analytics_frame = AnalyticsFrame(parent=container, controller=self)

        # ##### <--- NEW LINE 3: Add it to the dictionary
        self.frames["LoginFrame"] = login_frame
        self.frames["DashboardFrame"] = dashboard_frame
        self.frames["StudentFrame"] = student_frame
        self.frames["AttendanceFrame"] = attendance_frame
        self.frames["AnalyticsFrame"] = analytics_frame

        # All frames in the same grid cell
        # ##### <--- NEW LINE 4: Grid the login frame
        login_frame.grid(row=0, column=0, sticky="nsew")
        dashboard_frame.grid(row=0, column=0, sticky="nsew")
        student_frame.grid(row=0, column=0, sticky="nsew")
        attendance_frame.grid(row=0, column=0, sticky="nsew")
        analytics_frame.grid(row=0, column=0, sticky="nsew")

        # ##### <--- CHANGED THIS LINE: Start with LoginFrame instead of DashboardFrame
        self.show_frame("LoginFrame")

    def show_frame(self, frame_key):
        frame = self.frames[frame_key]
        frame.tkraise()

class DashboardFrame(ctk.CTkFrame):
    def __init__(self, parent, controller):
        super().__init__(parent, fg_color="transparent")
        self.controller = controller 
        
        # Colors 
        COLOR_TEXT = ("#000000", "#E8E0FF")
        COLOR_CARD = ("#FFFFFF", "#3E3557") 
        COLOR_CARD_BORDER = ("#D0D0D0", "#4A40D0")

        # Title Header Frame
        title_frame = ctk.CTkFrame(self, fg_color=COLOR_CARD,
                                     border_width=2,
                                     border_color=COLOR_CARD_BORDER,
                                     corner_radius=10)
        title_frame.pack(pady=(30, 20), padx=50, fill="x")

        title_lbl = ctk.CTkLabel(title_frame, text="Face Recognition Based Automated Attendance System",
                                 font=("times new roman", 35, "bold"),
                                 text_color=COLOR_TEXT,
                                 fg_color="transparent")
        title_lbl.pack(pady=15, padx=20)

        # Main Button Frame 
        button_frame = ctk.CTkFrame(self, fg_color="transparent", corner_radius=10)
        button_frame.pack(pady=(0, 30), padx=50, fill="both", expand=True) 

        button_frame.grid_columnconfigure(0, weight=1)
        button_frame.grid_columnconfigure(1, weight=1)
        button_frame.grid_columnconfigure(2, weight=1)
        button_frame.grid_rowconfigure(0, weight=1)
        button_frame.grid_rowconfigure(1, weight=1)
        button_frame.grid_rowconfigure(2, weight=1)
        button_frame.grid_rowconfigure(3, weight=1)
        
        COLOR_PRIMARY_HOVER = ("#F0F0F0", "#6A60A0")
        COLOR_RED = ("#F8D7DA", "#D9534F")
        COLOR_RED_HOVER = ("#F1B0B7", "#C9302C")
        COLOR_BTN_BORDER_HOVER = ("#E0E0E0", "#D8D0FF")
        COLOR_TEXT_HOVER = ("#000000", "#FFFFFF")

        # Row 1
        b1_frame = self.create_icon_button(
            parent=button_frame,
            icon="🧑‍🎓",
            text="Student Details",
            command=lambda: controller.show_frame("StudentFrame"), 
            fg_color=COLOR_CARD,
            hover_color=COLOR_PRIMARY_HOVER,
            text_color=COLOR_TEXT,
            hover_text_color=COLOR_TEXT_HOVER,
            border_color=COLOR_CARD_BORDER,
            hover_border_color=COLOR_BTN_BORDER_HOVER
        )
        b1_frame.grid(row=0, column=0, padx=15, pady=15, sticky="nsew")

        b2_frame = self.create_icon_button(
            parent=button_frame,
            icon="📸", 
            text="Face Recognition",
            command=self.face_recognize_data, 
            fg_color=COLOR_CARD,
            hover_color=COLOR_PRIMARY_HOVER,
            text_color=COLOR_TEXT,
            hover_text_color=COLOR_TEXT_HOVER,
            border_color=COLOR_CARD_BORDER,
            hover_border_color=COLOR_BTN_BORDER_HOVER
        )
        b2_frame.grid(row=0, column=1, columnspan=2, padx=15, pady=15, sticky="nsew") 

        # Row 2
        b4_frame = self.create_icon_button(
            parent=button_frame,
            icon="🧠",
            text="Train Data",
            command=self.train_data, 
            fg_color=COLOR_CARD,
            hover_color=COLOR_PRIMARY_HOVER,
            text_color=COLOR_TEXT,
            hover_text_color=COLOR_TEXT_HOVER,
            border_color=COLOR_CARD_BORDER,
            hover_border_color=COLOR_BTN_BORDER_HOVER
        )
        b4_frame.grid(row=1, column=0, columnspan=2, padx=15, pady=15, sticky="nsew")

        b3_frame = self.create_icon_button(
            parent=button_frame,
            icon="📋",
            text="Attendance",
            command=self.attendance_data, 
            fg_color=COLOR_CARD,
            hover_color=COLOR_PRIMARY_HOVER,
            text_color=COLOR_TEXT,
            hover_text_color=COLOR_TEXT_HOVER,
            border_color=COLOR_CARD_BORDER,
            hover_border_color=COLOR_BTN_BORDER_HOVER
        )
        b3_frame.grid(row=1, column=2, padx=15, pady=15, sticky="nsew")

        # Row 3 
        b5_frame = self.create_icon_button(
            parent=button_frame,
            icon="📂",
            text="Photos",
            command=self.open_image,
            fg_color=COLOR_CARD,
            hover_color=COLOR_PRIMARY_HOVER,
            text_color=COLOR_TEXT,
            hover_text_color=COLOR_TEXT_HOVER,
            border_color=COLOR_CARD_BORDER,
            hover_border_color=COLOR_BTN_BORDER_HOVER
        )
        b5_frame.grid(row=2, column=0, padx=15, pady=15, sticky="nsew")

        b6_frame = self.create_icon_button(
            parent=button_frame,
            icon="📊",
            text="Analytics",
            command=lambda: controller.show_frame("AnalyticsFrame"),
            fg_color=COLOR_CARD,
            hover_color=COLOR_PRIMARY_HOVER,
            text_color=COLOR_TEXT,
            hover_text_color=COLOR_TEXT_HOVER,
            border_color=COLOR_CARD_BORDER,
            hover_border_color=COLOR_BTN_BORDER_HOVER
        )
        b6_frame.grid(row=2, column=1, padx=15, pady=15, sticky="nsew")

        b7_frame = self.create_icon_button(
            parent=button_frame,
            icon="👥",
            text="Group Attendance",
            command=lambda: None,
            fg_color=COLOR_CARD,
            hover_color=COLOR_PRIMARY_HOVER,
            text_color=COLOR_TEXT,
            hover_text_color=COLOR_TEXT_HOVER,
            border_color=COLOR_CARD_BORDER,
            hover_border_color=COLOR_BTN_BORDER_HOVER
        )
        b7_frame.grid(row=2, column=2, padx=15, pady=15, sticky="nsew")

        # Row 4
        b8_frame = self.create_icon_button(
            parent=button_frame,
            icon="🔒",
            text="Privacy Settings",
            command=self.open_privacy_settings,
            fg_color=COLOR_CARD,
            hover_color=COLOR_PRIMARY_HOVER,
            text_color=COLOR_TEXT,
            hover_text_color=COLOR_TEXT_HOVER,
            border_color=COLOR_CARD_BORDER,
            hover_border_color=COLOR_BTN_BORDER_HOVER
        )
        b8_frame.grid(row=3, column=0, columnspan=2, padx=15, pady=15, sticky="nsew")
        
        exit_frame = self.create_icon_button(
            parent=button_frame,
            icon="❌",
            text="Exit",
            command=self.exit_app,
            fg_color=COLOR_RED, 
            hover_color=COLOR_RED_HOVER,
            text_color=COLOR_TEXT,
            hover_text_color=COLOR_TEXT_HOVER,
            border_color=COLOR_CARD_BORDER,
            hover_border_color=COLOR_BTN_BORDER_HOVER
        )
        exit_frame.grid(row=3, column=2, padx=15, pady=15, sticky="nsew")
    

    #  Design Function for Icon Buttons 
    def create_icon_button(self, parent, icon, text, command, fg_color, hover_color, 
                           text_color, hover_text_color, border_color, hover_border_color):
        
        frame = ctk.CTkFrame(parent, fg_color=fg_color, corner_radius=10,
                             border_width=2,
                             border_color=border_color,
                             cursor="hand2")
        frame.grid_propagate(False) 
        
        frame.grid_columnconfigure(0, weight=1)
        frame.grid_rowconfigure(0, weight=1) 
        frame.grid_rowconfigure(1, weight=0)

        icon_label = ctk.CTkLabel(frame, text=icon, font=("Arial", 40), text_color=text_color,
                                  fg_color="transparent")
        icon_label.grid(row=0, column=0, sticky="s", pady=(15, 5))

        text_label = ctk.CTkLabel(frame, text=text, font=("Arial", 14, "bold"), text_color=text_color,
                                  fg_color="transparent")
        text_label.grid(row=1, column=0, sticky="n", pady=(0, 15))

        widgets = [frame, icon_label, text_label]
        
        def on_enter(e):
            frame.configure(fg_color=hover_color, border_color=hover_border_color, border_width=5)
            icon_label.configure(text_color=hover_text_color)
            text_label.configure(text_color=hover_text_color)
        
        def on_leave(e):
            frame.configure(fg_color=fg_color, border_color=border_color, border_width=2)
            icon_label.configure(text_color=text_color)
            text_label.configure(text_color=text_color)
            
        def on_click(e):
            frame.configure(fg_color=border_color)
            frame.after(100, lambda: frame.configure(fg_color=hover_color)) 
            if command:
                command()

        for widget in widgets:
            widget.bind("<Enter>", on_enter)
            widget.bind("<Leave>", on_leave)
            widget.bind("<Button-1>", on_click)

        return frame

  #  Button Command Functions
    
    def train_data(self):
        try:
            messagebox.showinfo("Training", "Training started. This may take a moment...", parent=self)
            self.update_idletasks() 

            trainer = TrainingModule(parent=self) 
            trainer.run_training() 

        except Exception as e:
            messagebox.showerror("Error", f"Failed to start training: {e}", parent=self)

    def face_recognize_data(self):
        try:
            recognizer = RecognitionModule(parent=self)
            recognizer.run_recognition()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to start recognition: {e}", parent=self)

    def attendance_data(self):
        self.controller.show_frame("AttendanceFrame")

    
#function to open image folder and  if other os shows error message
    def open_image(self):
        try:
            # Use absolute path to ensure correct folder is opened
            data_dir = os.path.join(SCRIPT_DIR, "data")

            if not os.path.exists(data_dir):
                os.makedirs(data_dir)

            if os.name == 'nt':
                os.startfile(data_dir)
            elif os.name == 'posix':
                import subprocess
                subprocess.call(('open', data_dir))
            else:
                messagebox.showinfo("Info", f"Could not automatically open folder.\nPlease navigate to:\n{data_dir}", parent=self)
        except Exception as e:
            messagebox.showerror("Error", f"Could not open the 'data' folder.\nDetails: {e}", parent=self)

    def open_privacy_settings(self):
        """Open Privacy Settings main menu"""
        privacy_window = ctk.CTkToplevel(self)
        privacy_window.title("🔒 Privacy Settings")
        privacy_window.geometry("700x600")
        privacy_window.transient(self)
        privacy_window.grab_set()

        # Header
        header = ctk.CTkLabel(
            privacy_window,
            text="🔒 Privacy & Data Management",
            font=("Arial", 28, "bold")
        )
        header.pack(pady=20)

        # Description
        desc = ctk.CTkLabel(
            privacy_window,
            text="Manage your attendance data and privacy settings",
            font=("Arial", 14),
            text_color="gray"
        )
        desc.pack(pady=5)

        # Settings options frame
        options_frame = ctk.CTkFrame(privacy_window, fg_color="transparent")
        options_frame.pack(pady=30, padx=40, fill="both", expand=True)

        # Data Pruning Card
        data_pruning_card = ctk.CTkFrame(options_frame, fg_color="#21262d", corner_radius=15)
        data_pruning_card.pack(fill="x", pady=10, padx=20)

        ctk.CTkLabel(
            data_pruning_card,
            text="🗑️ Data Pruning",
            font=("Arial", 20, "bold"),
            anchor="w"
        ).pack(pady=10, padx=20, anchor="w")

        ctk.CTkLabel(
            data_pruning_card,
            text="Delete attendance records within a specific date range",
            font=("Arial", 12),
            text_color="gray",
            anchor="w"
        ).pack(pady=(0, 10), padx=20, anchor="w")

        ctk.CTkButton(
            data_pruning_card,
            text="Open Data Pruning →",
            command=lambda: self.open_data_pruning(privacy_window),
            font=("Arial", 13, "bold"),
            fg_color="#1f6feb",
            hover_color="#388bfd",
            height=35
        ).pack(pady=(0, 15), padx=20, anchor="e")

        # Placeholder for future settings
        future_card = ctk.CTkFrame(options_frame, fg_color="#21262d", corner_radius=15)
        future_card.pack(fill="x", pady=10, padx=20)

        ctk.CTkLabel(
            future_card,
            text="⚙️ More Settings Coming Soon",
            font=("Arial", 18, "bold"),
            text_color="gray",
            anchor="w"
        ).pack(pady=20, padx=20, anchor="w")

        # Close button
        ctk.CTkButton(
            privacy_window,
            text="Close",
            command=privacy_window.destroy,
            font=("Arial", 14),
            fg_color="gray",
            hover_color="darkgray",
            width=150,
            height=40
        ).pack(pady=20)

    def open_data_pruning(self, parent_window):
        """Open Data Pruning dialog with date list"""
        # Close parent window
        parent_window.destroy()

        pruning_window = ctk.CTkToplevel(self)
        pruning_window.title("Data Pruning - Delete Attendance Records")
        pruning_window.geometry("950x650")
        pruning_window.transient(self)
        pruning_window.grab_set()

        # Main container with two columns
        main_container = ctk.CTkFrame(pruning_window, fg_color="transparent")
        main_container.pack(fill="both", expand=True, padx=20, pady=20)

        main_container.grid_columnconfigure(0, weight=1)
        main_container.grid_columnconfigure(1, weight=1)

        # LEFT COLUMN - Date List
        left_frame = ctk.CTkFrame(main_container, fg_color="#21262d", corner_radius=15)
        left_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 10))

        ctk.CTkLabel(
            left_frame,
            text="📅 Available Dates",
            font=("Arial", 20, "bold")
        ).pack(pady=15)

        ctk.CTkLabel(
            left_frame,
            text="Dates with attendance records:",
            font=("Arial", 12),
            text_color="gray"
        ).pack(pady=(0, 10))

        # Scrollable frame for dates
        dates_scroll = ctk.CTkScrollableFrame(left_frame, fg_color="#161b22", height=450)
        dates_scroll.pack(fill="both", expand=True, padx=15, pady=(0, 15))

        # Load available dates
        try:
            import mysql.connector
            conn = mysql.connector.connect(
                host="localhost",
                username="root",
                password="jahardipmysql@123",
                database="face_recognizer"
            )
            cursor = conn.cursor()

            cursor.execute("""
                SELECT DISTINCT Date, COUNT(*) as count
                FROM attendance
                GROUP BY Date
                ORDER BY Date DESC
            """)
            dates_data = cursor.fetchall()
            conn.close()

            if dates_data:
                for date, count in dates_data:
                    date_card = ctk.CTkFrame(dates_scroll, fg_color="#0d1117", corner_radius=8)
                    date_card.pack(fill="x", pady=5, padx=5)

                    ctk.CTkLabel(
                        date_card,
                        text=f"📆 {date}",
                        font=("Arial", 14, "bold"),
                        anchor="w"
                    ).pack(side="left", padx=10, pady=8)

                    ctk.CTkLabel(
                        date_card,
                        text=f"{count} records",
                        font=("Arial", 12),
                        text_color="gray",
                        anchor="e"
                    ).pack(side="right", padx=10, pady=8)
            else:
                ctk.CTkLabel(
                    dates_scroll,
                    text="No attendance records found",
                    font=("Arial", 14),
                    text_color="gray"
                ).pack(pady=50)

        except Exception as e:
            ctk.CTkLabel(
                dates_scroll,
                text=f"Error loading dates:\n{str(e)}",
                font=("Arial", 12),
                text_color="red"
            ).pack(pady=50)

        # RIGHT COLUMN - Delete Controls
        right_frame = ctk.CTkFrame(main_container, fg_color="#21262d", corner_radius=15)
        right_frame.grid(row=0, column=1, sticky="nsew", padx=(10, 0))

        ctk.CTkLabel(
            right_frame,
            text="🗑️ Data Pruning",
            font=("Arial", 20, "bold")
        ).pack(pady=15)

        ctk.CTkLabel(
            right_frame,
            text="Select date range to delete:",
            font=("Arial", 12),
            text_color="gray"
        ).pack(pady=(0, 20))

        # Date selection frame
        date_frame = ctk.CTkFrame(right_frame, fg_color="transparent")
        date_frame.pack(pady=10, padx=30, fill="x")

        # Start Date
        start_label = ctk.CTkLabel(date_frame, text="Start Date:", font=("Arial", 14, "bold"))
        start_label.grid(row=0, column=0, padx=10, pady=10, sticky="w")

        start_date_var = ctk.StringVar(value="")
        start_entry = ctk.CTkEntry(date_frame, textvariable=start_date_var, width=200, font=("Arial", 13), placeholder_text="YYYY-MM-DD")
        start_entry.grid(row=0, column=1, padx=10, pady=10)

        # End Date
        end_label = ctk.CTkLabel(date_frame, text="End Date:", font=("Arial", 14, "bold"))
        end_label.grid(row=1, column=0, padx=10, pady=10, sticky="w")

        end_date_var = ctk.StringVar(value="")
        end_entry = ctk.CTkEntry(date_frame, textvariable=end_date_var, width=200, font=("Arial", 13), placeholder_text="YYYY-MM-DD")
        end_entry.grid(row=1, column=1, padx=10, pady=10)

        # Info label
        info_label = ctk.CTkLabel(
            right_frame,
            text="",
            font=("Arial", 12),
            text_color="gray",
            wraplength=350
        )
        info_label.pack(pady=15)

        def preview_data():
            """Preview how many records will be deleted"""
            try:
                start_date = start_date_var.get()
                end_date = end_date_var.get()

                # Validate date format
                from datetime import datetime
                datetime.strptime(start_date, "%Y-%m-%d")
                datetime.strptime(end_date, "%Y-%m-%d")

                # Connect to database
                import mysql.connector
                conn = mysql.connector.connect(
                    host="localhost",
                    username="root",
                    password="jahardipmysql@123",
                    database="face_recognizer"
                )
                cursor = conn.cursor()

                # Count records in date range
                cursor.execute(
                    "SELECT COUNT(*) FROM attendance WHERE Date BETWEEN %s AND %s",
                    (start_date, end_date)
                )
                count = cursor.fetchone()[0]

                conn.close()

                info_label.configure(
                    text=f"📊 Found {count} attendance records between {start_date} and {end_date}",
                    text_color="orange"
                )

            except ValueError:
                messagebox.showerror("Invalid Date", "Please enter dates in YYYY-MM-DD format", parent=pruning_window)
            except Exception as e:
                messagebox.showerror("Error", f"Failed to preview data:\n{str(e)}", parent=pruning_window)

        def delete_data():
            """Delete attendance data in the specified date range"""
            try:
                start_date = start_date_var.get()
                end_date = end_date_var.get()

                # Validate date format
                from datetime import datetime
                datetime.strptime(start_date, "%Y-%m-%d")
                datetime.strptime(end_date, "%Y-%m-%d")

                # Confirm deletion
                confirm = messagebox.askyesno(
                    "Confirm Deletion",
                    f"Are you sure you want to DELETE all attendance records\nfrom {start_date} to {end_date}?\n\nThis action CANNOT be undone!",
                    parent=pruning_window
                )

                if not confirm:
                    return

                # Connect to database
                import mysql.connector
                conn = mysql.connector.connect(
                    host="localhost",
                    username="root",
                    password="jahardipmysql@123",
                    database="face_recognizer"
                )
                cursor = conn.cursor()

                # Delete records
                cursor.execute(
                    "DELETE FROM attendance WHERE Date BETWEEN %s AND %s",
                    (start_date, end_date)
                )
                deleted_count = cursor.rowcount

                conn.commit()
                conn.close()

                messagebox.showinfo(
                    "Success",
                    f"Successfully deleted {deleted_count} attendance records!",
                    parent=pruning_window
                )

                info_label.configure(text="✓ Data deleted successfully", text_color="green")

                # Refresh the date list
                pruning_window.destroy()
                self.open_privacy_settings()

            except ValueError:
                messagebox.showerror("Invalid Date", "Please enter dates in YYYY-MM-DD format", parent=pruning_window)
            except Exception as e:
                messagebox.showerror("Error", f"Failed to delete data:\n{str(e)}", parent=pruning_window)

        # Buttons
        button_frame = ctk.CTkFrame(right_frame, fg_color="transparent")
        button_frame.pack(pady=20)

        preview_btn = ctk.CTkButton(
            button_frame,
            text="🔍 Preview",
            command=preview_data,
            font=("Arial", 14, "bold"),
            fg_color="#1f6feb",
            hover_color="#388bfd",
            width=140,
            height=40
        )
        preview_btn.grid(row=0, column=0, padx=5)

        delete_btn = ctk.CTkButton(
            button_frame,
            text="🗑️ Delete Data",
            command=delete_data,
            font=("Arial", 14, "bold"),
            fg_color="#da3633",
            hover_color="#f85149",
            width=140,
            height=40
        )
        delete_btn.grid(row=0, column=1, padx=5)

        # Warning
        warning = ctk.CTkLabel(
            right_frame,
            text="⚠️ Warning: Deleted data cannot be recovered!",
            font=("Arial", 11, "bold"),
            text_color="red",
            wraplength=350
        )
        warning.pack(pady=15)

        # Back button
        back_btn = ctk.CTkButton(
            right_frame,
            text="← Back to Privacy Settings",
            command=lambda: [pruning_window.destroy(), self.open_privacy_settings()],
            font=("Arial", 12),
            fg_color="gray",
            hover_color="darkgray",
            width=200,
            height=35
        )
        back_btn.pack(pady=10)

    def exit_app(self):
        self.controller.destroy()


if __name__ == "__main__":
    app = App()
    app.mainloop()