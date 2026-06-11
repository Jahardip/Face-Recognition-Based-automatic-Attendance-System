# 🚀 Backend Setup Guide

## Quick Option: Use Your Existing Python System

You already have a working Python attendance system with all dependencies installed!

### Option 1: Bridge Existing System to React (Recommended - 5 minutes)

Instead of reinstalling everything, let's use your existing Attendance_System folder:

```bash
cd C:\Users\Jahardip\OneDrive\Documents\Desktop\attendance_system2\Attendance_System

# Run the integrated backend
python integrated_backend.py
```

I'll create a bridge file that uses your existing code!

---

##Option 2: Install Fresh Backend (If you want separate installation)

### Prerequisites
1. Install Visual Studio Build Tools (for face-recognition)
   - Download: https://visualstudio.microsoft.com/visual-cpp-build-tools/
   - Install "Desktop development with C++"

### Install Dependencies
```bash
cd backend
pip install Flask flask-cors
pip install --use-deprecated=legacy-resolver face-recognition
pip install opencv-python
```

---

## What the Backend Does

✅ **Student Management API**
- Add students to database
- Get list of students
- Store student photos

✅ **Face Recognition Training**
- Receive photos from React frontend
- Train face recognition model
- Save face encodings

✅ **Attendance Recognition**
- Recognize faces in real-time
- Mark attendance automatically
- Liveness detection

✅ **Analytics API**
- Get attendance statistics
- Generate reports
- Export data

---

## API Endpoints

**Base URL:** `http://localhost:5000/api`

### Students
- `POST /students` - Add new student
- `GET /students` - Get all students

### Photos & Training
- `POST /upload-photos` - Upload and train photos

### Attendance
- `POST /recognize-face` - Recognize face from image
- `POST /mark-attendance` - Mark attendance
- `GET /attendance` - Get attendance records

### Analytics
- `GET /analytics/stats` - Get statistics

### Privacy
- `POST /attendance/delete` - Delete records by date range

---

## Next Steps

I'll create an integrated backend that uses your existing Python code!
