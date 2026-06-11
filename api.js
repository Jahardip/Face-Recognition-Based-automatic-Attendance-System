/**
 * API Service Layer
 * Handles all communication between React frontend and Flask backend
 */

const API_BASE_URL = 'http://localhost:5000/api';

/**
 * Generic API call handler
 */
async function apiCall(endpoint, options = {}) {
  try {
    const response = await fetch(`${API_BASE_URL}${endpoint}`, {
      headers: {
        'Content-Type': 'application/json',
        ...options.headers,
      },
      ...options,
    });

    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.message || 'API request failed');
    }

    return data;
  } catch (error) {
    console.error(`API Error (${endpoint}):`, error);
    throw error;
  }
}

// ==================== STUDENT ENDPOINTS ====================

/**
 * Add new student to database
 */
export async function addStudent(studentData) {
  return apiCall('/students', {
    method: 'POST',
    body: JSON.stringify(studentData),
  });
}

/**
 * Get all students
 */
export async function getStudents() {
  return apiCall('/students', {
    method: 'GET',
  });
}

/**
 * Update student details
 * @param {number} studentId - Student ID
 * @param {object} studentData - Updated student data
 */
export async function updateStudent(studentId, studentData) {
  return apiCall(`/students/${studentId}`, {
    method: 'PUT',
    body: JSON.stringify(studentData),
  });
}

/**
 * Delete student
 * @param {number} studentId - Student ID
 */
export async function deleteStudent(studentId) {
  return apiCall(`/students/${studentId}`, {
    method: 'DELETE',
  });
}

// ==================== PHOTO UPLOAD & TRAINING ====================

/**
 * Upload student photos and train face recognition
 * @param {number} studentId - Student ID
 * @param {Array} photos - Array of base64 encoded images
 */
export async function uploadPhotos(studentId, photos) {
  return apiCall('/upload-photos', {
    method: 'POST',
    body: JSON.stringify({
      studentId,
      photos,
    }),
  });
}

// ==================== ATTENDANCE RECOGNITION ====================

/**
 * Recognize face from camera image
 * @param {string} imageBase64 - Base64 encoded image
 * @param {string} date - Optional date to check attendance for (YYYY-MM-DD)
 */
export async function recognizeFace(imageBase64, date = null, purpose = '') {
  return apiCall('/recognize-face', {
    method: 'POST',
    body: JSON.stringify({
      image: imageBase64,
      date: date,
      purpose: purpose,
    }),
  });
}

/**
 * Mark attendance for student
 * @param {number} studentId - Student ID
 * @param {string} date - Attendance date (YYYY-MM-DD), defaults to today
 * @param {string} status - Attendance status ('Present' or 'Absent'), defaults to 'Present'
 * @param {string} subject - Subject name, defaults to 'General'
 */
export async function markAttendance(studentId, date = null, status = 'Present', subject = 'General') {
  return apiCall('/mark-attendance', {
    method: 'POST',
    body: JSON.stringify({
      studentId,
      date,
      status,
      subject,
    }),
  });
}

/**
 * Get attendance records
 * @param {string} date - Optional date filter (YYYY-MM-DD)
 */
export async function getAttendance(date = null) {
  const url = date ? `/attendance?date=${date}` : '/attendance';
  return apiCall(url, {
    method: 'GET',
  });
}

/**
 * Get attendance history for a specific student
 * @param {number} studentId - Student ID
 */
export async function getStudentAttendance(studentId) {
  return apiCall(`/attendance/student/${studentId}`, {
    method: 'GET',
  });
}

// ==================== ANALYTICS ====================

/**
 * Get analytics statistics
 */
export async function getAnalyticsStats() {
  return apiCall('/analytics/stats', {
    method: 'GET',
  });
}

// ==================== PRIVACY & DATA MANAGEMENT ====================

/**
 * Delete attendance records in date range
 * @param {string} startDate - Start date (YYYY-MM-DD)
 * @param {string} endDate - End date (YYYY-MM-DD)
 */
export async function deleteAttendanceRecords(startDate, endDate) {
  return apiCall('/attendance/delete', {
    method: 'POST',
    body: JSON.stringify({
      startDate,
      endDate,
    }),
  });
}

/**
 * Update attendance status for a specific record
 * @param {number} attendanceId - Attendance record ID
 * @param {string} status - New status ('Present' or 'Absent')
 */
export async function updateAttendance(attendanceId, status) {
  return apiCall('/attendance/update', {
    method: 'PUT',
    body: JSON.stringify({
      attendanceId,
      status,
    }),
  });
}

/**
 * Finalize attendance - mark all unrecognized students as Absent
 * @param {string} date - Attendance date (YYYY-MM-DD)
 * @param {Array} presentStudentIds - List of student IDs already marked present
 * @param {string} subject - Subject name, defaults to 'General'
 */
export async function finalizeAttendance(date, presentStudentIds = [], subject = 'General') {
  return apiCall('/attendance/finalize', {
    method: 'POST',
    body: JSON.stringify({
      date,
      presentStudentIds,
      subject,
    }),
  });
}

// ==================== LIVENESS DETECTION ====================

/**
 * Get a random liveness challenge
 */
export async function getLivenessChallenge() {
  return apiCall('/liveness/challenge', {
    method: 'GET',
  });
}

/**
 * Verify liveness based on captured images
 * @param {string} challenge - The challenge type (blink, smile)
 * @param {Array} images - Array of base64 encoded images
 */
export async function verifyLiveness(challenge, images) {
  return apiCall('/liveness/verify', {
    method: 'POST',
    body: JSON.stringify({
      challenge,
      images,
    }),
  });
}

/**
 * Get real-time feedback during liveness challenge
 * @param {string} challenge - Challenge type (smile, turn_left, turn_right)
 * @param {string} image - Single base64 encoded image
 * @param {number|null} initialPosition - Initial face position for turn challenges
 */
export async function getLivenessFeedback(challenge, image, initialPosition = null) {
  return apiCall('/liveness/feedback', {
    method: 'POST',
    body: JSON.stringify({
      challenge,
      image,
      initialPosition,
    }),
  });
}

// ==================== GROUP ATTENDANCE ====================

/**
 * Recognize multiple faces from an uploaded group photo
 * @param {string} imageBase64 - Base64 encoded group photo
 * @param {string} date - Attendance date (YYYY-MM-DD)
 */
export async function groupAttendance(imageBase64, date = null) {
  return apiCall('/group-attendance', {
    method: 'POST',
    body: JSON.stringify({
      image: imageBase64,
      date: date,
    }),
  });
}

// ==================== EMAIL SERVICE ====================

/**
 * Send attendance report to a specific student
 * @param {number} studentId - Student ID
 */
export async function sendAttendanceReport(studentId) {
  return apiCall(`/email/send-report/${studentId}`, {
    method: 'POST',
  });
}

/**
 * Send attendance reports to all students with email addresses
 */
export async function sendAllAttendanceReports() {
  return apiCall('/email/send-all-reports', {
    method: 'POST',
  });
}

/**
 * Preview email content for a student
 * @param {number} studentId - Student ID
 */
export async function previewAttendanceEmail(studentId) {
  return apiCall(`/email/preview/${studentId}`, {
    method: 'GET',
  });
}

/**
 * Get email configuration
 */
export async function getEmailConfig() {
  return apiCall('/email/config', {
    method: 'GET',
  });
}

/**
 * Update email configuration
 * @param {object} config - Email configuration
 */
export async function updateEmailConfig(config) {
  return apiCall('/email/config', {
    method: 'PUT',
    body: JSON.stringify(config),
  });
}

/**
 * Send test email
 * @param {string} email - Email address to send test to
 */
export async function sendTestEmail(email) {
  return apiCall('/email/test', {
    method: 'POST',
    body: JSON.stringify({ email }),
  });
}

// ==================== HEALTH CHECK ====================

/**
 * Check backend health
 */
export async function healthCheck() {
  return apiCall('/health', {
    method: 'GET',
  });
}
