import { useState, useEffect } from 'react';
import { Container, Row, Col, Card, Table, Spinner, Badge, Button, Form } from 'react-bootstrap';
import { FaChartLine, FaChartBar, FaUserCheck, FaUserTimes, FaCalendarAlt, FaUsers, FaDownload, FaUser, FaChartPie, FaEdit, FaCheck, FaTimes, FaQuestionCircle } from 'react-icons/fa';
import { getAttendance, getAnalyticsStats, getStudents, getStudentAttendance, updateAttendance } from '../services/api';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  BarElement,
  Title,
  Tooltip,
  Legend,
} from 'chart.js';
import { Bar } from 'react-chartjs-2';

// Register Chart.js components
ChartJS.register(
  CategoryScale,
  LinearScale,
  BarElement,
  Title,
  Tooltip,
  Legend
);

const Analytics = () => {
  const [selectedDate, setSelectedDate] = useState(new Date().toISOString().split('T')[0]);
  const [attendanceRecords, setAttendanceRecords] = useState([]);
  const [availableDates, setAvailableDates] = useState([]);
  const [visibleDatesCount, setVisibleDatesCount] = useState(6);
  const [stats, setStats] = useState({
    totalStudents: 0,
    presentToday: 0,
    absentToday: 0,
    averageAttendance: 0
  });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  // Student-specific analytics
  const [students, setStudents] = useState([]);
  const [selectedStudent, setSelectedStudent] = useState('');
  const [studentData, setStudentData] = useState(null);
  const [loadingStudent, setLoadingStudent] = useState(false);

  // Manual edit state
  const [editingId, setEditingId] = useState(null);
  const [updating, setUpdating] = useState(false);

  // Handle manual attendance update
  const handleUpdateAttendance = async (attendanceId, newStatus) => {
    console.log('[Edit] handleUpdateAttendance called with:', { attendanceId, newStatus });
    try {
      setUpdating(true);
      const response = await updateAttendance(attendanceId, newStatus);
      console.log('[Edit] API response:', response);
      if (response.success) {
        // Update local state
        setAttendanceRecords(prev =>
          prev.map(record =>
            record.Attendance_id === attendanceId
              ? { ...record, Status: newStatus }
              : record
          )
        );
        setEditingId(null);
        // Reload stats
        loadData();
      }
    } catch (err) {
      console.error('Error updating attendance:', err);
      alert('Failed to update attendance');
    } finally {
      setUpdating(false);
    }
  };

  useEffect(() => {
    loadData();
    loadStudents();
    loadAvailableDates();
  }, [selectedDate]);

  useEffect(() => {
    if (selectedStudent) {
      loadStudentData(selectedStudent);
    } else {
      setStudentData(null);
    }
  }, [selectedStudent]);

  const loadStudents = async () => {
    try {
      const response = await getStudents();
      if (response.success) {
        setStudents(response.students || []);
      }
    } catch (err) {
      console.error('Error loading students:', err);
    }
  };

  const loadAvailableDates = async () => {
    try {
      const response = await getAttendance();
      if (response.success) {
        const dates = [...new Set(response.records.map(r => r.Date))].sort().reverse();
        setAvailableDates(dates);
      }
    } catch (err) {
      console.error('Error loading dates:', err);
    }
  };

  const loadStudentData = async (studentId) => {
    try {
      setLoadingStudent(true);
      const response = await getStudentAttendance(studentId);
      if (response.success) {
        setStudentData(response);
      }
    } catch (err) {
      console.error('Error loading student data:', err);
    } finally {
      setLoadingStudent(false);
    }
  };

  const loadData = async () => {
    try {
      setLoading(true);
      setError('');

      const attendanceResponse = await getAttendance(selectedDate);
      if (attendanceResponse.success) {
        console.log('[Analytics] Loaded records:', attendanceResponse.records);
        setAttendanceRecords(attendanceResponse.records || []);
      }

      const statsResponse = await getAnalyticsStats();
      if (statsResponse.success) {
        const presentCount = (attendanceResponse.records || []).filter(r => r.Status === 'Present').length;
        const absentCount = (attendanceResponse.records || []).filter(r => r.Status === 'Absent').length;

        setStats({
          totalStudents: statsResponse.stats.totalStudents,
          presentToday: presentCount,
          absentToday: absentCount,
          averageAttendance: statsResponse.stats.averageAttendance
        });
      }
    } catch (err) {
      console.error('Error loading analytics:', err);
      setError('Failed to load analytics data');
    } finally {
      setLoading(false);
    }
  };

  const exportToCSV = () => {
    if (attendanceRecords.length === 0) return;

    const headers = ['Student ID', 'Roll No', 'Name', 'Department', 'Time', 'Date', 'Purpose', 'Status'];
    const csvData = attendanceRecords.map(record => [
      record.Student_id,
      record.Roll,
      record.Name,
      record.Department,
      record.Time,
      record.Date,
      record.Subject || 'General',
      record.Status
    ]);

    const csvContent = [
      headers.join(','),
      ...csvData.map(row => row.join(','))
    ].join('\n');

    const blob = new Blob([csvContent], { type: 'text/csv' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `attendance_${selectedDate}.csv`;
    a.click();
    window.URL.revokeObjectURL(url);
  };

  const presentPercentage = stats.totalStudents > 0
    ? Math.round((stats.presentToday / stats.totalStudents) * 100)
    : 0;

  const absentPercentage = stats.totalStudents > 0
    ? Math.round((stats.absentToday / stats.totalStudents) * 100)
    : 0;

  // Generate attendance bar chart using Chart.js (matplotlib-style)
  const renderAttendanceBarChart = () => {
    if (!studentData || !studentData.records || studentData.records.length === 0) {
      return (
        <div className="text-center py-4 text-muted">
          <FaChartBar size={40} style={{ opacity: 0.5 }} />
          <p className="mt-2">No attendance history available</p>
        </div>
      );
    }

    // Get last 30 days of attendance, reversed for chronological order
    const last30Records = studentData.records.slice(0, 30).reverse();

    // Prepare data for Chart.js
    const labels = last30Records.map(record => {
      const date = new Date(record.Date);
      return `${date.getDate()}/${date.getMonth() + 1}`;
    });

    const data = {
      labels,
      datasets: [
        {
          label: 'Attendance',
          data: last30Records.map(record => record.Status === 'Present' ? 1 : 0),
          backgroundColor: last30Records.map(record =>
            record.Status === 'Present' ? 'rgba(56, 239, 125, 0.8)' : 'rgba(245, 87, 108, 0.8)'
          ),
          borderColor: last30Records.map(record =>
            record.Status === 'Present' ? '#38ef7d' : '#f5576c'
          ),
          borderWidth: 1,
          borderRadius: 4,
        },
      ],
    };

    const options = {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          display: false,
        },
        title: {
          display: true,
          text: `Attendance History (Last ${last30Records.length} Days)`,
          color: '#ffffff',
          font: {
            size: 14,
            weight: 'bold',
          },
        },
        tooltip: {
          callbacks: {
            label: (context) => {
              const record = last30Records[context.dataIndex];
              return `${record.Date}: ${record.Status}`;
            },
          },
          backgroundColor: 'rgba(26, 26, 46, 0.95)',
          titleColor: '#fff',
          bodyColor: '#fff',
          borderColor: '#667eea',
          borderWidth: 1,
        },
      },
      scales: {
        x: {
          grid: {
            color: 'rgba(255, 255, 255, 0.1)',
          },
          ticks: {
            color: '#b8b8c0',
            maxRotation: 45,
            minRotation: 45,
            font: {
              size: 10,
            },
          },
        },
        y: {
          beginAtZero: true,
          max: 1,
          grid: {
            color: 'rgba(255, 255, 255, 0.1)',
          },
          ticks: {
            color: '#b8b8c0',
            stepSize: 1,
            callback: (value) => value === 1 ? 'Present' : 'Absent',
          },
        },
      },
    };

    return (
      <div style={{ height: '250px' }}>
        <Bar data={data} options={options} />
        <div className="d-flex justify-content-center gap-3 mt-2">
          <Badge bg="success">Present</Badge>
          <Badge bg="danger">Absent</Badge>
        </div>
      </div>
    );
  };

  // Render circular progress for student attendance
  const renderCircularProgress = (percentage) => {
    const radius = 60;
    const circumference = 2 * Math.PI * radius;
    const offset = circumference - (percentage / 100) * circumference;
    const color = percentage >= 75 ? '#38ef7d' : percentage >= 50 ? '#ffc107' : '#f5576c';

    return (
      <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center' }}>
        <div style={{ position: 'relative', width: '150px', height: '150px' }}>
          <svg width="150" height="150" style={{ transform: 'rotate(-90deg)' }}>
            <circle
              cx="75"
              cy="75"
              r={radius}
              fill="none"
              stroke="rgba(255,255,255,0.1)"
              strokeWidth="10"
            />
            <circle
              cx="75"
              cy="75"
              r={radius}
              fill="none"
              stroke={color}
              strokeWidth="10"
              strokeDasharray={circumference}
              strokeDashoffset={offset}
              strokeLinecap="round"
              style={{ transition: 'stroke-dashoffset 0.5s ease' }}
            />
          </svg>
          <div style={{
            position: 'absolute',
            top: '50%',
            left: '50%',
            transform: 'translate(-50%, -50%)',
            textAlign: 'center'
          }}>
            <span style={{ color, fontSize: '2rem', fontWeight: 'bold', lineHeight: 1 }}>{percentage}%</span>
          </div>
        </div>
        <p className="text-muted small" style={{ marginTop: '15px', marginBottom: 0 }}>Attendance Rate</p>
      </div>
    );
  };

  return (
    <Container fluid className="fade-in-up">
      <h1 className="page-title mb-4">Analytics & Reports</h1>

      {/* Student Selector Section */}
      <Card className="feature-card mb-4" style={{ borderLeft: '4px solid #667eea' }}>
        <Card.Body>
          <Row className="align-items-center">
            <Col md={4}>
              <h5 style={{ color: '#fff' }}>
                <FaUser className="me-2" />
                Individual Analytics
              </h5>
              <p className="text-muted small mb-0">Select a person to view their attendance history</p>
            </Col>
            <Col md={8}>
              <Form.Select
                value={selectedStudent}
                onChange={(e) => setSelectedStudent(e.target.value)}
                style={{
                  fontSize: '1.1rem',
                  padding: '12px',
                  backgroundColor: '#1e1e3f',
                  color: '#ffffff',
                  border: '1px solid rgba(102, 126, 234, 0.5)'
                }}
              >
                <option value="" style={{ backgroundColor: '#1e1e3f', color: '#ffffff' }}>-- Select a Person --</option>
                {students.map(student => (
                  <option
                    key={student.Student_id}
                    value={student.Student_id}
                    style={{ backgroundColor: '#1e1e3f', color: '#ffffff' }}
                  >
                    {student.Name} ({student.Roll}) - {student.Dep}
                  </option>
                ))}
              </Form.Select>
            </Col>
          </Row>
        </Card.Body>
      </Card>

      {/* Student Analytics Section */}
      {selectedStudent && (
        <Row className="mb-4">
          <Col lg={4} className="mb-3">
            <Card className="feature-card h-100">
              <Card.Body className="text-center">
                {loadingStudent ? (
                  <Spinner animation="border" />
                ) : studentData ? (
                  <>
                    <h5 className="mb-3">{studentData.student?.Name}</h5>
                    <p className="text-muted small">Roll: {studentData.student?.Roll}</p>
                    <p className="text-muted small">Department: {studentData.student?.Dep}</p>
                    <hr style={{ borderColor: 'rgba(255,255,255,0.1)' }} />
                    {renderCircularProgress(studentData.stats?.attendancePercentage || 0)}
                  </>
                ) : (
                  <p className="text-muted">No data available</p>
                )}
              </Card.Body>
            </Card>
          </Col>
          <Col lg={4} className="mb-3">
            <Card className="feature-card h-100">
              <Card.Body>
                <h5 className="mb-4">
                  <FaChartPie className="me-2" />
                  Attendance Summary
                </h5>
                {loadingStudent ? (
                  <Spinner animation="border" />
                ) : studentData?.stats ? (
                  <>
                    <div className="mb-3 p-3" style={{ background: 'rgba(102, 126, 234, 0.2)', borderRadius: '10px' }}>
                      <div className="d-flex justify-content-between">
                        <span>Total Days Recorded</span>
                        <strong style={{ color: '#667eea' }}>{studentData.stats.totalDays}</strong>
                      </div>
                    </div>
                    <div className="mb-3 p-3" style={{ background: 'rgba(56, 239, 125, 0.2)', borderRadius: '10px' }}>
                      <div className="d-flex justify-content-between">
                        <span><FaUserCheck className="me-2" />Days Present</span>
                        <strong style={{ color: '#38ef7d' }}>{studentData.stats.presentDays}</strong>
                      </div>
                    </div>
                    <div className="mb-3 p-3" style={{ background: 'rgba(245, 87, 108, 0.2)', borderRadius: '10px' }}>
                      <div className="d-flex justify-content-between">
                        <span><FaUserTimes className="me-2" />Days Absent</span>
                        <strong style={{ color: '#f5576c' }}>{studentData.stats.absentDays}</strong>
                      </div>
                    </div>
                  </>
                ) : (
                  <p className="text-muted text-center">No statistics available</p>
                )}
              </Card.Body>
            </Card>
          </Col>
          <Col lg={4} className="mb-3">
            <Card className="feature-card h-100">
              <Card.Body>
                <h5 className="mb-4">
                  <FaChartBar className="me-2" />
                  Attendance History
                </h5>
                {loadingStudent ? (
                  <Spinner animation="border" />
                ) : (
                  renderAttendanceBarChart()
                )}
              </Card.Body>
            </Card>
          </Col>
        </Row>
      )}

      {/* Complete Attendance Log for Selected Student */}
      {selectedStudent && studentData?.records?.length > 0 && (
        <Card className="feature-card mb-4">
          <Card.Body>
            <h5 className="mb-3" style={{ color: '#fff' }}>
              <FaCalendarAlt className="me-2" />
              Complete Attendance Log for {studentData.student?.Name}
            </h5>
            <div className="table-responsive" style={{ maxHeight: '300px', overflowY: 'auto', borderRadius: '10px', background: '#1e1e3f' }}>
              <table style={{ width: '100%', borderCollapse: 'collapse' }}>
                <thead style={{ background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)', position: 'sticky', top: 0 }}>
                  <tr>
                    <th style={{ color: '#fff', fontWeight: '600', padding: '15px' }}>Date</th>
                    <th style={{ color: '#fff', fontWeight: '600', padding: '15px' }}>Time</th>
                    <th style={{ color: '#fff', fontWeight: '600', padding: '15px' }}>Purpose</th>
                    <th style={{ color: '#fff', fontWeight: '600', padding: '15px' }}>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {studentData.records.map((record, index) => (
                    <tr
                      key={index}
                      style={{
                        background: index % 2 === 0 ? '#252550' : '#2a2a55',
                        borderBottom: '1px solid rgba(255,255,255,0.1)'
                      }}
                    >
                      <td style={{ color: '#ffffff', padding: '12px 15px', background: 'inherit' }}>{record.Date}</td>
                      <td style={{ color: '#ffffff', padding: '12px 15px', background: 'inherit' }}>{record.Time || '-'}</td>
                      <td style={{ color: '#ffffff', padding: '12px 15px', background: 'inherit' }}>{record.Subject || '-'}</td>
                      <td style={{ padding: '12px 15px', background: 'inherit' }}>
                        <Badge
                          bg={record.Status === 'Present' ? 'success' : 'danger'}
                          style={{
                            padding: '8px 15px',
                            fontSize: '0.9rem',
                            fontWeight: '500'
                          }}
                        >
                          {record.Status === 'Present' ? <FaUserCheck className="me-1" /> : <FaUserTimes className="me-1" />}
                          {record.Status}
                        </Badge>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card.Body>
        </Card>
      )}

      <hr style={{ borderColor: 'rgba(255,255,255,0.2)', margin: '30px 0' }} />

      {/* Date Selector */}
      <Card className="feature-card mb-4">
        <Card.Body>
          <Row className="align-items-center mb-3">
            <Col md={6}>
              <h5 style={{ color: '#fff' }}>
                <FaCalendarAlt className="me-2" />
                Daily Attendance Report
              </h5>
              <p className="text-muted small mb-0">Choose a date to see all attendance records</p>
            </Col>
            <Col md={4}>
              <input
                type="date"
                className="form-control"
                value={selectedDate}
                onChange={(e) => setSelectedDate(e.target.value)}
                style={{ fontSize: '1.1rem', padding: '12px' }}
              />
            </Col>
            <Col md={2}>
              <Button
                className="btn-gradient w-100"
                onClick={exportToCSV}
                disabled={attendanceRecords.length === 0}
              >
                <FaDownload className="me-2" />
                Export
              </Button>
            </Col>
          </Row>

          {availableDates.length > 0 && (
            <Row>
              <Col>
                <div className="p-3" style={{ background: 'rgba(102, 126, 234, 0.15)', borderRadius: '10px', border: '1px solid rgba(102, 126, 234, 0.3)' }}>
                  <strong style={{ color: '#fff', fontSize: '0.9rem' }}>Available Dates ({availableDates.length}):</strong>
                  <p className="text-muted small mb-2" style={{ fontSize: '0.8rem' }}>Click a date to select it</p>
                  <div className="mt-2">
                    {availableDates.slice(0, visibleDatesCount).map((date, idx) => (
                      <Badge
                        key={idx}
                        className="me-2 mb-2"
                        style={{
                          cursor: 'pointer',
                          transition: 'all 0.2s',
                          padding: '0.4rem 0.6rem',
                          fontSize: '0.85rem',
                          background: selectedDate === date
                            ? '#ffffff'
                            : '#e0e0e0',
                          border: selectedDate === date
                            ? '2px solid #4facfe'
                            : '2px solid transparent',
                          color: '#000000',
                          fontWeight: '700',
                          boxShadow: selectedDate === date
                            ? '0 0 10px rgba(79, 172, 254, 0.6)'
                            : 'none'
                        }}
                        onClick={() => setSelectedDate(date)}
                        onMouseEnter={(e) => {
                          e.target.style.transform = 'scale(1.05)';
                          e.target.style.opacity = '0.85';
                        }}
                        onMouseLeave={(e) => {
                          e.target.style.transform = 'scale(1)';
                          e.target.style.opacity = '1';
                        }}
                      >
                        {date.replace(/-/g, '/')}
                      </Badge>
                    ))}
                    {availableDates.length > visibleDatesCount && (
                      <Button
                        variant="outline-secondary"
                        size="sm"
                        className="mb-2"
                        onClick={() => setVisibleDatesCount(prev => prev + 6)}
                        style={{
                          fontSize: '0.75rem',
                          padding: '0.25rem 0.75rem',
                          borderRadius: '15px'
                        }}
                      >
                        +{availableDates.length - visibleDatesCount} more
                      </Button>
                    )}
                  </div>
                </div>
              </Col>
            </Row>
          )}
        </Card.Body>
      </Card>

      {/* Stats Cards */}
      <Row className="mb-4">
        <Col md={3} className="mb-3">
          <div className="stats-card" style={{ borderLeftColor: '#667eea' }}>
            <div className="d-flex justify-content-between align-items-center">
              <div>
                <p className="text-muted mb-1">Total People</p>
                <h2 className="mb-0" style={{ color: '#667eea' }}>
                  {loading ? <Spinner size="sm" /> : stats.totalStudents}
                </h2>
              </div>
              <FaUsers size={40} style={{ color: '#667eea' }} />
            </div>
          </div>
        </Col>
        <Col md={3} className="mb-3">
          <div className="stats-card" style={{ borderLeftColor: '#38ef7d' }}>
            <div className="d-flex justify-content-between align-items-center">
              <div>
                <p className="text-muted mb-1">Present</p>
                <h2 className="mb-0" style={{ color: '#38ef7d' }}>
                  {loading ? <Spinner size="sm" /> : `${stats.presentToday} (${presentPercentage}%)`}
                </h2>
              </div>
              <FaUserCheck size={40} style={{ color: '#38ef7d' }} />
            </div>
          </div>
        </Col>
        <Col md={3} className="mb-3">
          <div className="stats-card" style={{ borderLeftColor: '#f5576c' }}>
            <div className="d-flex justify-content-between align-items-center">
              <div>
                <p className="text-muted mb-1">Absent</p>
                <h2 className="mb-0" style={{ color: '#f5576c' }}>
                  {loading ? <Spinner size="sm" /> : `${stats.absentToday} (${absentPercentage}%)`}
                </h2>
              </div>
              <FaUserTimes size={40} style={{ color: '#f5576c' }} />
            </div>
          </div>
        </Col>
        <Col md={3} className="mb-3">
          <div className="stats-card" style={{ borderLeftColor: '#4facfe' }}>
            <div className="d-flex justify-content-between align-items-center">
              <div>
                <p className="text-muted mb-1">Overall Average</p>
                <h2 className="mb-0" style={{ color: '#4facfe' }}>
                  {loading ? <Spinner size="sm" /> : `${stats.averageAttendance}%`}
                </h2>
              </div>
              <FaChartLine size={40} style={{ color: '#4facfe' }} />
            </div>
          </div>
        </Col>
      </Row>

      {/* Attendance Records Table */}
      <Row>
        <Col>
          <Card className="feature-card">
            <Card.Body>
              <div className="d-flex justify-content-between align-items-center mb-4">
                <h4 className="mb-0">
                  <FaChartBar className="me-2" />
                  Attendance Records for {selectedDate}
                </h4>
                <Badge bg="primary" style={{ fontSize: '1rem', padding: '8px 15px' }}>
                  {attendanceRecords.length} Records
                </Badge>
              </div>

              {loading ? (
                <div className="text-center py-5">
                  <Spinner animation="border" variant="primary" />
                  <p className="mt-3">Loading attendance records...</p>
                </div>
              ) : error ? (
                <div className="text-center py-5 text-danger">
                  <p>{error}</p>
                </div>
              ) : attendanceRecords.length === 0 ? (
                <div className="text-center py-5">
                  <FaCalendarAlt size={60} style={{ color: '#667eea', opacity: 0.5 }} />
                  <p className="mt-3 text-muted">No attendance records for this date</p>
                  <p className="small text-muted">Take attendance on the Attendance page first</p>
                </div>
              ) : (
                <div className="table-responsive" style={{ borderRadius: '10px', overflow: 'hidden' }}>
                  <table style={{ width: '100%', background: '#1e1e3f', marginBottom: 0, borderCollapse: 'collapse' }}>
                    <thead style={{ background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)' }}>
                      <tr>
                        <th style={{ color: '#fff', fontWeight: '600', padding: '15px' }}>#</th>
                        <th style={{ color: '#fff', fontWeight: '600', padding: '15px' }}>ID</th>
                        <th style={{ color: '#fff', fontWeight: '600', padding: '15px' }}>ID</th>
                        <th style={{ color: '#fff', fontWeight: '600', padding: '15px' }}>Name</th>
                        <th style={{ color: '#fff', fontWeight: '600', padding: '15px' }}>Department</th>
                        <th style={{ color: '#fff', fontWeight: '600', padding: '15px' }}>Time</th>
                        <th style={{ color: '#fff', fontWeight: '600', padding: '15px' }}>Subject</th>
                        <th style={{ color: '#fff', fontWeight: '600', padding: '15px' }}>Status</th>
                        <th style={{ color: '#fff', fontWeight: '600', padding: '15px', textAlign: 'center' }}>Actions</th>
                      </tr>
                    </thead>
                    <tbody>
                      {attendanceRecords.map((record, index) => (
                        <tr
                          key={record.Attendance_id || index}
                          style={{
                            background: index % 2 === 0 ? '#252550' : '#2a2a55',
                            borderBottom: '1px solid rgba(255,255,255,0.1)'
                          }}
                        >
                          <td style={{ color: '#ffffff', padding: '12px 15px', background: 'inherit' }}>{index + 1}</td>
                          <td style={{ color: '#ffffff', padding: '12px 15px', background: 'inherit' }}>{record.Student_id}</td>
                          <td style={{ color: '#ffffff', padding: '12px 15px', background: 'inherit' }}>{record.Roll}</td>
                          <td style={{ color: '#ffffff', padding: '12px 15px', background: 'inherit', fontWeight: '500' }}>{record.Name}</td>
                          <td style={{ color: '#ffffff', padding: '12px 15px', background: 'inherit' }}>{record.Department}</td>
                          <td style={{ color: '#ffffff', padding: '12px 15px', background: 'inherit' }}>{record.Time || '-'}</td>
                          <td style={{ color: '#ffffff', padding: '12px 15px', background: 'inherit' }}>{record.Subject || '-'}</td>
                          <td style={{ padding: '12px 15px', background: 'inherit' }}>
                            {editingId === record.Attendance_id ? (
                              <div className="d-flex gap-2">
                                <Button
                                  size="sm"
                                  variant="success"
                                  onClick={(e) => {
                                    e.preventDefault();
                                    e.stopPropagation();
                                    console.log('[Edit] Present button clicked');
                                    handleUpdateAttendance(record.Attendance_id, 'Present');
                                  }}
                                  disabled={updating}
                                  style={{ padding: '5px 10px' }}
                                >
                                  <FaCheck /> Present
                                </Button>
                                <Button
                                  size="sm"
                                  variant="danger"
                                  onClick={(e) => {
                                    e.preventDefault();
                                    e.stopPropagation();
                                    console.log('[Edit] Absent button clicked');
                                    handleUpdateAttendance(record.Attendance_id, 'Absent');
                                  }}
                                  disabled={updating}
                                  style={{ padding: '5px 10px' }}
                                >
                                  <FaTimes /> Absent
                                </Button>
                                <Button
                                  size="sm"
                                  variant="secondary"
                                  onClick={() => setEditingId(null)}
                                  disabled={updating}
                                  style={{ padding: '5px 10px' }}
                                >
                                  Cancel
                                </Button>
                              </div>
                            ) : (
                              <Badge
                                bg={record.Status === 'Present' ? 'success' : 'danger'}
                                style={{
                                  padding: '8px 15px',
                                  fontSize: '0.9rem',
                                  fontWeight: '500'
                                }}
                              >
                                {record.Status === 'Present' ? (
                                  <>
                                    <FaUserCheck className="me-1" />
                                    Present
                                  </>
                                ) : (
                                  <>
                                    <FaUserTimes className="me-1" />
                                    Absent
                                  </>
                                )}
                              </Badge>
                            )}
                          </td>
                          <td style={{ padding: '12px 15px', background: 'inherit', textAlign: 'center' }}>
                            {editingId !== record.Attendance_id && (
                              <Button
                                size="sm"
                                variant="outline-light"
                                onClick={() => {
                                  console.log('[Edit] Edit button clicked for record:', record);
                                  console.log('[Edit] Setting editingId to:', record.Attendance_id);
                                  setEditingId(record.Attendance_id);
                                }}
                                style={{
                                  padding: '6px 12px',
                                  borderColor: '#667eea',
                                  color: '#667eea'
                                }}
                              >
                                <FaEdit className="me-1" />
                                Edit
                              </Button>
                            )}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </Card.Body>
          </Card>
        </Col>
      </Row>

      {/* Summary Section */}
      {!loading && attendanceRecords.length > 0 && (
        <Row className="mt-4">
          <Col md={6}>
            <Card className="feature-card">
              <Card.Body>
                <h5 className="mb-3" style={{ color: '#fff' }}>
                  <FaUserCheck className="me-2" style={{ color: '#38ef7d' }} />
                  Present ({attendanceRecords.filter(r => r.Status === 'Present').length})
                </h5>
                <div style={{ maxHeight: '250px', overflowY: 'auto' }}>
                  {attendanceRecords
                    .filter(r => r.Status === 'Present')
                    .map((record, index) => (
                      <div
                        key={index}
                        className="d-flex justify-content-between align-items-center p-3 mb-2"
                        style={{
                          background: 'rgba(56, 239, 125, 0.25)',
                          borderRadius: '10px',
                          borderLeft: '4px solid #38ef7d'
                        }}
                      >
                        <div>
                          <strong style={{ color: '#ffffff', fontSize: '1rem', fontWeight: '600' }}>{record.Name}</strong>
                          <span style={{ color: '#c0c0c8', marginLeft: '10px' }}>({record.Roll})</span>
                          <div style={{ color: '#a0a0a8', fontSize: '0.85rem' }}>{record.Department}</div>
                        </div>
                        <span style={{ color: '#38ef7d', fontWeight: '500' }}>{record.Time || '-'}</span>
                      </div>
                    ))}
                  {attendanceRecords.filter(r => r.Status === 'Present').length === 0 && (
                    <p style={{ color: '#b8b8c0', textAlign: 'center' }}>No one present</p>
                  )}
                </div>
              </Card.Body>
            </Card>
          </Col>
          <Col md={6}>
            <Card className="feature-card">
              <Card.Body>
                <h5 className="mb-3" style={{ color: '#fff' }}>
                  <FaUserTimes className="me-2" style={{ color: '#f5576c' }} />
                  Absent ({attendanceRecords.filter(r => r.Status === 'Absent').length})
                </h5>
                <div style={{ maxHeight: '250px', overflowY: 'auto' }}>
                  {attendanceRecords
                    .filter(r => r.Status === 'Absent')
                    .map((record, index) => (
                      <div
                        key={index}
                        className="d-flex justify-content-between align-items-center p-3 mb-2"
                        style={{
                          background: 'rgba(245, 87, 108, 0.25)',
                          borderRadius: '10px',
                          borderLeft: '4px solid #f5576c'
                        }}
                      >
                        <div>
                          <strong style={{ color: '#ffffff', fontSize: '1rem', fontWeight: '600' }}>{record.Name}</strong>
                          <span style={{ color: '#c0c0c8', marginLeft: '10px' }}>({record.Roll})</span>
                          <div style={{ color: '#a0a0a8', fontSize: '0.85rem' }}>{record.Department}</div>
                        </div>
                        <span style={{ color: '#f5576c', fontWeight: '500' }}>Absent</span>
                      </div>
                    ))}
                  {attendanceRecords.filter(r => r.Status === 'Absent').length === 0 && (
                    <p style={{ color: '#b8b8c0', textAlign: 'center' }}>No one absent</p>
                  )}
                </div>
              </Card.Body>
            </Card>
          </Col>
        </Row>
      )}

      {/* How to Use Section */}
      <Row style={{ position: 'relative', zIndex: 2, clear: 'both' }}>
        <Col xs={12}>
          <Card className="feature-card mt-4" style={{ position: 'relative' }}>
            <Card.Body>
              <h4 className="mb-4">
                <FaQuestionCircle className="me-2" style={{ color: '#667eea' }} />
                How to Use This Page
              </h4>
              <Row>
                <Col md={6}>
                  <div className="mb-3">
                    <h6 style={{ color: '#667eea' }}>Individual Analytics</h6>
                    <ol className="small" style={{ color: '#c0c0c8' }}>
                      <li>Select a person from the dropdown menu</li>
                      <li>View their attendance percentage in the circular chart</li>
                      <li>Check the bar graph for daily attendance history</li>
                      <li>Review complete attendance log below</li>
                    </ol>
                  </div>
                </Col>
                <Col md={6}>
                  <div className="mb-3">
                    <h6 style={{ color: '#38ef7d' }}>Daily Attendance Report</h6>
                    <ol className="small" style={{ color: '#c0c0c8' }}>
                      <li>Select a date to view attendance for that day</li>
                      <li>Click "Export" to download the CSV report</li>
                      <li>Click "Edit" on any record to change Present/Absent status</li>
                      <li>View Present/Absent summary at the bottom</li>
                    </ol>
                  </div>
                </Col>
              </Row>
            </Card.Body>
          </Card>
        </Col>
      </Row>
    </Container>
  );
};

export default Analytics;
