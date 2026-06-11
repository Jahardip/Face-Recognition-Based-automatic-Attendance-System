# 🚀 How to Run the React Attendance System

## Step-by-Step Instructions

### Method 1: Using Command Prompt (Recommended)

1. **Open Command Prompt**
   - Press `Win + R`
   - Type `cmd`
   - Press Enter

2. **Navigate to the project folder**
   ```bash
   cd C:\Users\Jahardip\OneDrive\Documents\Desktop\attendance_system2\attendance-system-react
   ```

3. **Install dependencies (only needed first time)**
   ```bash
   npm install
   ```

4. **Start the development server**
   ```bash
   npm run dev
   ```

5. **Open your browser**
   - The terminal will show a URL like: `http://localhost:5173`
   - Copy that URL and paste it in your browser
   - OR just open your browser and go to: **http://localhost:5173**

6. **To stop the server**
   - Press `Ctrl + C` in the terminal
   - Type `Y` if asked to terminate

---

### Method 2: Using PowerShell

1. **Open PowerShell**
   - Right-click on the `attendance-system-react` folder
   - Select "Open in Terminal" or "Open PowerShell window here"

2. **Run the server**
   ```powershell
   npm run dev
   ```

3. **Open browser**
   - Go to: **http://localhost:5173**

---

### Method 3: Using VS Code (If you have it)

1. **Open VS Code**

2. **Open the folder**
   - File → Open Folder
   - Select `attendance-system-react` folder

3. **Open Terminal in VS Code**
   - Press `` Ctrl + ` `` (backtick)
   - Or go to: Terminal → New Terminal

4. **Run the server**
   ```bash
   npm run dev
   ```

5. **Click the link**
   - VS Code will show a clickable link in the terminal
   - Click it or go to: **http://localhost:5173**

---

## 🎯 Quick Start (Copy-Paste These Commands)

Open Command Prompt and paste these one by one:

```bash
cd C:\Users\Jahardip\OneDrive\Documents\Desktop\attendance_system2\attendance-system-react

npm run dev
```

Then open your browser to: **http://localhost:5173**

---

## ✅ What You Should See

When the server starts successfully, you'll see:

```
VITE v5.x.x  ready in xxx ms

➜  Local:   http://localhost:5173/
➜  Network: use --host to expose
➜  press h + enter to show help
```

Your browser should show:
- A beautiful dark-themed dashboard
- Purple gradient colors
- Navigation bar with "FaceAttend" logo
- Stats cards showing attendance data
- Feature cards for Students, Attendance, and Analytics

---

## 🐛 Troubleshooting

**Problem: "npm is not recognized"**
- Install Node.js from: https://nodejs.org/
- Restart your computer
- Try again

**Problem: "Port 5173 is already in use"**
- Another app is using that port
- Close other terminal windows
- Or the server might already be running!

**Problem: Dependencies error**
- Run: `npm install` first
- Then try: `npm run dev` again

**Problem: Blank page**
- Check browser console (F12)
- Make sure you're on: http://localhost:5173
- Try refreshing the page (F5)

---

## 📱 Access from Phone (Same Network)

1. Start the dev server
2. Run: `npm run dev -- --host`
3. Find your computer's IP address (run `ipconfig` in cmd)
4. On your phone, open: `http://YOUR_IP:5173`

---

## 🛑 How to Stop

- In the terminal, press: `Ctrl + C`
- Type `Y` when asked
- Close the terminal window

---

**Need help? The application is ready to run!** 🎉
