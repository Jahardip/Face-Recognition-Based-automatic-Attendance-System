import customtkinter as ctk
from tkinter import messagebox
import mysql.connector

class LoginFrame(ctk.CTkFrame):
    def __init__(self, parent, controller):
        super().__init__(parent, fg_color="transparent")
        self.controller = controller

        # --- Colors ---
        COLOR_CARD = ("#FFFFFF", "#3E3557")
        COLOR_CARD_BORDER = ("#D0D0D0", "#4A40D0")
        COLOR_TEXT = ("#000000", "#E8E0FF")
        COLOR_BTN_HOVER = ("#F0F0F0", "#6A60A0")
        COLOR_ENTRY_BG = ("#F9F9FA", "#342E48") # Background for integrated entry
        
        # --- Security Questions List ---
        self.questions_list = [
            "What is your pet's name?",
            "What is your birth city?",
            "What is your favorite food?",
            "What is your mother's maiden name?",
            "What was the name of your first school?"
        ]

        # --- Login Box ---
        self.login_box = ctk.CTkFrame(self, fg_color=COLOR_CARD, 
                                      border_width=2, 
                                      border_color=COLOR_CARD_BORDER, 
                                      corner_radius=15,
                                      width=400, height=520)
        self.login_box.place(relx=0.5, rely=0.5, anchor="center")
        self.login_box.grid_propagate(False)

        # --- Title ---
        ctk.CTkLabel(self.login_box, text="Admin Login", 
                     font=("times new roman", 30, "bold"),
                     text_color=COLOR_TEXT).pack(pady=(40, 20))

        # --- Username ---
        self.user_entry = ctk.CTkEntry(self.login_box, placeholder_text="Username", 
                                       width=300, height=40, font=("Arial", 14))
        self.user_entry.pack(pady=10)

        # --- Integrated Password Field (New Design) ---
        self.pass_frame = ctk.CTkFrame(self.login_box, width=300, height=40, 
                                       fg_color=COLOR_ENTRY_BG, corner_radius=6,
                                       border_width=2, border_color="#565B5E") # Match default entry border
        self.pass_frame.pack(pady=10)
        self.pass_frame.grid_propagate(False) # Lock frame size

        # Password Entry (Transparent, inside frame)
        self.pass_entry = ctk.CTkEntry(self.pass_frame, placeholder_text="Password", 
                                       show="*", width=255, height=40, font=("Arial", 14),
                                       fg_color="transparent", border_width=0, corner_radius=0)
        self.pass_entry.grid(row=0, column=0, padx=(5, 0))

        # Eye Button (Transparent, inside frame)
        self.eye_btn = ctk.CTkButton(self.pass_frame, text="👁", width=40, height=40,
                                     fg_color="transparent", hover=False, # No hover color
                                     text_color=COLOR_TEXT, font=("Arial", 18),
                                     command=lambda: self.toggle_password(self.pass_entry, self.eye_btn))
        self.eye_btn.grid(row=0, column=1)


        # --- Login Button ---
        self.login_btn = ctk.CTkButton(self.login_box, text="LOGIN", 
                                       width=200, height=40,
                                       font=("Arial", 15, "bold"),
                                       fg_color="#4A40D0", hover_color=COLOR_BTN_HOVER,
                                       command=self.verify_login)
        self.login_btn.pack(pady=20)

        # --- Extra Buttons ---
        extra_frame = ctk.CTkFrame(self.login_box, fg_color="transparent")
        extra_frame.pack(pady=5)

        self.register_btn = ctk.CTkButton(extra_frame, text="Register New User", 
                                          width=140, height=30,
                                          font=("Arial", 12),
                                          fg_color="transparent", border_width=1, 
                                          text_color=COLOR_TEXT,
                                          command=self.open_register_window)
        self.register_btn.grid(row=0, column=0, padx=5)

        self.forgot_btn = ctk.CTkButton(extra_frame, text="Forgot Password?", 
                                        width=140, height=30,
                                        font=("Arial", 12),
                                        fg_color="transparent", 
                                        text_color="#FF5555", hover_color="#442222",
                                        command=self.open_forgot_password_window)
        self.forgot_btn.grid(row=0, column=1, padx=5)

    # =================================================================
    # HELPER: Toggle Password Visibility
    # =================================================================
    def toggle_password(self, entry_widget, btn_widget):
        if entry_widget.cget("show") == "*":
            entry_widget.configure(show="")
            btn_widget.configure(text="🙈")
        else:
            entry_widget.configure(show="*")
            btn_widget.configure(text="👁")

    # =================================================================
    # FUNCTION: LOGIN VERIFICATION
    # =================================================================
    def verify_login(self):
        username = self.user_entry.get()
        password = self.pass_entry.get()

        if username == "" or password == "":
            messagebox.showerror("Error", "All fields are required")
            return

        try:
            conn = mysql.connector.connect(host="localhost", user="root", password="jahardipmysql@123", database="face_recognition")
            my_cursor = conn.cursor()
            
            my_cursor.execute("select * from users where username=%s and password=%s", (username, password))
            row = my_cursor.fetchone()

            if row == None:
                messagebox.showerror("Error", "Invalid Username or Password")
            else:
                self.controller.show_frame("DashboardFrame")
            conn.close()
            
        except Exception as es:
            messagebox.showerror("Error", f"Database Error: {str(es)}")

    # =================================================================
    # FUNCTION: REGISTER WINDOW
    # =================================================================
    def open_register_window(self):
        self.reg_win = ctk.CTkToplevel(self)
        self.reg_win.title("Register User")
        self.reg_win.geometry("400x500")
        self.reg_win.attributes("-topmost", True)

        ctk.CTkLabel(self.reg_win, text="Create Account", font=("Arial", 20, "bold")).pack(pady=20)

        entry_user = ctk.CTkEntry(self.reg_win, placeholder_text="Username", width=250)
        entry_user.pack(pady=10)

        # --- Integrated Password Field (Register) ---
        COLOR_ENTRY_BG = ("#F9F9FA", "#342E48")
        COLOR_TEXT = ("#000000", "#E8E0FF")
        
        pass_frame = ctk.CTkFrame(self.reg_win, width=250, height=35, 
                                       fg_color=COLOR_ENTRY_BG, corner_radius=6,
                                       border_width=2, border_color="#565B5E")
        pass_frame.pack(pady=10)
        pass_frame.grid_propagate(False)

        entry_pass = ctk.CTkEntry(pass_frame, placeholder_text="Password", 
                                       show="*", width=210, height=35, font=("Arial", 14),
                                       fg_color="transparent", border_width=0, corner_radius=0)
        entry_pass.grid(row=0, column=0, padx=(5, 0))

        btn_eye = ctk.CTkButton(pass_frame, text="👁", width=35, height=35,
                                     fg_color="transparent", hover=False,
                                     text_color=COLOR_TEXT, font=("Arial", 18),
                                     command=lambda: self.toggle_password(entry_pass, btn_eye))
        btn_eye.grid(row=0, column=1)


        # Security Question
        ctk.CTkLabel(self.reg_win, text="Select Security Question:", font=("Arial", 12)).pack(pady=(10,0))
        combo_quest = ctk.CTkComboBox(self.reg_win, values=self.questions_list, width=250, state="readonly")
        combo_quest.pack(pady=5)
        combo_quest.set("Select a Question")

        entry_ans = ctk.CTkEntry(self.reg_win, placeholder_text="Security Answer", width=250)
        entry_ans.pack(pady=10)

        def register_data():
            if entry_user.get()=="" or entry_pass.get()=="" or combo_quest.get()=="Select a Question" or entry_ans.get()=="":
                messagebox.showerror("Error", "All fields are required", parent=self.reg_win)
                return
            
            try:
                conn = mysql.connector.connect(host="localhost", user="root", password="jahardipmysql@123", database="face_recognition")
                my_cursor = conn.cursor()
                
                my_cursor.execute("select * from users where username=%s", (entry_user.get(),))
                if my_cursor.fetchone() is not None:
                    messagebox.showerror("Error", "User already exists", parent=self.reg_win)
                    conn.close()
                    return

                query = "insert into users (username, password, security_question, security_answer) values (%s, %s, %s, %s)"
                my_cursor.execute(query, (entry_user.get(), entry_pass.get(), combo_quest.get(), entry_ans.get()))
                conn.commit()
                conn.close()
                messagebox.showinfo("Success", "Registered Successfully", parent=self.reg_win)
                self.reg_win.destroy()
            except Exception as es:
                messagebox.showerror("Error", f"Error: {str(es)}", parent=self.reg_win)

        ctk.CTkButton(self.reg_win, text="Register", command=register_data, fg_color="green").pack(pady=20)

    # =================================================================
    # FUNCTION: FORGOT PASSWORD WINDOW
    # =================================================================
    def open_forgot_password_window(self):
        self.forgot_win = ctk.CTkToplevel(self)
        self.forgot_win.title("Reset Password")
        self.forgot_win.geometry("400x500")
        self.forgot_win.attributes("-topmost", True)

        ctk.CTkLabel(self.forgot_win, text="Reset Password", font=("Arial", 20, "bold")).pack(pady=20)

        entry_user = ctk.CTkEntry(self.forgot_win, placeholder_text="Username", width=250)
        entry_user.pack(pady=10)

        ctk.CTkLabel(self.forgot_win, text="Select Security Question:", font=("Arial", 12)).pack(pady=(10,0))
        combo_quest = ctk.CTkComboBox(self.forgot_win, values=self.questions_list, width=250, state="readonly")
        combo_quest.pack(pady=5)
        combo_quest.set("Select a Question")

        entry_ans = ctk.CTkEntry(self.forgot_win, placeholder_text="Security Answer", width=250)
        entry_ans.pack(pady=10)
        
        # --- Integrated Password Field (Reset) ---
        COLOR_ENTRY_BG = ("#F9F9FA", "#342E48")
        COLOR_TEXT = ("#000000", "#E8E0FF")
        
        pass_frame = ctk.CTkFrame(self.forgot_win, width=250, height=35, 
                                       fg_color=COLOR_ENTRY_BG, corner_radius=6,
                                       border_width=2, border_color="#565B5E")
        pass_frame.pack(pady=10)
        pass_frame.grid_propagate(False)

        entry_new_pass = ctk.CTkEntry(pass_frame, placeholder_text="New Password", 
                                       show="*", width=210, height=35, font=("Arial", 14),
                                       fg_color="transparent", border_width=0, corner_radius=0)
        entry_new_pass.grid(row=0, column=0, padx=(5, 0))

        btn_eye = ctk.CTkButton(pass_frame, text="👁", width=35, height=35,
                                     fg_color="transparent", hover=False,
                                     text_color=COLOR_TEXT, font=("Arial", 18),
                                     command=lambda: self.toggle_password(entry_new_pass, btn_eye))
        btn_eye.grid(row=0, column=1)


        def reset_data():
            if entry_user.get()=="" or combo_quest.get()=="Select a Question" or entry_ans.get()=="" or entry_new_pass.get()=="":
                messagebox.showerror("Error", "All fields are required", parent=self.forgot_win)
                return
            
            try:
                conn = mysql.connector.connect(host="localhost", user="root", password="jahardipmysql@123", database="face_recognition")
                my_cursor = conn.cursor()
                
                query = "select * from users where username=%s and security_question=%s and security_answer=%s"
                my_cursor.execute(query, (entry_user.get(), combo_quest.get(), entry_ans.get()))
                row = my_cursor.fetchone()

                if row == None:
                    messagebox.showerror("Error", "Incorrect Security Details", parent=self.forgot_win)
                else:
                    my_cursor.execute("update users set password=%s where username=%s", (entry_new_pass.get(), entry_user.get()))
                    conn.commit()
                    conn.close()
                    messagebox.showinfo("Success", "Password Reset Successfully!", parent=self.forgot_win)
                    self.forgot_win.destroy()

            except Exception as es:
                messagebox.showerror("Error", f"Error: {str(es)}", parent=self.forgot_win)

        ctk.CTkButton(self.forgot_win, text="Reset Password", command=reset_data, fg_color="orange").pack(pady=20)