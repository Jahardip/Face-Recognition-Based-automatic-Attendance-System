# New Privacy Settings functions to replace in main.py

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

    start_date_var = ctk.StringVar(value="YYYY-MM-DD")
    start_entry = ctk.CTkEntry(date_frame, textvariable=start_date_var, width=200, font=("Arial", 13))
    start_entry.grid(row=0, column=1, padx=10, pady=10)

    # End Date
    end_label = ctk.CTkLabel(date_frame, text="End Date:", font=("Arial", 14, "bold"))
    end_label.grid(row=1, column=0, padx=10, pady=10, sticky="w")

    end_date_var = ctk.StringVar(value="YYYY-MM-DD")
    end_entry = ctk.CTkEntry(date_frame, textvariable=end_date_var, width=200, font=("Arial", 13))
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
