"""
Flask Backend for Face Recognition Attendance System
Connects React frontend with face recognition and MySQL database
Uses OpenCV LBPH face recognizer (same as the original system)
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
import mysql.connector
import cv2
import numpy as np
import base64
import os
from datetime import datetime
import pickle
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from apscheduler.schedulers.background import BackgroundScheduler
import atexit

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50MB max for group photos
CORS(app)  # Enable CORS for React frontend

# Database configuration
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': 'jahardipmysql@123',
    'database': 'face_recognizer'
}

# Email configuration - UPDATE THESE WITH YOUR CREDENTIALS
EMAIL_CONFIG = {
    'smtp_server': 'smtp.gmail.com',
    'smtp_port': 587,
    'sender_email': 'your_email@gmail.com',  # Update with your email
    'sender_password': 'your_app_password',   # Use App Password for Gmail
    'sender_name': 'Attendance System'
}

# Paths - relative to the backend folder
BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
PARENT_DIR = os.path.dirname(BACKEND_DIR)
ATTENDANCE_SYSTEM_DIR = os.path.join(PARENT_DIR, 'Attendance_System')

# Use the classifier from Attendance_System
CLASSIFIER_PATH = os.path.join(ATTENDANCE_SYSTEM_DIR, 'classifier.xml')
HAAR_PATH = os.path.join(ATTENDANCE_SYSTEM_DIR, 'haarcascade_frontalface_default.xml')
DNN_PROTO = os.path.join(ATTENDANCE_SYSTEM_DIR, 'deploy.prototxt')
DNN_MODEL = os.path.join(ATTENDANCE_SYSTEM_DIR, 'res10_300x300_ssd_iter_140000.caffemodel')

# Folders for photos
PHOTOS_DIR = os.path.join(ATTENDANCE_SYSTEM_DIR, 'data')

# Ensure directories exist
os.makedirs(PHOTOS_DIR, exist_ok=True)

# Initialize face detection models
face_cascade = None
dnn_net = None

def init_face_detection():
    """Initialize face detection models"""
    global face_cascade, dnn_net

    # Try to load DNN model (more accurate)
    try:
        if os.path.exists(DNN_PROTO) and os.path.exists(DNN_MODEL):
            dnn_net = cv2.dnn.readNetFromCaffe(DNN_PROTO, DNN_MODEL)
            print("[OK] DNN model loaded successfully")
    except Exception as e:
        print(f"[WARN] DNN load failed: {e}")
        dnn_net = None

    # Load Haar cascade as fallback
    if os.path.exists(HAAR_PATH):
        face_cascade = cv2.CascadeClassifier(HAAR_PATH)
        if face_cascade.empty():
            face_cascade = None
            print("[WARN] Haar cascade not loaded")
        else:
            print("[OK] Haar cascade loaded successfully")
    else:
        # Try OpenCV's built-in cascade
        face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
        if not face_cascade.empty():
            print("[OK] OpenCV built-in Haar cascade loaded")

def detect_faces_dnn(frame, conf_threshold=0.6):
    """DNN face detection - more accurate than Haar"""
    if dnn_net is None:
        return []

    (h, w) = frame.shape[:2]
    blob = cv2.dnn.blobFromImage(cv2.resize(frame, (300, 300)), 1.0,
                                 (300, 300), (104.0, 177.0, 123.0))
    dnn_net.setInput(blob)
    detections = dnn_net.forward()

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

def detect_faces_haar(gray, minSize=(50, 50)):
    """Haar cascade face detection - fallback"""
    if face_cascade is None:
        return []
    faces = face_cascade.detectMultiScale(
        gray, scaleFactor=1.1, minNeighbors=6, minSize=minSize
    )
    return list(faces) if len(faces) > 0 else []

def detect_faces(frame):
    """Detect faces using Haar cascade (DNN disabled due to errors)"""
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY) if len(frame.shape) == 3 else frame

    # Use Haar cascade directly (DNN has compatibility issues)
    faces = detect_faces_haar(gray)

    return faces

# Database connection helper
def get_db_connection():
    """Create database connection"""
    return mysql.connector.connect(**DB_CONFIG)

# ==================== STUDENT ENDPOINTS ====================

@app.route('/api/students', methods=['POST'])
def add_student():
    """Add new student to database"""
    try:
        data = request.json

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Get the next Student_id by finding the maximum existing ID
        cursor.execute("SELECT MAX(CAST(Student_id AS UNSIGNED)) as max_id FROM student")
        result = cursor.fetchone()
        max_id = result['max_id'] if result and result['max_id'] else 0
        new_student_id = str(max_id + 1)

        cursor.execute("""
            INSERT INTO student (Student_id, Name, Roll, Dep, Designation, JoiningDate, Phone, Email, Gender, Dob)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            new_student_id,
            data['name'],
            data['rollNo'],
            data['department'],
            data.get('designation', ''),
            data.get('joiningDate', ''),
            data['phone'],
            data['email'],
            data['gender'],
            data['dob']
        ))

        conn.commit()
        cursor.close()
        conn.close()

        return jsonify({
            'success': True,
            'message': 'Student added successfully',
            'student_id': new_student_id
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500

@app.route('/api/students', methods=['GET'])
def get_students():
    """Get all students"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("SELECT * FROM student ORDER BY Student_id DESC")
        students = cursor.fetchall()

        cursor.close()
        conn.close()

        return jsonify({
            'success': True,
            'students': students
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500

@app.route('/api/students/<int:student_id>', methods=['PUT'])
def update_student(student_id):
    """Update student details"""
    try:
        data = request.json

        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE student
            SET Name=%s, Roll=%s, Dep=%s, Designation=%s, JoiningDate=%s, Phone=%s, Email=%s, Gender=%s, Dob=%s
            WHERE Student_id=%s
        """, (
            data['name'],
            data['rollNo'],
            data['department'],
            data.get('designation', ''),
            data.get('joiningDate', ''),
            data['phone'],
            data['email'],
            data['gender'],
            data['dob'],
            student_id
        ))

        conn.commit()
        cursor.close()
        conn.close()

        return jsonify({
            'success': True,
            'message': 'Student updated successfully'
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500

@app.route('/api/students/<int:student_id>', methods=['DELETE'])
def delete_student(student_id):
    """Delete student and their data"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # Delete attendance records
        cursor.execute("DELETE FROM attendance WHERE Student_id=%s", (student_id,))

        # Delete student
        cursor.execute("DELETE FROM student WHERE Student_id=%s", (student_id,))

        conn.commit()
        cursor.close()
        conn.close()

        # Delete student photos folder
        student_folder = os.path.join(PHOTOS_DIR, f"user.{student_id}")
        if os.path.exists(student_folder):
            import shutil
            shutil.rmtree(student_folder)

        return jsonify({
            'success': True,
            'message': 'Student deleted successfully'
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500

# ==================== PHOTO UPLOAD & TRAINING ====================

@app.route('/api/upload-photos', methods=['POST'])
def upload_photos():
    """Upload student photos and train face recognition"""
    try:
        data = request.json
        student_id = data['studentId']
        photos = data['photos']  # Base64 encoded images

        # Create student folder (format: user.{student_id})
        student_folder = os.path.join(PHOTOS_DIR, f"user.{student_id}")
        os.makedirs(student_folder, exist_ok=True)

        # Save photos
        saved_count = 0
        for idx, photo_base64 in enumerate(photos):
            try:
                # Decode base64 image
                img_data = base64.b64decode(photo_base64.split(',')[1])
                nparr = np.frombuffer(img_data, np.uint8)
                img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

                if img is None:
                    continue

                # Detect faces
                faces = detect_faces(img)

                if len(faces) > 0:
                    # Get the largest face
                    x, y, w, h = max(faces, key=lambda f: f[2] * f[3])

                    # Extract face ROI
                    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
                    face_roi = gray[y:y+h, x:x+w]
                    face_roi = cv2.resize(face_roi, (100, 100))
                    face_roi = cv2.equalizeHist(face_roi)

                    # Save face image
                    photo_path = os.path.join(student_folder, f"{student_id}.{saved_count + 1}.jpg")
                    cv2.imwrite(photo_path, face_roi)
                    saved_count += 1

            except Exception as e:
                print(f"Error processing photo {idx}: {e}")
                continue

        if saved_count == 0:
            return jsonify({
                'success': False,
                'message': 'No faces detected in photos'
            }), 400

        # Retrain the classifier
        train_result = train_classifier()

        if train_result['success']:
            return jsonify({
                'success': True,
                'message': f'Uploaded {saved_count} photos and trained classifier successfully'
            })
        else:
            return jsonify({
                'success': True,
                'message': f'Uploaded {saved_count} photos. Training failed: {train_result["message"]}'
            })

    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500

def train_classifier():
    """Train LBPH face recognizer with all student photos"""
    try:
        faces = []
        ids = []

        # Iterate through all student folders
        for folder_name in os.listdir(PHOTOS_DIR):
            folder_path = os.path.join(PHOTOS_DIR, folder_name)

            if not os.path.isdir(folder_path):
                continue

            # Extract student ID from folder name (format: user.{id})
            if folder_name.startswith('user.'):
                try:
                    student_id = int(folder_name.split('.')[1])
                except (ValueError, IndexError):
                    continue
            else:
                continue

            # Load all face images in the folder
            for img_name in os.listdir(folder_path):
                if img_name.lower().endswith(('.jpg', '.jpeg', '.png')):
                    img_path = os.path.join(folder_path, img_name)

                    try:
                        img = cv2.imread(img_path, cv2.IMREAD_GRAYSCALE)
                        if img is not None:
                            # Resize if needed
                            if img.shape != (100, 100):
                                img = cv2.resize(img, (100, 100))

                            faces.append(img)
                            ids.append(student_id)
                    except Exception as e:
                        print(f"Error loading {img_path}: {e}")
                        continue

        if len(faces) == 0:
            return {'success': False, 'message': 'No training data found'}

        # Create and train the recognizer
        recognizer = cv2.face.LBPHFaceRecognizer_create(radius=1, neighbors=8)
        recognizer.train(faces, np.array(ids))

        # Save the classifier
        recognizer.write(CLASSIFIER_PATH)

        print(f"[OK] Classifier trained with {len(faces)} faces from {len(set(ids))} students")

        return {'success': True, 'message': f'Trained with {len(faces)} faces'}

    except Exception as e:
        return {'success': False, 'message': str(e)}

# ==================== ANTI-SPOOF ANALYSIS ====================

def analyze_spoof(img, face_coords=None):
    """Analyze image for spoof attempts (photos/screens) using OpenCV-only techniques.
    Returns: {'is_spoof': bool, 'score': int (0-100), 'reason': str}
    """
    score = 0
    reasons = []

    try:
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

        # If face coordinates provided, crop to face region for analysis
        if face_coords is not None:
            x, y, w, h = face_coords
            # Add some padding around face
            pad = int(w * 0.1)
            y1 = max(0, y - pad)
            y2 = min(img.shape[0], y + h + pad)
            x1 = max(0, x - pad)
            x2 = min(img.shape[1], x + w + pad)
            face_color = img[y1:y2, x1:x2]
            face_gray = gray[y1:y2, x1:x2]
        else:
            face_color = img
            face_gray = gray

        if face_gray.size == 0 or face_color.size == 0:
            return {'is_spoof': False, 'score': 0, 'reason': 'No face region to analyze'}

        # Resize for consistent analysis
        face_gray = cv2.resize(face_gray, (200, 200))
        face_color = cv2.resize(face_color, (200, 200))

        # --- Signal 1: Laplacian Variance (texture/sharpness) ---
        # Real faces have micro-texture, printed photos are flat
        laplacian = cv2.Laplacian(face_gray, cv2.CV_64F)
        lap_var = laplacian.var()

        if lap_var < 35:
            score += 30
            reasons.append(f'Low texture (Laplacian: {lap_var:.1f})')
        elif lap_var < 60:
            score += 15
            reasons.append(f'Medium texture (Laplacian: {lap_var:.1f})')

        # --- Signal 2: Color Channel Variance (skin realism) ---
        # Real skin has natural color variation, prints/screens are more uniform
        hsv = cv2.cvtColor(face_color, cv2.COLOR_BGR2HSV)
        s_std = np.std(hsv[:, :, 1])  # Saturation variation

        if s_std < 15:
            score += 25
            reasons.append(f'Flat color (Saturation std: {s_std:.1f})')

        # --- Signal 3: Edge Density ---
        # Real faces have complex edges, flat photos have fewer
        edges = cv2.Canny(face_gray, 50, 150)
        edge_density = np.sum(edges > 0) / edges.size

        if edge_density < 0.03:
            score += 25
            reasons.append(f'Low edge density ({edge_density:.3f})')

        # --- Signal 4: High-Frequency Analysis (screen/moiré detection) ---
        dft = cv2.dft(np.float32(face_gray), flags=cv2.DFT_COMPLEX_OUTPUT)
        dft_shift = np.fft.fftshift(dft)
        magnitude = cv2.magnitude(dft_shift[:, :, 0], dft_shift[:, :, 1])

        rows, cols = face_gray.shape
        crow, ccol = rows // 2, cols // 2
        mask_size = min(rows, cols) // 4
        low_freq = np.sum(magnitude[crow - mask_size:crow + mask_size, ccol - mask_size:ccol + mask_size])
        total_energy = np.sum(magnitude) + 1e-6
        hf_ratio = 1 - (low_freq / total_energy)

        if hf_ratio > 0.85:
            score += 20
            reasons.append(f'Screen pattern detected (HF ratio: {hf_ratio:.2f})')

        is_spoof = score >= 45
        reason_text = '; '.join(reasons) if reasons else 'No spoof indicators detected'

        print(f"[AntiSpoof] Score: {score}/100, Spoof: {is_spoof}, Lap: {lap_var:.1f}, S_std: {s_std:.1f}, Edge: {edge_density:.3f}, HF: {hf_ratio:.2f}")

        return {
            'is_spoof': is_spoof,
            'score': score,
            'reason': reason_text
        }

    except Exception as e:
        print(f"[AntiSpoof] Error: {e}")
        return {'is_spoof': False, 'score': 0, 'reason': f'Analysis error: {str(e)}'}

# ==================== ATTENDANCE RECOGNITION ====================

@app.route('/api/recognize-face', methods=['POST'])
def recognize_face():
    """Recognize face from camera image using LBPH"""
    try:
        data = request.json
        image_base64 = data['image']
        selected_date = data.get('date', datetime.now().strftime('%Y-%m-%d'))
        selected_purpose = data.get('purpose', '')

        # Check if classifier exists
        if not os.path.exists(CLASSIFIER_PATH):
            return jsonify({
                'success': False,
                'message': 'Face recognition model not trained. Please add students and capture photos first.'
            }), 400

        # Decode image
        img_data = base64.b64decode(image_base64.split(',')[1])
        nparr = np.frombuffer(img_data, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        if img is None:
            return jsonify({
                'success': False,
                'message': 'Invalid image data'
            }), 400

        # Load recognizer
        recognizer = cv2.face.LBPHFaceRecognizer_create(radius=1, neighbors=8)
        recognizer.read(CLASSIFIER_PATH)

        # Detect faces
        faces = detect_faces(img)
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

        recognized_students = []
        already_marked_students = []  # Students whose attendance is already marked
        # Threshold for face recognition matching
        # Lower value = more strict matching (0 = perfect match)
        UNKNOWN_THRESHOLD = 200
        MIN_CONFIDENCE = 0

        # Track if any face was detected but not recognized
        faces_detected_but_not_recognized = False

        # Check if no faces detected at all
        if len(faces) == 0:
            return jsonify({
                'success': True,
                'recognized': False,
                'message': 'No face detected. Please position your face in front of the camera.',
                'students': [],
                'photoDetected': False,
                'spoofInfo': None
            })

        # Run anti-spoof analysis on the first (largest) face
        first_face = faces[0]
        spoof_result = analyze_spoof(img, face_coords=tuple(first_face))
        spoof_info = {'score': spoof_result['score'], 'reason': spoof_result['reason']}

        # If spoof detected, block recognition immediately
        if spoof_result['is_spoof']:
            return jsonify({
                'success': True,
                'recognized': False,
                'message': 'Photo/screen detected! Please use your real face.',
                'students': [],
                'photoDetected': True,
                'spoofInfo': spoof_info
            })

        for (x, y, w, h) in faces:
            try:
                # Extract and preprocess face ROI
                face_roi = gray[y:y+h, x:x+w]

                # Validate face region is not empty
                if face_roi.size == 0 or w <= 0 or h <= 0:
                    print(f"[Recognition] Skipping invalid face region: w={w}, h={h}")
                    continue

                face_roi = cv2.resize(face_roi, (100, 100))
                face_roi = cv2.equalizeHist(face_roi)

                # Predict
                student_id, distance = recognizer.predict(face_roi)

                print(f"[Recognition] Student ID: {student_id}, Distance: {distance}, Threshold: {UNKNOWN_THRESHOLD}")

                if distance <= UNKNOWN_THRESHOLD:
                    # Get student info from database
                    conn = get_db_connection()
                    cursor = conn.cursor(dictionary=True)
                    cursor.execute("SELECT * FROM student WHERE Student_id = %s", (student_id,))
                    student = cursor.fetchone()
                    cursor.close()
                    conn.close()

                    if student:
                        confidence = round(100 - (distance / UNKNOWN_THRESHOLD * 100), 2)
                        confidence = max(0, min(100, confidence))  # Clamp between 0-100

                        # Check if confidence meets minimum threshold
                        if confidence >= MIN_CONFIDENCE:
                            # Check if attendance already marked for same date AND purpose
                            conn2 = get_db_connection()
                            cursor2 = conn2.cursor(dictionary=True)
                            cursor2.execute("""
                                SELECT * FROM attendance
                                WHERE Student_id = %s AND Date = %s AND Subject = %s
                            """, (student_id, selected_date, selected_purpose))
                            existing_attendance = cursor2.fetchone()
                            cursor2.close()
                            conn2.close()

                            student['confidence'] = confidence
                            student['distance'] = round(distance, 2)

                            if existing_attendance:
                                # Student already marked - add to separate list
                                student['attendanceMarked'] = True
                                student['markedAt'] = str(existing_attendance['Time'])
                                student['actualStatus'] = existing_attendance['Status']  # Include actual status (Present/Absent)
                                already_marked_students.append(student)
                                print(f"[Recognition] Match found: {student['Name']} (Confidence: {confidence}%) - Attendance already marked at {existing_attendance['Time']} as {existing_attendance['Status']}")
                            else:
                                # Student needs verification - add to main list
                                student['attendanceMarked'] = False
                                recognized_students.append(student)
                                print(f"[Recognition] Match found: {student['Name']} (Confidence: {confidence}%)")
                        else:
                            print(f"[Recognition] Low confidence match rejected: {student['Name']} (Confidence: {confidence}%, Min: {MIN_CONFIDENCE}%)")
                            faces_detected_but_not_recognized = True
                    else:
                        print(f"[Recognition] Student ID {student_id} not found in database")
                        faces_detected_but_not_recognized = True
                else:
                    print(f"[Recognition] Distance {distance} exceeds threshold {UNKNOWN_THRESHOLD}, face not recognized")
                    faces_detected_but_not_recognized = True

            except Exception as e:
                print(f"Error recognizing face: {e}")
                continue

        # Return appropriate response based on results
        print(f"[DEBUG] Response: recognized_students={len(recognized_students)}, already_marked={len(already_marked_students)}")
        if len(recognized_students) > 0:
            # Students who need liveness verification
            print(f"[DEBUG] Returning {len(recognized_students)} recognized students: {[s['Name'] for s in recognized_students]}")
            return jsonify({
                'success': True,
                'recognized': True,
                'message': f'Recognized {len(recognized_students)} student(s)',
                'students': recognized_students,
                'alreadyMarkedStudents': already_marked_students,
                'requiresLiveness': True,
                'photoDetected': False,
                'spoofInfo': spoof_info
            })
        elif len(already_marked_students) > 0:
            # Only students with already marked attendance
            student_names = ', '.join([s['Name'] for s in already_marked_students])
            return jsonify({
                'success': True,
                'recognized': True,
                'message': f'Attendance already marked for {student_names}',
                'students': [],
                'alreadyMarkedStudents': already_marked_students,
                'requiresLiveness': False,
                'photoDetected': False,
                'spoofInfo': spoof_info
            })
        else:
            return jsonify({
                'success': True,
                'recognized': False,
                'message': 'Face not recognized. You may not be registered in the system.',
                'students': [],
                'alreadyMarkedStudents': [],
                'photoDetected': False,
                'spoofInfo': spoof_info
            })

    except Exception as e:
        import traceback
        print(f"[Recognition ERROR] {str(e)}")
        traceback.print_exc()
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500

@app.route('/api/group-attendance', methods=['POST'])
def group_attendance():
    """Recognize multiple faces from an uploaded group photo"""
    try:
        data = request.json
        image_base64 = data['image']
        selected_date = data.get('date', datetime.now().strftime('%Y-%m-%d'))

        if not os.path.exists(CLASSIFIER_PATH):
            return jsonify({
                'success': False,
                'message': 'Face recognition model not trained. Please add students and capture photos first.'
            }), 400

        # Decode image
        img_data = base64.b64decode(image_base64.split(',')[1])
        nparr = np.frombuffer(img_data, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        if img is None:
            return jsonify({'success': False, 'message': 'Invalid image data'}), 400

        # Load recognizer
        recognizer = cv2.face.LBPHFaceRecognizer_create(radius=1, neighbors=8)
        recognizer.read(CLASSIFIER_PATH)

        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

        # Try DNN first (better for group photos), fallback to Haar
        faces = detect_faces_dnn(img, conf_threshold=0.5) if dnn_net is not None else []
        if len(faces) == 0:
            faces = detect_faces_haar(gray, minSize=(30, 30))

        print(f"[Group Attendance] Detected {len(faces)} faces in group photo")

        if len(faces) == 0:
            return jsonify({
                'success': False,
                'message': 'No faces detected in the photo. Try a clearer image.',
                'students': [], 'total_faces': 0
            })

        recognized_students = []
        already_marked_students = []
        unrecognized_count = 0
        seen_ids = set()
        # Group photos: faces are smaller so distances are higher than live camera
        UNKNOWN_THRESHOLD = 115
        MIN_CONFIDENCE = 25
        all_distances = []  # Track all distances for debugging

        for (x, y, w, h) in faces:
            try:
                face_roi = gray[y:y+h, x:x+w]
                if face_roi.size == 0 or w <= 0 or h <= 0:
                    continue

                face_roi = cv2.resize(face_roi, (100, 100))
                face_roi = cv2.equalizeHist(face_roi)

                student_id, distance = recognizer.predict(face_roi)
                all_distances.append({'id': int(student_id), 'distance': round(float(distance), 2), 'x': int(x), 'y': int(y)})
                print(f"[Group] Face at ({x},{y}): ID={student_id}, Distance={distance}", flush=True)

                if distance <= UNKNOWN_THRESHOLD:
                    if student_id in seen_ids:
                        continue
                    seen_ids.add(student_id)

                    conn = get_db_connection()
                    cursor = conn.cursor(dictionary=True)
                    cursor.execute("SELECT * FROM student WHERE Student_id = %s", (student_id,))
                    student = cursor.fetchone()
                    cursor.close()
                    conn.close()

                    if student:
                        # Better confidence scale: 0 distance = 100%, 200 distance = 0%
                        confidence = round(max(0, 100 - (distance / 2)), 2)
                        student['confidence'] = confidence
                        student['distance'] = round(distance, 2)
                        student['face_location'] = {'x': int(x), 'y': int(y), 'w': int(w), 'h': int(h)}

                        # Check if already marked for the date
                        conn2 = get_db_connection()
                        cursor2 = conn2.cursor(dictionary=True)
                        cursor2.execute("SELECT * FROM attendance WHERE Student_id = %s AND Date = %s", (student_id, selected_date))
                        existing = cursor2.fetchone()
                        cursor2.close()
                        conn2.close()

                        if existing:
                            student['already_marked'] = True
                            student['actualStatus'] = existing['Status']
                            already_marked_students.append(student)
                        else:
                            student['already_marked'] = False
                            recognized_students.append(student)

                        print(f"[Group] Recognized: {student['Name']} ({confidence}%)")
                    else:
                        unrecognized_count += 1
                else:
                    unrecognized_count += 1
            except Exception as e:
                print(f"[Group] Error processing face: {e}")
                unrecognized_count += 1

        print(f"[Group] All distances: {all_distances}", flush=True)
        print(f"[Group] Threshold: {UNKNOWN_THRESHOLD}, Recognized: {len(recognized_students)}, Unrecognized: {unrecognized_count}", flush=True)

        return jsonify({
            'success': True,
            'message': f'Detected {len(faces)} faces, recognized {len(recognized_students)} students',
            'students': recognized_students,
            'already_marked': already_marked_students,
            'total_faces': len(faces),
            'recognized_count': len(recognized_students),
            'unrecognized_count': unrecognized_count,
            'already_marked_count': len(already_marked_students),
            'debug_distances': all_distances
        })

    except Exception as e:
        import traceback
        print(f"[Group Attendance ERROR] {str(e)}")
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/mark-attendance', methods=['POST'])
def mark_attendance():
    """Mark attendance for recognized student"""
    try:
        data = request.json
        student_id = data['studentId']
        status = data.get('status', 'Present')  # Default to Present, but allow Absent
        date = data.get('date', datetime.now().strftime('%Y-%m-%d'))  # Use provided date or default to today
        subject = data.get('subject', 'General')  # Get subject, default to 'General'

        print(f"[Mark Attendance] Student ID: {student_id}, Status: {status}, Date: {date}, Subject: {subject}")

        # Get student info
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True, buffered=True)

        cursor.execute("SELECT * FROM student WHERE Student_id = %s", (student_id,))
        student = cursor.fetchone()

        if not student:
            print(f"[Mark Attendance] Student {student_id} not found in database")
            return jsonify({
                'success': False,
                'message': 'Student not found'
            }), 404

        print(f"[Mark Attendance] Found student: {student}")

        # Check if already marked for the specified date
        cursor.execute("""
            SELECT * FROM attendance
            WHERE Student_id = %s AND Date = %s
        """, (student_id, date))

        existing = cursor.fetchone()

        if existing:
            cursor.close()
            conn.close()
            print(f"[Mark Attendance] Attendance already marked for {student['Name']} on {date}")
            return jsonify({
                'success': False,
                'message': f'Attendance already marked for {date}',
                'already_marked': True
            })

        # Mark attendance
        current_time = datetime.now().strftime('%H:%M:%S')

        # Get department field - handle both 'Dep' and 'Department' column names
        department = student.get('Department') or student.get('Dep') or 'N/A'

        cursor.execute("""
            INSERT INTO attendance (Student_id, Roll, Name, Department, Time, Date, Status, Subject)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            student_id,
            student['Roll'],
            student['Name'],
            department,
            current_time,
            date,  # Use the date parameter (from frontend or default to today)
            status,  # Use the status parameter (Present or Absent)
            subject  # Subject for the attendance
        ))

        conn.commit()
        cursor.close()
        conn.close()

        print(f"[Mark Attendance] Successfully marked {student['Name']} as {status}")

        return jsonify({
            'success': True,
            'message': f'Attendance marked as {status} for {student["Name"]}'
        })

    except Exception as e:
        print(f"[Mark Attendance ERROR] {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500

# ==================== ATTENDANCE RECORDS ====================

@app.route('/api/attendance', methods=['GET'])
def get_attendance():
    """Get attendance records"""
    try:
        date = request.args.get('date')  # Optional date filter

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Use alias for id column to match frontend expectations (Attendance_id)
        if date:
            cursor.execute("SELECT id AS Attendance_id, Student_id, Roll, Name, Department, Time, Date, Status, Subject FROM attendance WHERE Date = %s ORDER BY Time DESC", (date,))
        else:
            cursor.execute("SELECT id AS Attendance_id, Student_id, Roll, Name, Department, Time, Date, Status, Subject FROM attendance ORDER BY Date DESC, Time DESC LIMIT 100")

        records = cursor.fetchall()

        cursor.close()
        conn.close()

        return jsonify({
            'success': True,
            'records': records
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500

@app.route('/api/attendance/student/<int:student_id>', methods=['GET'])
def get_student_attendance(student_id):
    """Get attendance history for a specific student"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Get student info
        cursor.execute("SELECT * FROM student WHERE Student_id = %s", (student_id,))
        student = cursor.fetchone()

        if not student:
            cursor.close()
            conn.close()
            return jsonify({
                'success': False,
                'message': 'Student not found'
            }), 404

        # Get all attendance records for this student
        cursor.execute("""
            SELECT id AS Attendance_id, Student_id, Roll, Name, Department, Time, Date, Status, Subject FROM attendance
            WHERE Student_id = %s
            ORDER BY Date DESC
        """, (student_id,))
        records = cursor.fetchall()

        # Calculate stats
        total_days = len(records)
        present_days = len([r for r in records if r['Status'] == 'Present'])
        absent_days = len([r for r in records if r['Status'] == 'Absent'])
        attendance_percentage = round((present_days / total_days * 100), 1) if total_days > 0 else 0

        cursor.close()
        conn.close()

        return jsonify({
            'success': True,
            'student': student,
            'records': records,
            'stats': {
                'totalDays': total_days,
                'presentDays': present_days,
                'absentDays': absent_days,
                'attendancePercentage': attendance_percentage
            }
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500

@app.route('/api/attendance/update', methods=['PUT'])
def update_attendance():
    """Update attendance status"""
    try:
        data = request.json
        attendance_id = data['attendanceId']
        status = data['status']

        print(f"[Update] Updating attendance ID {attendance_id} to status: {status}")

        conn = get_db_connection()
        cursor = conn.cursor()

        # Use 'id' column (the actual column name in the database)
        cursor.execute("""
            UPDATE attendance SET Status = %s WHERE id = %s
        """, (status, attendance_id))

        conn.commit()
        cursor.close()
        conn.close()

        return jsonify({
            'success': True,
            'message': 'Attendance updated successfully'
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500

@app.route('/api/attendance/finalize', methods=['POST'])
def finalize_attendance():
    """Mark all attendance for a date - Present for verified students, Absent for others"""
    try:
        data = request.json
        date = data.get('date', datetime.now().strftime('%Y-%m-%d'))
        present_ids_raw = data.get('presentStudentIds', [])
        subject = data.get('subject', 'General')

        # Convert all IDs to strings for consistent comparison
        present_ids = [str(pid) for pid in present_ids_raw]

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True, buffered=True)

        # Get all students
        cursor.execute("SELECT * FROM student")
        all_students = cursor.fetchall()

        # Get students already marked for this date
        cursor.execute("SELECT Student_id FROM attendance WHERE Date = %s", (date,))
        already_marked = [str(row['Student_id']) for row in cursor.fetchall()]

        print(f"[Finalize] Date: {date}, Subject: {subject}")
        print(f"[Finalize] Present IDs from frontend (converted): {present_ids}")
        print(f"[Finalize] Already marked in DB: {already_marked}")

        present_count = 0
        absent_count = 0

        for student in all_students:
            student_id = str(student['Student_id'])

            # Skip if already marked for this date
            if student_id in already_marked:
                print(f"[Finalize] Skipping {student['Name']} - already marked for {date}")
                continue

            # Determine status: Present if in present_ids, otherwise Absent
            if student_id in present_ids:
                status = 'Present'
                present_count += 1
            else:
                status = 'Absent'
                absent_count += 1

            # Insert attendance record
            cursor.execute("""
                INSERT INTO attendance (Student_id, Roll, Name, Department, Time, Date, Status, Subject)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                student_id,
                student['Roll'],
                student['Name'],
                student['Dep'],
                datetime.now().strftime('%H:%M:%S'),
                date,
                status,
                subject
            ))
            print(f"[Finalize] Marked {student['Name']} as {status}")

        conn.commit()
        cursor.close()
        conn.close()

        print(f"[Finalize] Complete: {present_count} Present, {absent_count} Absent")

        return jsonify({
            'success': True,
            'message': f'Marked {present_count} present, {absent_count} absent',
            'presentCount': present_count,
            'absentCount': absent_count
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500

# ==================== ANALYTICS ====================

@app.route('/api/analytics/stats', methods=['GET'])
def get_analytics_stats():
    """Get analytics statistics"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Total students
        cursor.execute("SELECT COUNT(*) as total FROM student")
        total_students = cursor.fetchone()['total']

        # Present today
        today = datetime.now().strftime('%Y-%m-%d')
        cursor.execute("SELECT COUNT(*) as present FROM attendance WHERE Date = %s AND Status = 'Present'", (today,))
        present_today = cursor.fetchone()['present']

        # Average attendance (last 30 days)
        cursor.execute("""
            SELECT
                ROUND(
                    (SUM(CASE WHEN Status = 'Present' THEN 1 ELSE 0 END) * 100.0 /
                    NULLIF(COUNT(*), 0)), 2
                ) as avg_attendance
            FROM attendance
            WHERE Date >= DATE_SUB(CURDATE(), INTERVAL 30 DAY)
        """)
        result = cursor.fetchone()
        avg_attendance = result['avg_attendance'] if result['avg_attendance'] else 0

        cursor.close()
        conn.close()

        return jsonify({
            'success': True,
            'stats': {
                'totalStudents': total_students,
                'presentToday': present_today,
                'averageAttendance': round(float(avg_attendance), 2)
            }
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500

# ==================== PRIVACY & DATA MANAGEMENT ====================

@app.route('/api/attendance/delete', methods=['POST'])
def delete_attendance():
    """Delete attendance records in date range"""
    try:
        data = request.json
        start_date = data['startDate']
        end_date = data['endDate']

        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("""
            DELETE FROM attendance
            WHERE Date BETWEEN %s AND %s
        """, (start_date, end_date))

        deleted_count = cursor.rowcount
        conn.commit()
        cursor.close()
        conn.close()

        return jsonify({
            'success': True,
            'message': f'Deleted {deleted_count} records',
            'count': deleted_count
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500

# ==================== LIVENESS DETECTION ====================

@app.route('/api/liveness/challenge', methods=['GET'])
def get_liveness_challenge():
    """Get a random liveness challenge"""
    import random
    challenges = ['blink', 'smile', 'turn_left', 'turn_right']
    challenge = random.choice(challenges)

    return jsonify({
        'success': True,
        'challenge': challenge,
        'instruction': {
            'blink': 'Please blink your eyes',
            'smile': 'Please smile',
            'turn_left': 'Please turn your head slightly left',
            'turn_right': 'Please turn your head slightly right'
        }.get(challenge, 'Please follow the instruction')
    })

@app.route('/api/liveness/verify', methods=['POST'])
def verify_liveness():
    """Verify liveness by detecting smile, head turn left, or head turn right"""
    try:
        data = request.json
        images = data.get('images', [])
        challenge = data.get('challenge', 'smile')

        if len(images) < 3:
            return jsonify({
                'success': False,
                'verified': False,
                'message': 'Not enough images for verification'
            })

        # Initialize face detection
        face_detector = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
        smile_detector = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_smile.xml')

        if challenge == 'turn_left' or challenge == 'turn_right':
            # Pure pixel-ROI approach — no profile/eye cascades (they give too many false positives).
            # Compare the 100x100 face crop from the FIRST detected frame (frontal)
            # to the LAST detected frame (turned). Whichever HALF of the ROI changed
            # more tells us the direction.
            #
            # The video element has CSS scaleX(-1) for display, but canvas.drawImage()
            # captures the RAW non-mirrored video. In the raw image:
            #   image-LEFT  = user's RIGHT side
            #   image-RIGHT = user's LEFT side
            #
            # When user turns LEFT (their left):
            #   Their LEFT side turns away → image-RIGHT half of ROI loses face content → RIGHT changes more
            # When user turns RIGHT (their right):
            #   Their RIGHT side turns away → image-LEFT half of ROI loses face content → LEFT changes more

            face_rois  = []
            face_widths = []

            for img_base64 in images:
                try:
                    img_data = base64.b64decode(img_base64.split(',')[1])
                    nparr    = np.frombuffer(img_data, np.uint8)
                    img      = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                    gray     = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
                    faces    = face_detector.detectMultiScale(gray, 1.3, 5)

                    if len(faces) > 0:
                        (x, y, w, h) = faces[0]
                        roi = cv2.resize(gray[y:y+h, x:x+w], (100, 100))
                        face_rois.append(roi)
                        face_widths.append(int(w))
                    else:
                        face_rois.append(None)
                        face_widths.append(0)
                except Exception as e:
                    print(f"[Liveness] Error processing frame: {e}")
                    face_rois.append(None)
                    face_widths.append(0)

            first_roi = next((r for r in face_rois if r is not None), None)
            if first_roi is None:
                return jsonify({
                    'success': True, 'verified': False,
                    'message': 'No face detected. Please face the camera first.',
                    'debug': {'widths': face_widths}
                })

            # Sustained turn: face narrows or disappears in 2+ of frames [1:]
            valid_w    = [w for w in face_widths if w > 0]
            max_w      = max(valid_w) if valid_w else 0
            late_gone  = sum(1 for w in face_widths[1:] if w == 0)
            late_narrow = sum(1 for w in face_widths[1:] if 0 < w < max_w * 0.82)
            sustained_turn = (late_gone + late_narrow) >= 2

            # Direction: compare first ROI vs last valid ROI pixel content
            last_roi = next((r for r in reversed(face_rois) if r is not None), None)
            direction_ok  = False
            left_change = right_change = total_change = 0.0

            if last_roi is not None and id(last_roi) != id(first_roi):
                diff        = np.abs(last_roi.astype(np.float32) - first_roi.astype(np.float32))
                left_change  = float(diff[:, :50].mean())   # left half of 100x100 ROI
                right_change = float(diff[:, 50:].mean())   # right half
                total_change = float(diff.mean())

                if total_change > 8:
                    if challenge == 'turn_left':
                        # user's LEFT side disappears → image-RIGHT half changes more
                        direction_ok = right_change > left_change * 1.15
                    else:
                        # user's RIGHT side disappears → image-LEFT half changes more
                        direction_ok = left_change > right_change * 1.15

            verified = bool(sustained_turn and direction_ok)
            direction_name = 'left' if challenge == 'turn_left' else 'right'
            message = (f'Head turn {direction_name} detected!'
                       if verified else
                       f'Please turn your head to the {direction_name} and hold.')

            print(f"[Turn] challenge={challenge}  widths={face_widths}")
            print(f"  sustained={sustained_turn} (gone={late_gone} narrow={late_narrow} max_w={max_w})")
            print(f"  ROI diff: total={total_change:.1f}  LEFT_half={left_change:.1f}  RIGHT_half={right_change:.1f}")
            print(f"  direction_ok={direction_ok}  verified={verified}")
            print(f"  >>> If wrong direction passes: swap the convention (left↔right above)")

            return jsonify({
                'success': True,
                'verified': verified,
                'message': message,
                'debug': {
                    'widths':       face_widths,
                    'sustained':    sustained_turn,
                    'late_gone':    late_gone,
                    'late_narrow':  late_narrow,
                    'total_change': round(total_change, 1),
                    'left_change':  round(left_change, 1),
                    'right_change': round(right_change, 1),
                    'direction_ok': direction_ok,
                }
            })

        elif challenge == 'smile':
            # Detect smile using mouth region pixel intensity change
            # Real smiles cause visible change in the lower face region
            mouth_intensities = []

            for img_base64 in images:
                try:
                    img_data = base64.b64decode(img_base64.split(',')[1])
                    nparr = np.frombuffer(img_data, np.uint8)
                    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

                    # Detect face
                    faces = face_detector.detectMultiScale(gray, 1.3, 5)

                    if len(faces) > 0:
                        (x, y, w, h) = faces[0]
                        # Extract mouth region (lower 40% of face)
                        mouth_y = y + int(h * 0.6)
                        mouth_roi = gray[mouth_y:y+h, x:x+w]

                        if mouth_roi.size > 0:
                            mouth_roi = cv2.resize(mouth_roi, (100, 40))
                            # Calculate mouth region features
                            mean_intensity = float(np.mean(mouth_roi))
                            std_intensity = float(np.std(mouth_roi))
                            # Edge intensity in mouth area (smiling creates more edges)
                            edges = cv2.Canny(mouth_roi, 50, 150)
                            edge_score = float(np.sum(edges > 0) / edges.size)
                            mouth_intensities.append({
                                'mean': mean_intensity,
                                'std': std_intensity,
                                'edges': edge_score
                            })
                        else:
                            mouth_intensities.append(None)
                    else:
                        mouth_intensities.append(None)
                except Exception as e:
                    print(f"[Liveness] Error processing frame: {e}")
                    mouth_intensities.append(None)

            valid = [m for m in mouth_intensities if m is not None]
            print(f"[Liveness Smile] Mouth data: {valid}")

            if len(valid) >= 3:
                # Compare first frame (neutral) with later frames (should be smiling)
                # Smiling changes: edges increase, std changes, mean shifts
                first = valid[0]
                max_edge_change = 0
                max_std_change = 0
                frames_with_change = 0

                for m in valid[1:]:
                    edge_change = abs(m['edges'] - first['edges'])
                    std_change = abs(m['std'] - first['std'])
                    mean_change = abs(m['mean'] - first['mean'])

                    if edge_change > max_edge_change:
                        max_edge_change = edge_change
                    if std_change > max_std_change:
                        max_std_change = std_change

                    # A smile causes noticeable change in mouth region
                    if edge_change > 0.02 or std_change > 3 or mean_change > 5:
                        frames_with_change += 1

                smile_verified = bool(frames_with_change >= 2)

                print(f"[Liveness Smile] Frames with change: {frames_with_change}/{len(valid)-1}, Max edge change: {max_edge_change:.3f}, Max std change: {max_std_change:.1f}")

                return jsonify({
                    'success': True,
                    'verified': smile_verified,
                    'message': 'Smile detected - Liveness verified!' if smile_verified else 'No smile detected. Please smile clearly after the challenge starts.',
                    'debug': {'frames_with_change': frames_with_change, 'max_edge_change': float(max_edge_change), 'max_std_change': float(max_std_change)}
                })

        # Default fallback - at least check for face presence
        faces_detected = 0
        for img_base64 in images:
            try:
                img_data = base64.b64decode(img_base64.split(',')[1])
                nparr = np.frombuffer(img_data, np.uint8)
                img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                faces = detect_faces(img)
                if len(faces) > 0:
                    faces_detected += 1
            except:
                continue

        verified = bool(faces_detected >= len(images) * 0.6)

        return jsonify({
            'success': True,
            'verified': verified,
            'message': 'Liveness verified' if verified else 'Liveness verification failed'
        })

    except Exception as e:
        print(f"Liveness verification error: {e}")
        return jsonify({
            'success': False,
            'verified': False,
            'message': str(e)
        }), 500

@app.route('/api/liveness/feedback', methods=['POST'])
def liveness_feedback():
    """Provide real-time feedback during liveness challenge (single frame analysis)"""
    try:
        data = request.json
        image_base64 = data.get('image', '')
        challenge = data.get('challenge', 'smile')
        initial_position = data.get('initialPosition', None)

        # Decode image
        img_data = base64.b64decode(image_base64.split(',')[1])
        nparr = np.frombuffer(img_data, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        if img is None:
            return jsonify({'success': False, 'feedback': 'Invalid image', 'quality': 'none'})

        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        face_detector = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
        faces = face_detector.detectMultiScale(gray, 1.3, 5)

        if len(faces) == 0:
            return jsonify({
                'success': True,
                'feedback': 'Face not visible. Look at the camera.',
                'quality': 'none',
                'position': None
            })

        (x, y, w, h) = faces[0]

        if challenge == 'smile':
            # Analyze mouth region for feedback
            mouth_y = y + int(h * 0.6)
            mouth_roi = gray[mouth_y:y+h, x:x+w]
            if mouth_roi.size > 0:
                mouth_roi = cv2.resize(mouth_roi, (100, 40))
                edges = cv2.Canny(mouth_roi, 50, 150)
                edge_score = float(np.sum(edges > 0) / edges.size)
                # Higher edge score in mouth area suggests smile
                if edge_score > 0.15:
                    return jsonify({
                        'success': True,
                        'feedback': 'Great! Hold that expression...',
                        'quality': 'good',
                        'position': None
                    })
            return jsonify({
                'success': True,
                'feedback': 'Smile now! Show your teeth...',
                'quality': 'partial',
                'position': None
            })

        elif challenge in ('turn_left', 'turn_right'):
            center_x = (x + w / 2) / img.shape[1]
            direction = 'left' if challenge == 'turn_left' else 'right'

            if initial_position is not None:
                movement = abs(center_x - initial_position)
                if challenge == 'turn_left':
                    correct_direction = center_x < initial_position
                else:
                    correct_direction = center_x > initial_position

                if movement > 0.04 and correct_direction:
                    return jsonify({
                        'success': True,
                        'feedback': f'Good turn {direction}! Hold it...',
                        'quality': 'good',
                        'position': float(center_x)
                    })
                elif movement > 0.01 and correct_direction:
                    return jsonify({
                        'success': True,
                        'feedback': f'Turn more to the {direction}...',
                        'quality': 'partial',
                        'position': float(center_x)
                    })
                else:
                    return jsonify({
                        'success': True,
                        'feedback': f'Turn your head to the {direction}',
                        'quality': 'partial',
                        'position': float(center_x)
                    })
            else:
                return jsonify({
                    'success': True,
                    'feedback': f'Now turn your head to the {direction}',
                    'quality': 'partial',
                    'position': float(center_x)
                })

        return jsonify({'success': True, 'feedback': 'Follow the instruction', 'quality': 'partial', 'position': None})

    except Exception as e:
        print(f"[Feedback] Error: {e}")
        return jsonify({'success': False, 'feedback': 'Processing...', 'quality': 'none'})

# ==================== AUTHENTICATION ====================

@app.route('/api/auth/login', methods=['POST'])
def login():
    """User login endpoint"""
    try:
        data = request.json
        username = data.get('username')
        password = data.get('password')

        if not username or not password:
            return jsonify({
                'success': False,
                'message': 'Username and password are required'
            }), 400

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Check if users table exists, if not use default credentials
        try:
            cursor.execute("SELECT * FROM users WHERE username = %s AND password = %s", (username, password))
            user = cursor.fetchone()

            if user:
                cursor.close()
                conn.close()
                return jsonify({
                    'success': True,
                    'message': 'Login successful',
                    'username': user['username'],
                    'role': 'admin'
                })
        except:
            # Table doesn't exist, use default credentials
            pass

        cursor.close()
        conn.close()

        # Default admin credentials
        if username == 'admin' and password == 'admin123':
            return jsonify({
                'success': True,
                'message': 'Login successful',
                'username': username,
                'role': 'admin'
            })

        return jsonify({
            'success': False,
            'message': 'Invalid username or password'
        }), 401

    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500

@app.route('/api/auth/logout', methods=['POST'])
def logout():
    """User logout endpoint"""
    return jsonify({
        'success': True,
        'message': 'Logged out successfully'
    })

# ==================== EMAIL SERVICE ====================

def calculate_attendance_stats(student_id):
    """Calculate attendance statistics for a student"""
    # Default stats for students with no attendance records
    default_stats = {
        'total_days': 0,
        'present_days': 0,
        'absent_days': 0,
        'current_percentage': 0,
        'required_classes': 0,
        'buffer_classes': 0,
        'no_records': True
    }

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Get total attendance records for this student
        cursor.execute("""
            SELECT
                COUNT(*) as total_days,
                SUM(CASE WHEN Status = 'Present' THEN 1 ELSE 0 END) as present_days,
                SUM(CASE WHEN Status = 'Absent' THEN 1 ELSE 0 END) as absent_days
            FROM attendance
            WHERE Student_id = %s
        """, (student_id,))

        stats = cursor.fetchone()
        cursor.close()
        conn.close()

        if not stats:
            return default_stats

        total_days = int(stats['total_days'] or 0)
        present_days = int(stats['present_days'] or 0)
        absent_days = int(stats['absent_days'] or 0)

        # If no attendance records exist, return default stats with 0%
        if total_days == 0:
            return default_stats

        # Calculate current percentage
        current_percentage = round((present_days / total_days * 100), 2)

        # Calculate how many more classes needed to reach 75%
        # Formula: (present + x) / (total + x) >= 0.75
        # Solving: x >= (0.75 * total - present) / 0.25
        if current_percentage < 75:
            required_classes = max(0, int(np.ceil((0.75 * total_days - present_days) / 0.25)))
        else:
            required_classes = 0

        # Calculate buffer - how many classes can be missed while staying at 75%
        if current_percentage >= 75:
            # (present) / (total + x) >= 0.75
            # x <= (present / 0.75) - total
            buffer_classes = max(0, int((present_days / 0.75) - total_days))
        else:
            buffer_classes = 0

        return {
            'total_days': total_days,
            'present_days': present_days,
            'absent_days': absent_days,
            'current_percentage': current_percentage,
            'required_classes': required_classes,
            'buffer_classes': buffer_classes,
            'no_records': False
        }
    except Exception as e:
        print(f"Error calculating stats: {e}")
        return default_stats

def generate_attendance_email_html(student_name, stats):
    """Generate HTML email content for attendance report"""
    percentage = stats['current_percentage']
    no_records = stats.get('no_records', False)

    # Determine status color and message
    if no_records:
        status_color = '#6c757d'
        status_text = 'NO ATTENDANCE RECORDS'
        status_icon = '📋'
    elif percentage >= 90:
        status_color = '#38ef7d'
        status_text = 'EXCELLENT ATTENDANCE'
        status_icon = '✅'
    elif percentage >= 75:
        status_color = '#667eea'
        status_text = 'GOOD ATTENDANCE'
        status_icon = '👍'
    elif percentage >= 60:
        status_color = '#ffc107'
        status_text = 'NEEDS IMPROVEMENT'
        status_icon = '⚠️'
    else:
        status_color = '#f5576c'
        status_text = 'LOW ATTENDANCE'
        status_icon = '❌'

    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            body {{ font-family: Arial, sans-serif; background-color: #f4f4f4; margin: 0; padding: 20px; }}
            .container {{ max-width: 600px; margin: 0 auto; background: white; border-radius: 10px; overflow: hidden; box-shadow: 0 4px 6px rgba(0,0,0,0.1); }}
            .header {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 30px; text-align: center; }}
            .header h1 {{ margin: 0; font-size: 24px; }}
            .header p {{ margin: 10px 0 0 0; opacity: 0.9; }}
            .content {{ padding: 30px; }}
            .status-badge {{ display: inline-block; padding: 10px 20px; border-radius: 25px; color: white; font-weight: bold; margin: 20px 0; background-color: {status_color}; }}
            .stats-grid {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 15px; margin: 20px 0; }}
            .stat-box {{ background: #f8f9fa; padding: 20px; border-radius: 10px; text-align: center; }}
            .stat-value {{ font-size: 28px; font-weight: bold; color: #667eea; }}
            .stat-label {{ color: #666; font-size: 14px; margin-top: 5px; }}
            .percentage-bar {{ background: #e0e0e0; height: 20px; border-radius: 10px; overflow: hidden; margin: 20px 0; }}
            .percentage-fill {{ height: 100%; background: {status_color}; width: {min(percentage, 100)}%; transition: width 0.3s; }}
            .message-box {{ background: #f0f7ff; border-left: 4px solid {status_color}; padding: 15px; margin: 20px 0; border-radius: 0 8px 8px 0; }}
            .footer {{ background: #f8f9fa; padding: 20px; text-align: center; color: #666; font-size: 12px; }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>📊 Monthly Attendance Report</h1>
                <p>{datetime.now().strftime('%B %Y')}</p>
            </div>
            <div class="content">
                <h2>Hello, {student_name}!</h2>
                <p>Here's your attendance summary for this month:</p>

                <div style="text-align: center;">
                    <div class="status-badge">{status_icon} {status_text}</div>
                </div>

                <div class="stats-grid">
                    <div class="stat-box">
                        <div class="stat-value">{stats['present_days']}</div>
                        <div class="stat-label">Days Present</div>
                    </div>
                    <div class="stat-box">
                        <div class="stat-value">{stats['absent_days']}</div>
                        <div class="stat-label">Days Absent</div>
                    </div>
                    <div class="stat-box">
                        <div class="stat-value">{stats['total_days']}</div>
                        <div class="stat-label">Total Classes</div>
                    </div>
                    <div class="stat-box">
                        <div class="stat-value" style="color: {status_color};">{percentage}%</div>
                        <div class="stat-label">Attendance Rate</div>
                    </div>
                </div>

                <h3>Attendance Progress</h3>
                <div class="percentage-bar">
                    <div class="percentage-fill"></div>
                </div>

                <div class="message-box">
    """

    if no_records:
        html += """
                    <strong>📋 No Attendance Records Yet</strong><br>
                    You don't have any attendance records in the system yet. Your attendance percentage is currently 0%.
                    Please ensure your attendance is being recorded properly.
        """
    elif percentage >= 90:
        html += f"""
                    <strong>🎉 Excellent!</strong><br>
                    Your attendance is outstanding at <strong>{percentage}%</strong>. Keep up the great work!
        """
    elif percentage >= 75:
        html += f"""
                    <strong>👍 Good attendance!</strong><br>
                    Your attendance rate of <strong>{percentage}%</strong> is solid. Keep maintaining your consistency.
        """
    else:
        html += f"""
                    <strong>⚠️ Attention Needed</strong><br>
                    Your attendance rate is <strong>{percentage}%</strong>. Please make an effort to improve your attendance.
                    You need <strong>{stats['required_classes']} more consecutive days</strong> present to reach 75%.
        """

    html += f"""
                </div>

                <p style="color: #666; font-size: 14px;">
                    This is an automated report. Please contact HR if you have any questions.
                </p>
            </div>
            <div class="footer">
                <p>Face Recognition Attendance System</p>
                <p>Report generated on {datetime.now().strftime('%d %B %Y at %H:%M')}</p>
            </div>
        </div>
    </body>
    </html>
    """

    return html

def send_attendance_email(student_email, student_name, stats):
    """Send attendance report email to a student"""
    try:
        msg = MIMEMultipart('alternative')
        msg['Subject'] = f"📊 Monthly Attendance Report - {datetime.now().strftime('%B %Y')}"
        msg['From'] = f"{EMAIL_CONFIG['sender_name']} <{EMAIL_CONFIG['sender_email']}>"
        msg['To'] = student_email

        # Generate HTML content
        html_content = generate_attendance_email_html(student_name, stats)

        # Create plain text version
        no_records = stats.get('no_records', False)
        if no_records:
            status_message = "You don't have any attendance records yet. Your attendance is 0%."
        elif stats['current_percentage'] >= 75:
            status_message = f"You are eligible for exams! You can miss {stats['buffer_classes']} more classes."
        else:
            status_message = f"You need {stats['required_classes']} more classes to reach 75%."

        text_content = f"""
Monthly Attendance Report - {datetime.now().strftime('%B %Y')}

Hello, {student_name}!

Your Attendance Summary:
- Present Days: {stats['present_days']}
- Absent Days: {stats['absent_days']}
- Total Classes: {stats['total_days']}
- Attendance Rate: {stats['current_percentage']}%

{status_message}

This is an automated report from the Face Recognition Attendance System.
        """

        part1 = MIMEText(text_content, 'plain')
        part2 = MIMEText(html_content, 'html')

        msg.attach(part1)
        msg.attach(part2)

        # Connect to SMTP server and send
        with smtplib.SMTP(EMAIL_CONFIG['smtp_server'], EMAIL_CONFIG['smtp_port']) as server:
            server.starttls()
            server.login(EMAIL_CONFIG['sender_email'], EMAIL_CONFIG['sender_password'])
            server.send_message(msg)

        print(f"[Email] Sent attendance report to {student_email}")
        return True
    except Exception as e:
        print(f"[Email] Failed to send to {student_email}: {e}")
        return False

def send_monthly_reports():
    """Send monthly attendance reports to all students with email addresses"""
    print(f"[Scheduler] Starting monthly attendance report job at {datetime.now()}")

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Get all students with email addresses
        cursor.execute("SELECT Student_id, Name, Email FROM student WHERE Email IS NOT NULL AND Email != ''")
        students = cursor.fetchall()

        cursor.close()
        conn.close()

        sent_count = 0
        failed_count = 0

        for student in students:
            stats = calculate_attendance_stats(student['Student_id'])
            if stats and stats['total_days'] > 0:
                success = send_attendance_email(student['Email'], student['Name'], stats)
                if success:
                    sent_count += 1
                else:
                    failed_count += 1

        print(f"[Scheduler] Monthly reports completed: {sent_count} sent, {failed_count} failed")

    except Exception as e:
        print(f"[Scheduler] Error in monthly reports: {e}")

# ==================== EMAIL API ENDPOINTS ====================

@app.route('/api/email/send-report/<int:student_id>', methods=['POST'])
def send_individual_report(student_id):
    """Send attendance report to a specific student"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("SELECT Student_id, Name, Email FROM student WHERE Student_id = %s", (student_id,))
        student = cursor.fetchone()

        cursor.close()
        conn.close()

        if not student:
            return jsonify({'success': False, 'message': 'Student not found'}), 404

        if not student['Email']:
            return jsonify({'success': False, 'message': 'Student does not have an email address'}), 400

        stats = calculate_attendance_stats(student_id)
        if not stats:
            return jsonify({'success': False, 'message': 'Could not calculate attendance stats'}), 500

        success = send_attendance_email(student['Email'], student['Name'], stats)

        if success:
            return jsonify({
                'success': True,
                'message': f'Attendance report sent to {student["Email"]}',
                'stats': stats
            })
        else:
            return jsonify({'success': False, 'message': 'Failed to send email'}), 500

    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/email/send-all-reports', methods=['POST'])
def send_all_reports():
    """Send attendance reports to all students with email addresses"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("SELECT Student_id, Name, Email FROM student WHERE Email IS NOT NULL AND Email != ''")
        students = cursor.fetchall()

        cursor.close()
        conn.close()

        if not students:
            return jsonify({'success': False, 'message': 'No students with email addresses found'}), 404

        sent_count = 0
        failed_count = 0
        results = []

        for student in students:
            stats = calculate_attendance_stats(student['Student_id'])
            if stats and stats['total_days'] > 0:
                success = send_attendance_email(student['Email'], student['Name'], stats)
                results.append({
                    'student_id': student['Student_id'],
                    'name': student['Name'],
                    'email': student['Email'],
                    'sent': success
                })
                if success:
                    sent_count += 1
                else:
                    failed_count += 1

        return jsonify({
            'success': True,
            'message': f'Reports sent: {sent_count} successful, {failed_count} failed',
            'sent_count': sent_count,
            'failed_count': failed_count,
            'results': results
        })

    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/email/preview/<int:student_id>', methods=['GET'])
def preview_email(student_id):
    """Preview the email content for a student"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("SELECT Student_id, Name, Email FROM student WHERE Student_id = %s", (student_id,))
        student = cursor.fetchone()

        cursor.close()
        conn.close()

        if not student:
            return jsonify({'success': False, 'message': 'Student not found'}), 404

        stats = calculate_attendance_stats(student_id)
        if not stats:
            return jsonify({'success': False, 'message': 'Could not calculate attendance stats'}), 500

        html_content = generate_attendance_email_html(student['Name'], stats)

        return jsonify({
            'success': True,
            'student': student,
            'stats': stats,
            'html_preview': html_content
        })

    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/email/config', methods=['GET'])
def get_email_config():
    """Get current email configuration (without password)"""
    return jsonify({
        'success': True,
        'config': {
            'smtp_server': EMAIL_CONFIG['smtp_server'],
            'smtp_port': EMAIL_CONFIG['smtp_port'],
            'sender_email': EMAIL_CONFIG['sender_email'],
            'sender_name': EMAIL_CONFIG['sender_name']
        }
    })

@app.route('/api/email/config', methods=['PUT'])
def update_email_config():
    """Update email configuration"""
    try:
        data = request.json

        if 'smtp_server' in data:
            EMAIL_CONFIG['smtp_server'] = data['smtp_server']
        if 'smtp_port' in data:
            EMAIL_CONFIG['smtp_port'] = data['smtp_port']
        if 'sender_email' in data:
            EMAIL_CONFIG['sender_email'] = data['sender_email']
        if 'sender_password' in data:
            EMAIL_CONFIG['sender_password'] = data['sender_password']
        if 'sender_name' in data:
            EMAIL_CONFIG['sender_name'] = data['sender_name']

        return jsonify({
            'success': True,
            'message': 'Email configuration updated'
        })

    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/email/test', methods=['POST'])
def test_email():
    """Send a test email to verify configuration"""
    try:
        data = request.json
        test_email = data.get('email')

        if not test_email:
            return jsonify({'success': False, 'message': 'Email address required'}), 400

        msg = MIMEMultipart()
        msg['Subject'] = '✅ Test Email - Attendance System'
        msg['From'] = f"{EMAIL_CONFIG['sender_name']} <{EMAIL_CONFIG['sender_email']}>"
        msg['To'] = test_email

        body = """
        This is a test email from the Face Recognition Attendance System.

        If you received this email, your email configuration is working correctly!

        Monthly attendance reports will be sent automatically on the 1st of each month.
        """

        msg.attach(MIMEText(body, 'plain'))

        with smtplib.SMTP(EMAIL_CONFIG['smtp_server'], EMAIL_CONFIG['smtp_port']) as server:
            server.starttls()
            server.login(EMAIL_CONFIG['sender_email'], EMAIL_CONFIG['sender_password'])
            server.send_message(msg)

        return jsonify({
            'success': True,
            'message': f'Test email sent to {test_email}'
        })

    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

# ==================== HEALTH CHECK ====================

@app.route('/api/health', methods=['GET'])
def health_check():
    """Check if API is running"""
    classifier_exists = os.path.exists(CLASSIFIER_PATH)

    return jsonify({
        'success': True,
        'message': 'Backend API is running',
        'classifier_trained': classifier_exists,
        'dnn_loaded': dnn_net is not None,
        'haar_loaded': face_cascade is not None
    })

# Initialize on startup
init_face_detection()

# Initialize scheduler for monthly emails
scheduler = BackgroundScheduler()

# Schedule monthly report on the 1st of each month at 9:00 AM
scheduler.add_job(
    func=send_monthly_reports,
    trigger='cron',
    day=1,
    hour=9,
    minute=0,
    id='monthly_attendance_report',
    name='Send monthly attendance reports',
    replace_existing=True
)

# Start scheduler
scheduler.start()

# Shut down the scheduler when exiting the app
atexit.register(lambda: scheduler.shutdown())

if __name__ == '__main__':
    print("=" * 60)
    print("Face Recognition Attendance System - Backend API")
    print("=" * 60)
    print(f"Classifier exists: {os.path.exists(CLASSIFIER_PATH)}")
    print(f"DNN model loaded: {dnn_net is not None}")
    print(f"Haar cascade loaded: {face_cascade is not None}")
    print(f"Email scheduler: Running (Monthly reports on 1st at 9:00 AM)")
    print("Starting server on http://localhost:5000")
    print("=" * 60)

    app.run(debug=True, host='0.0.0.0', port=5000)
