"""
Integrated Backend - Connects React Frontend with Python Face Recognition
Uses existing Attendance_System code and dependencies
"""

from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
import mysql.connector
import cv2
import numpy as np
import os
import base64
from datetime import datetime
import pickle
from io import BytesIO
import random

app = Flask(__name__)
CORS(app)  # Enable CORS for React

# Database config
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': 'jahardipmysql@123',
    'database': 'face_recognizer'
}

# Directories
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(SCRIPT_DIR, "data")
CLASSIFIER_PATH = os.path.join(SCRIPT_DIR, "classifier.xml")

os.makedirs(DATA_DIR, exist_ok=True)

# Load Haar Cascade for face detection
face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')

# Load eye cascade for liveness detection (blink detection)
eye_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_eye.xml')
smile_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_smile.xml')

# Liveness challenge types
LIVENESS_CHALLENGES = ['blink', 'smile', 'turn_left', 'turn_right', 'nod']

def detect_photo_spoof(frame, face_roi):
    """
    Detect if the face is from a photo/screen (spoof attempt)
    Uses multiple techniques optimized for screen/phone detection:
    1. Texture analysis (LBP variance) - photos have less texture variation
    2. Color distribution - screens have different color patterns
    3. Reflection/glare detection - screens emit light
    4. Edge sharpness - photos/screens often have unusual edge patterns
    5. Screen-specific detection - blue light, pixel patterns, uniform brightness
    """
    try:
        if face_roi is None or face_roi.size == 0:
            return False, 0, "No face region"

        gray_roi = cv2.cvtColor(face_roi, cv2.COLOR_BGR2GRAY) if len(face_roi.shape) == 3 else face_roi

        spoof_score = 0
        reasons = []

        # 1. Laplacian variance (blur/sharpness detection) - LOWERED thresholds
        laplacian_var = cv2.Laplacian(gray_roi, cv2.CV_64F).var()
        print(f"[SPOOF DEBUG] Laplacian variance: {laplacian_var:.2f}")
        if laplacian_var < 80:  # Too blurry (raised from 50)
            spoof_score += 25
            reasons.append("Image too blurry")
        elif laplacian_var > 1500:  # Too sharp (lowered from 2000)
            spoof_score += 20
            reasons.append("Image unnaturally sharp")

        # 2. Color analysis for screens
        if len(face_roi.shape) == 3:
            hsv = cv2.cvtColor(face_roi, cv2.COLOR_BGR2HSV)
            h, s, v = cv2.split(hsv)
            b, g, r = cv2.split(face_roi)

            # Check saturation variance - screens have more uniform saturation
            sat_var = np.var(s)
            print(f"[SPOOF DEBUG] Saturation variance: {sat_var:.2f}")
            if sat_var < 300:  # Raised from 200 for better detection
                spoof_score += 15
                reasons.append("Low color variation")

            # 3. Screen blue light detection - screens emit more blue
            blue_ratio = np.mean(b) / (np.mean(r) + 1)
            print(f"[SPOOF DEBUG] Blue ratio: {blue_ratio:.2f}")
            if blue_ratio > 1.2:  # Screens typically have higher blue
                spoof_score += 20
                reasons.append("Screen blue light detected")

            # 4. Brightness uniformity - screens have very uniform brightness
            v_std = np.std(v)
            v_mean = np.mean(v)
            brightness_uniformity = v_std / (v_mean + 1)
            print(f"[SPOOF DEBUG] Brightness uniformity: {brightness_uniformity:.2f}")
            if brightness_uniformity < 0.25:  # Very uniform = likely screen
                spoof_score += 20
                reasons.append("Uniform brightness (screen detected)")

            # 5. High brightness detection - screens are backlit
            bright_pixels = np.sum(v > 200)  # Lowered from 240
            bright_ratio = bright_pixels / v.size
            print(f"[SPOOF DEBUG] Bright pixel ratio: {bright_ratio:.2f}")
            if bright_ratio > 0.3:  # More than 30% bright pixels
                spoof_score += 20
                reasons.append("Screen glare/backlight detected")

            # 6. Color channel uniformity - screens have more uniform RGB
            r_var = np.var(r)
            g_var = np.var(g)
            b_var = np.var(b)
            channel_similarity = 1.0 - (abs(r_var - g_var) + abs(g_var - b_var) + abs(r_var - b_var)) / (r_var + g_var + b_var + 1)
            print(f"[SPOOF DEBUG] Channel similarity: {channel_similarity:.2f}")
            if channel_similarity > 0.85:  # Very similar channels = screen
                spoof_score += 15
                reasons.append("Screen color pattern detected")

        # 7. Texture analysis using simplified LBP
        small_gray = cv2.resize(gray_roi, (64, 64))

        # Calculate local texture variance
        kernel_size = 5
        local_mean = cv2.blur(small_gray.astype(np.float32), (kernel_size, kernel_size))
        local_var = cv2.blur((small_gray.astype(np.float32) - local_mean) ** 2, (kernel_size, kernel_size))
        texture_score = np.mean(local_var)
        print(f"[SPOOF DEBUG] Texture score: {texture_score:.2f}")

        if texture_score < 200:  # Low texture = likely photo/screen
            spoof_score += 20
            reasons.append("Low texture variation")

        # 8. Edge analysis - moire patterns from screens
        edges = cv2.Canny(gray_roi, 30, 100)  # Lower thresholds
        edge_ratio = np.sum(edges > 0) / edges.size
        print(f"[SPOOF DEBUG] Edge ratio: {edge_ratio:.2f}")
        if edge_ratio < 0.03:  # Very few edges
            spoof_score += 10
            reasons.append("Too few facial features")
        elif edge_ratio > 0.25:  # Too many edges (moire pattern)
            spoof_score += 15
            reasons.append("Possible screen moire pattern")

        # 9. Histogram analysis - screens have unusual histograms
        hist = cv2.calcHist([gray_roi], [0], None, [256], [0, 256])
        hist_peaks = np.sum(hist > np.max(hist) * 0.3)  # Count significant peaks
        print(f"[SPOOF DEBUG] Histogram peaks: {hist_peaks}")
        if hist_peaks < 10:  # Very few intensity levels = screen
            spoof_score += 15
            reasons.append("Limited color depth (screen)")

        # LOWERED threshold for detection - was 50, now 35
        is_spoof = spoof_score >= 35
        reason_str = "; ".join(reasons) if reasons else "Real face detected"

        print(f"[SPOOF DETECTION] Final score: {spoof_score}, Is spoof: {is_spoof}, Reasons: {reason_str}")
        return is_spoof, spoof_score, reason_str

    except Exception as e:
        print(f"[SPOOF DETECTION] Error: {e}")
        import traceback
        traceback.print_exc()
        return False, 0, str(e)

# Database helper
def get_db():
    return mysql.connector.connect(**DB_CONFIG)

@app.route('/api/health', methods=['GET'])
def health():
    """Health check"""
    return jsonify({'success': True, 'message': 'Backend running'})

# ==================== LIVENESS DETECTION ====================

@app.route('/api/liveness/challenge', methods=['GET'])
def get_liveness_challenge():
    """Get a random liveness challenge for anti-spoofing"""
    challenge = random.choice(['blink', 'smile'])  # Simple challenges that work with Haar cascades
    instructions = {
        'blink': 'Please blink your eyes twice',
        'smile': 'Please smile at the camera'
    }
    return jsonify({
        'success': True,
        'challenge': challenge,
        'instruction': instructions[challenge]
    })

@app.route('/api/liveness/verify', methods=['POST'])
def verify_liveness():
    """Verify liveness based on the challenge"""
    try:
        data = request.json
        challenge = data.get('challenge')
        images = data.get('images', [])  # Array of base64 images

        if len(images) < 2:
            return jsonify({'success': False, 'message': 'Not enough images for verification'})

        results = []
        for img_data in images:
            # Decode base64 image
            if ',' in img_data:
                img_data = img_data.split(',')[1]
            img_bytes = base64.b64decode(img_data)
            nparr = np.frombuffer(img_bytes, np.uint8)
            frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

            if frame is None:
                continue

            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = face_cascade.detectMultiScale(gray, 1.3, 5)

            if len(faces) == 0:
                results.append({'face': False, 'eyes': 0, 'smile': False})
                continue

            for (x, y, w, h) in faces:
                roi_gray = gray[y:y+h, x:x+w]

                # Detect eyes
                eyes = eye_cascade.detectMultiScale(roi_gray, 1.1, 3, minSize=(30, 30))
                eye_count = len(eyes)

                # Detect smile
                smiles = smile_cascade.detectMultiScale(roi_gray, 1.1, 5, minSize=(15, 15))
                has_smile = len(smiles) > 0

                results.append({
                    'face': True,
                    'eyes': eye_count,
                    'smile': has_smile,
                    'face_w': w,
                    'face_h': h,
                    'face_x': x
                })
                break  # Only process first face

        # Verify based on challenge type
        passed = False
        message = ''

        if challenge == 'blink':
            # Check if eyes were detected in some frames but not others (indicating blink)
            eye_counts = [r.get('eyes', 0) for r in results if r.get('face')]
            if len(eye_counts) >= 2:
                # Look for variation in eye detection (blink = eyes disappear temporarily)
                has_variation = max(eye_counts) != min(eye_counts) or (0 in eye_counts and 2 in eye_counts)
                if has_variation or any(count == 0 for count in eye_counts):
                    passed = True
                    message = 'Blink detected successfully!'
                else:
                    message = 'No blink detected. Please try again.'
            else:
                message = 'Could not detect face consistently.'

        elif challenge == 'smile':
            # Check if smile was detected in at least one frame
            smile_results = [r.get('smile', False) for r in results if r.get('face')]
            if any(smile_results):
                passed = True
                message = 'Smile detected successfully!'
            else:
                message = 'No smile detected. Please try again.'

        elif challenge in ['turn_left', 'turn_right']:
            # Multi-signal detection — any ONE signal is enough to pass
            face_widths = [r.get('face_w', 0) if r.get('face') else 0 for r in results]
            face_xs    = [r.get('face_x', -1) if r.get('face') else -1 for r in results]
            eye_counts = [r.get('eyes', 0)   if r.get('face') else 0   for r in results]

            max_width = max(face_widths) if face_widths else 0

            if max_width == 0:
                message = 'No face detected. Please face the camera, then turn your head.'
            else:
                min_width  = min(face_widths)
                valid_xs   = [x for x in face_xs if x >= 0]
                max_eyes   = max(eye_counts) if eye_counts else 0

                # Signal 1: face disappeared in any frame (strong turn)
                face_disappeared = 0 in face_widths

                # Signal 2: face width reduced by 10%+ (gentle turn)
                width_reduced = min_width < max_width * 0.90

                # Signal 3: face shifted horizontally (natural turn movement)
                x_shifted = (max(valid_xs) - min(valid_xs)) > max_width * 0.12 if len(valid_xs) >= 2 else False

                # Signal 4: eyes dropped to 0 from 1-2 (profile view loses eyes)
                eyes_dropped = max_eyes >= 1 and min(eye_counts) == 0

                turned = face_disappeared or width_reduced or x_shifted or eyes_dropped

                if turned:
                    passed = True
                    message = 'Head turn detected successfully!'
                else:
                    message = 'No head turn detected. Please turn your head to the side.'

        return jsonify({
            'success': True,
            'passed': passed,
            'message': message,
            'details': results
        })

    except Exception as e:
        import traceback
        print(f"[ERROR] Liveness verification failed: {str(e)}")
        print(traceback.format_exc())
        return jsonify({'success': False, 'message': str(e)}), 500

# ==================== STUDENT ENDPOINTS ====================

@app.route('/api/students', methods=['POST'])
def add_student():
    """Add new student"""
    try:
        data = request.json

        conn = get_db()
        cursor = conn.cursor()

        # Get next student ID (Student_id is VARCHAR, so we need to generate it manually)
        cursor.execute("SELECT MAX(CAST(Student_id AS UNSIGNED)) FROM student")
        result = cursor.fetchone()
        next_id = (result[0] + 1) if result[0] else 1

        cursor.execute("""
            INSERT INTO student (Student_id, Name, Roll, Dep, Semester, Division, Phone, Email, Gender, Dob)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            str(next_id), data['name'], data['rollNo'], data['department'],
            data['semester'], data['section'], data['phone'],
            data['email'], data['gender'], data['dob']
        ))

        conn.commit()
        cursor.close()
        conn.close()

        return jsonify({'success': True, 'student_id': next_id})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/students', methods=['GET'])
def get_students():
    """Get all students"""
    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM student ORDER BY Student_id DESC LIMIT 50")
        students = cursor.fetchall()
        cursor.close()
        conn.close()

        return jsonify({'success': True, 'students': students})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/students/<int:student_id>', methods=['PUT'])
def update_student(student_id):
    """Update student details"""
    try:
        data = request.json

        conn = get_db()
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE student
            SET Name=%s, Roll=%s, Dep=%s, Semester=%s, Division=%s, Phone=%s, Email=%s, Gender=%s, Dob=%s
            WHERE Student_id=%s
        """, (
            data['name'], data['rollNo'], data['department'],
            data['semester'], data['section'], data['phone'],
            data['email'], data['gender'], data['dob'], student_id
        ))

        conn.commit()
        cursor.close()
        conn.close()

        return jsonify({'success': True, 'message': 'Student updated successfully'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/students/<int:student_id>', methods=['DELETE'])
def delete_student(student_id):
    """Delete student and related data"""
    try:
        conn = get_db()
        cursor = conn.cursor()

        # Delete attendance records
        cursor.execute("DELETE FROM attendance WHERE Student_id = %s", (student_id,))

        # Delete student record
        cursor.execute("DELETE FROM student WHERE Student_id = %s", (student_id,))

        conn.commit()
        cursor.close()
        conn.close()

        # Delete student photos from data folder
        for filename in os.listdir(DATA_DIR):
            if filename.startswith(f"user.{student_id}."):
                try:
                    os.remove(os.path.join(DATA_DIR, filename))
                except:
                    pass

        return jsonify({'success': True, 'message': 'Student deleted successfully'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

# ==================== PHOTO UPLOAD ====================

@app.route('/api/upload-photos', methods=['POST'])
def upload_photos():
    """Upload student photos"""
    try:
        data = request.json
        student_id = data['studentId']
        photos = data['photos']  # Array of base64 images

        # Save photos to data folder
        saved_count = 0
        for idx, photo_base64 in enumerate(photos):
            try:
                # Decode base64
                img_data = base64.b64decode(photo_base64.split(',')[1])
                nparr = np.frombuffer(img_data, np.uint8)
                img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

                # Convert to grayscale and detect face
                gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
                faces = face_cascade.detectMultiScale(gray, 1.3, 5)

                if len(faces) > 0:
                    # Save image
                    photo_path = os.path.join(DATA_DIR, f"user.{student_id}.{saved_count + 1}.jpg")
                    cv2.imwrite(photo_path, img)
                    saved_count += 1
            except Exception as e:
                print(f"Error saving photo {idx}: {e}")
                continue

        if saved_count == 0:
            return jsonify({'success': False, 'message': 'No faces detected in photos'}), 400

        # Train the classifier
        train_classifier()

        return jsonify({
            'success': True,
            'message': f'Uploaded {saved_count} photos and trained model'
        })
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

def train_classifier():
    """Train face recognition classifier"""
    try:
        # Get all face images
        faces = []
        ids = []

        for filename in os.listdir(DATA_DIR):
            if filename.startswith("user.") and filename.endswith(".jpg"):
                parts = filename.split(".")
                if len(parts) >= 3:
                    student_id = int(parts[1])
                    img_path = os.path.join(DATA_DIR, filename)
                    img = cv2.imread(img_path, cv2.IMREAD_GRAYSCALE)

                    if img is not None:
                        face_detected = face_cascade.detectMultiScale(img, 1.3, 5)
                        for (x, y, w, h) in face_detected:
                            faces.append(img[y:y+h, x:x+w])
                            ids.append(student_id)

        if len(faces) > 0:
            # Train recognizer
            recognizer = cv2.face.LBPHFaceRecognizer_create()
            recognizer.train(faces, np.array(ids))
            recognizer.save(CLASSIFIER_PATH)
            print(f"✓ Trained model with {len(faces)} faces")

    except Exception as e:
        print(f"Training error: {e}")

# ==================== ATTENDANCE RECOGNITION ====================

@app.route('/api/recognize-face', methods=['POST'])
def recognize_face():
    """Recognize face from camera image - returns only the best match with strict threshold"""
    try:
        data = request.json
        image_base64 = data['image']

        # Decode image
        img_data = base64.b64decode(image_base64.split(',')[1])
        nparr = np.frombuffer(img_data, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

        # Detect faces
        faces_detected = face_cascade.detectMultiScale(gray, 1.3, 5)

        if len(faces_detected) == 0:
            return jsonify({'success': True, 'students': []})

        # Load classifier
        if not os.path.exists(CLASSIFIER_PATH):
            return jsonify({'success': True, 'students': []})

        recognizer = cv2.face.LBPHFaceRecognizer_create()
        recognizer.read(CLASSIFIER_PATH)

        # Find the best match (lowest confidence = best match)
        best_match = None
        best_confidence = float('inf')
        spoof_detected = False
        spoof_info = None

        for (x, y, w, h) in faces_detected:
            roi_gray = gray[y:y+h, x:x+w]
            roi_color = img[y:y+h, x:x+w]

            # Check for photo/spoof attempt FIRST
            is_spoof, spoof_score, spoof_reason = detect_photo_spoof(img, roi_color)

            # Always store spoof info for debugging display on frontend
            spoof_info = {
                'detected': is_spoof,
                'score': spoof_score,
                'reason': spoof_reason
            }

            if is_spoof:
                spoof_detected = True
                print(f"[SPOOF DETECTION] Photo/spoof detected! Score: {spoof_score}, Reason: {spoof_reason}")
                # Don't process this face for recognition - it's a spoof
                continue

            try:
                student_id, confidence = recognizer.predict(roi_gray)

                # STRICT confidence check - only accept very confident matches (< 40)
                # This prevents matching one face to multiple students
                if confidence < 40 and confidence < best_confidence:
                    # Get student info
                    conn = get_db()
                    cursor = conn.cursor(dictionary=True)
                    cursor.execute("SELECT * FROM student WHERE Student_id = %s", (int(student_id),))
                    student = cursor.fetchone()
                    cursor.close()
                    conn.close()

                    if student:
                        best_match = student
                        best_confidence = confidence
                        print(f"[RECOGNIZE] Found match: {student['Name']} (ID: {student_id}, confidence: {confidence:.2f})")
                else:
                    print(f"[RECOGNIZE] Rejected match for ID {student_id} - confidence {confidence:.2f} too high (threshold: 40)")
            except Exception as e:
                print(f"[RECOGNIZE] Error processing face: {e}")
                continue

        # If spoof was detected and no valid match found
        if spoof_detected and not best_match:
            return jsonify({
                'success': True,
                'students': [],
                'photoDetected': True,
                'spoofInfo': spoof_info
            })

        if best_match:
            return jsonify({
                'success': True,
                'students': [best_match],
                'photoDetected': False,
                'spoofInfo': spoof_info  # Always include for frontend debug display
            })
        else:
            return jsonify({
                'success': True,
                'students': [],
                'photoDetected': False,
                'spoofInfo': spoof_info  # Always include for frontend debug display
            })
    except Exception as e:
        import traceback
        print(f"[ERROR] Face recognition failed: {str(e)}")
        print(traceback.format_exc())
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/mark-attendance', methods=['POST'])
def mark_attendance():
    """Mark attendance for student"""
    try:
        data = request.json
        student_id = data['studentId']
        # Use provided date or default to today
        attendance_date = data.get('date') or datetime.now().strftime('%Y-%m-%d')

        conn = get_db()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("SELECT * FROM student WHERE Student_id = %s", (student_id,))
        student = cursor.fetchone()

        if not student:
            cursor.close()
            conn.close()
            return jsonify({'success': False, 'message': 'Student not found'}), 404

        # Check if already marked for this date
        cursor.execute("SELECT * FROM attendance WHERE Student_id = %s AND Date = %s", (student_id, attendance_date))
        existing = cursor.fetchone()

        if existing:
            cursor.close()
            conn.close()
            return jsonify({'success': False, 'message': f'Already marked for {attendance_date}'})

        # Mark attendance
        current_time = datetime.now().strftime('%H:%M:%S')
        cursor.execute("""
            INSERT INTO attendance (Student_id, Roll, Name, Department, Time, Date, Status)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (student_id, student['Roll'], student['Name'], student['Dep'], current_time, attendance_date, 'Present'))

        conn.commit()
        cursor.close()
        conn.close()

        return jsonify({'success': True, 'message': f'Attendance marked for {student["Name"]} on {attendance_date}'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

# ==================== ATTENDANCE RECORDS ====================

@app.route('/api/attendance', methods=['GET'])
def get_attendance():
    """Get attendance records"""
    try:
        date = request.args.get('date')

        conn = get_db()
        cursor = conn.cursor(dictionary=True)

        if date:
            cursor.execute("SELECT * FROM attendance WHERE Date = %s ORDER BY Time DESC", (date,))
        else:
            cursor.execute("SELECT * FROM attendance ORDER BY Date DESC, Time DESC LIMIT 100")

        records = cursor.fetchall()
        cursor.close()
        conn.close()

        return jsonify({'success': True, 'records': records})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

# ==================== ANALYTICS ====================

@app.route('/api/analytics/stats', methods=['GET'])
def analytics_stats():
    """Get statistics"""
    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("SELECT COUNT(*) as total FROM student")
        total_students = cursor.fetchone()['total']

        today = datetime.now().strftime('%Y-%m-%d')
        cursor.execute("SELECT COUNT(*) as present FROM attendance WHERE Date = %s", (today,))
        present_today = cursor.fetchone()['present']

        cursor.execute("SELECT COUNT(DISTINCT Date) as total_days FROM attendance")
        total_days = cursor.fetchone()['total_days'] or 1

        cursor.execute("SELECT COUNT(*) as total_marks FROM attendance")
        total_marks = cursor.fetchone()['total_marks']

        avg_attendance = (total_marks / (total_days * total_students * 1.0) * 100) if total_students > 0 else 0

        cursor.close()
        conn.close()

        return jsonify({
            'success': True,
            'stats': {
                'totalStudents': total_students,
                'presentToday': present_today,
                'averageAttendance': round(avg_attendance, 2)
            }
        })
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

# ==================== PRIVACY ====================

@app.route('/api/attendance/delete', methods=['POST'])
def delete_attendance():
    """Delete attendance records"""
    try:
        data = request.json
        start_date = data['startDate']
        end_date = data['endDate']

        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM attendance WHERE Date BETWEEN %s AND %s", (start_date, end_date))
        deleted_count = cursor.rowcount
        conn.commit()
        cursor.close()
        conn.close()

        return jsonify({'success': True, 'message': f'Deleted {deleted_count} records', 'count': deleted_count})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/attendance/student/<int:student_id>', methods=['GET'])
def get_student_attendance(student_id):
    """Get attendance history for a specific student"""
    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)

        # Get student info
        cursor.execute("SELECT * FROM student WHERE Student_id = %s", (student_id,))
        student = cursor.fetchone()

        if not student:
            cursor.close()
            conn.close()
            return jsonify({'success': False, 'message': 'Student not found'}), 404

        # Get all attendance records for this student
        cursor.execute("""
            SELECT * FROM attendance
            WHERE Student_id = %s
            ORDER BY Date DESC
        """, (student_id,))
        records = cursor.fetchall()

        # Calculate statistics
        total_records = len(records)
        present_count = sum(1 for r in records if r['Status'] == 'Present')
        absent_count = sum(1 for r in records if r['Status'] == 'Absent')
        attendance_percentage = round((present_count / total_records * 100), 1) if total_records > 0 else 0

        cursor.close()
        conn.close()

        return jsonify({
            'success': True,
            'student': student,
            'records': records,
            'stats': {
                'totalDays': total_records,
                'presentDays': present_count,
                'absentDays': absent_count,
                'attendancePercentage': attendance_percentage
            }
        })
    except Exception as e:
        import traceback
        print(f"[ERROR] Get student attendance failed: {str(e)}")
        print(traceback.format_exc())
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/attendance/update', methods=['PUT'])
def update_attendance():
    """Update attendance status for a specific record"""
    try:
        data = request.json
        attendance_id = data.get('attendanceId')
        new_status = data.get('status')  # 'Present' or 'Absent'

        if not attendance_id or not new_status:
            return jsonify({'success': False, 'message': 'Missing attendanceId or status'}), 400

        if new_status not in ['Present', 'Absent']:
            return jsonify({'success': False, 'message': 'Status must be Present or Absent'}), 400

        conn = get_db()
        cursor = conn.cursor(dictionary=True)

        # Update the attendance record
        cursor.execute("""
            UPDATE attendance
            SET Status = %s, Time = %s
            WHERE Attendance_id = %s
        """, (new_status, datetime.now().strftime('%H:%M:%S'), attendance_id))

        if cursor.rowcount == 0:
            cursor.close()
            conn.close()
            return jsonify({'success': False, 'message': 'Attendance record not found'}), 404

        conn.commit()
        cursor.close()
        conn.close()

        return jsonify({
            'success': True,
            'message': f'Attendance updated to {new_status}'
        })
    except Exception as e:
        import traceback
        print(f"[ERROR] Update attendance failed: {str(e)}")
        print(traceback.format_exc())
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/attendance/finalize', methods=['POST'])
def finalize_attendance():
    """Mark all students who haven't been marked as Absent for the given date"""
    try:
        data = request.json
        attendance_date = data.get('date') or datetime.now().strftime('%Y-%m-%d')
        present_student_ids = data.get('presentStudentIds', [])  # List of student IDs already marked present

        conn = get_db()
        cursor = conn.cursor(dictionary=True)

        # Get all students
        cursor.execute("SELECT * FROM student")
        all_students = cursor.fetchall()

        # Get students already marked for this date
        cursor.execute("SELECT Student_id FROM attendance WHERE Date = %s", (attendance_date,))
        already_marked = [row['Student_id'] for row in cursor.fetchall()]

        absent_count = 0
        current_time = datetime.now().strftime('%H:%M:%S')

        for student in all_students:
            student_id = student['Student_id']
            # If student not already marked (either present or absent)
            if student_id not in already_marked and str(student_id) not in [str(x) for x in already_marked]:
                # Mark as Absent
                cursor.execute("""
                    INSERT INTO attendance (Student_id, Roll, Name, Department, Time, Date, Status)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                """, (student_id, student['Roll'], student['Name'], student['Dep'], current_time, attendance_date, 'Absent'))
                absent_count += 1

        conn.commit()
        cursor.close()
        conn.close()

        return jsonify({
            'success': True,
            'message': f'Marked {absent_count} students as Absent',
            'absentCount': absent_count
        })
    except Exception as e:
        import traceback
        print(f"[ERROR] Finalize attendance failed: {str(e)}")
        print(traceback.format_exc())
        return jsonify({'success': False, 'message': str(e)}), 500

if __name__ == '__main__':
    print("=" * 70)
    print("FACE RECOGNITION ATTENDANCE SYSTEM - INTEGRATED BACKEND")
    print("=" * 70)
    print(f"Data folder: {DATA_DIR}")
    print(f"Classifier: {CLASSIFIER_PATH}")
    print("API running on: http://localhost:5000")
    print("React frontend: http://localhost:5173")
    print("=" * 70)
    print("\nBackend ready! Start your React frontend now.\n")

    app.run(debug=True, host='0.0.0.0', port=5000, threaded=True)
