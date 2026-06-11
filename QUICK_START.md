# ⚡ Quick Start Guide - 5 Minutes Setup

## 🚀 Get Running in 3 Steps

### Step 1: Open Terminal
```bash
# Press Win + R, type 'cmd', press Enter
# Then paste this:
cd C:\Users\Jahardip\OneDrive\Documents\Desktop\attendance_system2\attendance-system-react
```

### Step 2: Start Server
```bash
npm run dev
```

### Step 3: Open Browser
**Go to:** http://localhost:5173

---

## 📱 What Each Page Does

### 1️⃣ Dashboard (Home)
**What:** Overview of everything
**Use:** See stats, access all features
**Quick tip:** Click feature cards to navigate

### 2️⃣ Students
**What:** Manage student database
**Use:**
- Add new students → Fill form → Save
- Take photos → Click "Capture Photos" → Take 50-100 pics
- View students → Check table on right

**Form fields:**
- Name, Roll No, Department, Semester
- Section, Phone, Email, Gender, DOB
- All dropdowns click anywhere!

### 3️⃣ Attendance
**What:** Mark attendance with camera
**Use:**
1. Click "Start Camera"
2. Students face camera
3. Turn left, turn right (liveness check)
4. Auto-marked when recognized
5. Check "Recognized Students" list

### 4️⃣ Analytics
**What:** View reports and stats
**Use:**
- See attendance trends
- Check department performance
- Export reports (CSV/PDF)

### 5️⃣ Privacy
**What:** Manage and delete data
**Use:**
- Delete old records (select dates → preview → delete)
- Export data (CSV/Excel/PDF)
- View security info

---

## 🎯 Common Tasks

### Add a Student (2 minutes)
```
1. Click "Students" in nav
2. Fill the form
3. Click "Save Student"
4. Click "Capture Photos"
5. Take 50+ photos (different angles)
6. Done! ✅
```

### Mark Attendance (5 minutes)
```
1. Click "Attendance"
2. Click "Start Camera"
3. Students line up
4. Each person:
   - Face camera
   - Turn left
   - Turn right
5. Check recognized list
6. Click "Stop Camera"
7. Done! ✅
```

### Export Report (1 minute)
```
1. Click "Analytics"
2. Scroll to bottom
3. Click "Export as CSV"
4. Check Downloads folder
5. Done! ✅
```

### Delete Old Data (2 minutes)
```
1. Click "Privacy"
2. Enter start date
3. Enter end date
4. Click "Preview Records"
5. Click "Delete Data"
6. Confirm deletion
7. Done! ✅
```

---

## 🎨 Navigation Guide

**Top Bar (Navbar):**
- 🏠 **Dashboard**: Home page
- 👨‍🎓 **Students**: Add/manage students
- 📸 **Attendance**: Mark attendance
- 📊 **Analytics**: Reports & charts
- 🔒 **Privacy**: Data management

**Logo (FaceAttend):** Click to return home

---

## ⌨️ Keyboard Shortcuts

| Key | Action |
|-----|--------|
| Home | Dashboard |
| S | Students |
| A | Attendance |
| R | Reports |
| P | Privacy |
| Esc | Close popup |
| Ctrl+P | Print |
| Ctrl+E | Export |
| F5 | Refresh |

---

## 🛑 Stop the Server

When you're done:
1. Go to terminal/command prompt
2. Press: `Ctrl + C`
3. Type: `Y` (if asked)
4. Close terminal

---

## 💡 Pro Tips

✅ **Keep terminal open** while using app
✅ **Bookmark http://localhost:5173** in browser
✅ **Use Chrome** for best performance
✅ **Good lighting** = better face recognition
✅ **Save often** when adding students

---

## 🐛 Problems?

**App won't load:**
- Check terminal for errors
- Try refreshing browser (F5)
- Restart server (Ctrl+C then `npm run dev`)

**Camera not working:**
- Allow browser permission
- Close other apps using camera
- Try different browser

**Can't find student:**
- Check if photos were captured
- Verify name spelling
- Try searching by roll number

---

## 📂 Files & Folders

**Important locations:**
```
attendance-system-react/
├── src/
│   ├── pages/           ← All main pages here
│   ├── components/      ← Reusable parts
│   └── App.jsx          ← Main app file
│
├── USER_GUIDE.md        ← Full detailed guide
├── HOW_TO_RUN.md        ← Setup instructions
└── QUICK_START.md       ← This file!
```

---

## 🎯 Daily Workflow

**Morning routine:**
```bash
1. Open Command Prompt
2. cd attendance-system-react
3. npm run dev
4. Open browser → localhost:5173
5. Click "Attendance"
6. Start camera & mark attendance
```

**Evening routine:**
```bash
1. Go to Analytics
2. Export today's report
3. Save CSV file
4. Stop server (Ctrl+C)
5. Close browser & terminal
```

---

## 📞 Quick Help

**Server not starting?**
→ Run: `npm install` first

**Port already in use?**
→ Close other terminals, try again

**Blank page?**
→ Check browser console (F12), refresh page

**Need detailed help?**
→ Read USER_GUIDE.md (complete manual)

---

## 🚀 Ready to Go!

Your server is already running!

**Open browser now:** http://localhost:5173

**Start with:**
1. Explore Dashboard
2. Add a test student
3. Try marking attendance
4. Check analytics

**Enjoy your modern attendance system! 🎉**
