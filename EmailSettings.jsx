import { useState, useEffect } from 'react';
import { Container, Row, Col, Card, Button, Form, Table, Spinner, Badge, Alert, Modal } from 'react-bootstrap';
import { FaEnvelope, FaPaperPlane, FaCog, FaUsers, FaEye, FaCheckCircle, FaTimesCircle, FaCalendarAlt, FaChartLine } from 'react-icons/fa';
import {
  getStudents,
  getEmailConfig,
  updateEmailConfig,
  sendTestEmail,
  sendAttendanceReport,
  sendAllAttendanceReports,
  previewAttendanceEmail
} from '../services/api';

const EmailSettings = () => {
  const [students, setStudents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  // Email config state
  const [emailConfig, setEmailConfig] = useState({
    smtp_server: '',
    smtp_port: 587,
    sender_email: '',
    sender_password: '',
    sender_name: ''
  });

  // Preview modal state
  const [showPreview, setShowPreview] = useState(false);
  const [previewData, setPreviewData] = useState(null);
  const [previewLoading, setPreviewLoading] = useState(false);

  // Test email state
  const [testEmail, setTestEmail] = useState('');
  const [testingSend, setTestingSend] = useState(false);

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      setLoading(true);
      const [studentsRes, configRes] = await Promise.all([
        getStudents(),
        getEmailConfig()
      ]);

      if (studentsRes.success) {
        setStudents(studentsRes.students || []);
      }

      if (configRes.success) {
        setEmailConfig(prev => ({
          ...prev,
          ...configRes.config
        }));
      }
    } catch (err) {
      console.error('Error loading data:', err);
      setError('Failed to load data');
    } finally {
      setLoading(false);
    }
  };

  const handleConfigSave = async () => {
    try {
      setSending(true);
      const response = await updateEmailConfig(emailConfig);
      if (response.success) {
        setSuccess('Email configuration saved successfully!');
        setTimeout(() => setSuccess(''), 3000);
      } else {
        setError(response.message || 'Failed to save configuration');
      }
    } catch (err) {
      setError('Failed to save email configuration');
    } finally {
      setSending(false);
    }
  };

  const handleTestEmail = async () => {
    if (!testEmail) {
      setError('Please enter a test email address');
      return;
    }

    try {
      setTestingSend(true);
      const response = await sendTestEmail(testEmail);
      if (response.success) {
        setSuccess(`Test email sent to ${testEmail}!`);
        setTimeout(() => setSuccess(''), 3000);
      } else {
        setError(response.message || 'Failed to send test email');
      }
    } catch (err) {
      setError('Failed to send test email: ' + err.message);
    } finally {
      setTestingSend(false);
    }
  };

  const handleSendToStudent = async (studentId, studentName) => {
    try {
      setSending(true);
      const response = await sendAttendanceReport(studentId);
      if (response.success) {
        setSuccess(`Attendance report sent to ${studentName}!`);
        setTimeout(() => setSuccess(''), 3000);
      } else {
        setError(response.message || 'Failed to send email');
      }
    } catch (err) {
      setError('Failed to send email: ' + err.message);
    } finally {
      setSending(false);
    }
  };

  const handleSendToAll = async () => {
    try {
      setSending(true);
      const response = await sendAllAttendanceReports();
      if (response.success) {
        setSuccess(`Reports sent: ${response.sent_count} successful, ${response.failed_count} failed`);
        setTimeout(() => setSuccess(''), 5000);
      } else {
        setError(response.message || 'Failed to send emails');
      }
    } catch (err) {
      setError('Failed to send emails: ' + err.message);
    } finally {
      setSending(false);
    }
  };

  const handlePreview = async (studentId) => {
    try {
      setPreviewLoading(true);
      setShowPreview(true);
      const response = await previewAttendanceEmail(studentId);
      if (response.success) {
        setPreviewData(response);
      } else {
        setError(response.message || 'Failed to load preview');
        setShowPreview(false);
      }
    } catch (err) {
      setError('Failed to load preview: ' + err.message);
      setShowPreview(false);
    } finally {
      setPreviewLoading(false);
    }
  };

  const studentsWithEmail = students.filter(s => s.Email);
  const studentsWithoutEmail = students.filter(s => !s.Email);

  return (
    <Container fluid className="fade-in-up">
      <h1 className="page-title mb-4">
        <FaEnvelope className="me-2" />
        Email Settings & Reports
      </h1>

      {error && (
        <Alert variant="danger" dismissible onClose={() => setError('')}>
          {error}
        </Alert>
      )}

      {success && (
        <Alert variant="success" dismissible onClose={() => setSuccess('')}>
          {success}
        </Alert>
      )}

      <Row>
        {/* Email Configuration */}
        <Col lg={6} className="mb-4">
          <Card className="feature-card h-100">
            <Card.Body>
              <h4 className="mb-4">
                <FaCog className="me-2" style={{ color: '#667eea' }} />
                SMTP Configuration
              </h4>

              <Form>
                <Form.Group className="mb-3">
                  <Form.Label>SMTP Server</Form.Label>
                  <Form.Control
                    type="text"
                    placeholder="smtp.gmail.com"
                    value={emailConfig.smtp_server}
                    onChange={(e) => setEmailConfig({ ...emailConfig, smtp_server: e.target.value })}
                  />
                </Form.Group>

                <Form.Group className="mb-3">
                  <Form.Label>SMTP Port</Form.Label>
                  <Form.Control
                    type="number"
                    placeholder="587"
                    value={emailConfig.smtp_port}
                    onChange={(e) => setEmailConfig({ ...emailConfig, smtp_port: parseInt(e.target.value) })}
                  />
                </Form.Group>

                <Form.Group className="mb-3">
                  <Form.Label>Sender Email</Form.Label>
                  <Form.Control
                    type="email"
                    placeholder="your_email@gmail.com"
                    value={emailConfig.sender_email}
                    onChange={(e) => setEmailConfig({ ...emailConfig, sender_email: e.target.value })}
                  />
                </Form.Group>

                <Form.Group className="mb-3">
                  <Form.Label>App Password</Form.Label>
                  <Form.Control
                    type="password"
                    placeholder="Enter app password"
                    value={emailConfig.sender_password}
                    onChange={(e) => setEmailConfig({ ...emailConfig, sender_password: e.target.value })}
                  />
                  <Form.Text className="text-muted">
                    For Gmail, use an App Password (not your regular password)
                  </Form.Text>
                </Form.Group>

                <Form.Group className="mb-3">
                  <Form.Label>Sender Name</Form.Label>
                  <Form.Control
                    type="text"
                    placeholder="Attendance System"
                    value={emailConfig.sender_name}
                    onChange={(e) => setEmailConfig({ ...emailConfig, sender_name: e.target.value })}
                  />
                </Form.Group>

                <Button
                  className="btn-gradient w-100"
                  onClick={handleConfigSave}
                  disabled={sending}
                >
                  {sending ? <Spinner size="sm" /> : 'Save Configuration'}
                </Button>
              </Form>

              <hr style={{ borderColor: 'rgba(255,255,255,0.2)', margin: '20px 0' }} />

              <h5 className="mb-3">Test Email</h5>
              <Row>
                <Col xs={8}>
                  <Form.Control
                    type="email"
                    placeholder="Enter test email address"
                    value={testEmail}
                    onChange={(e) => setTestEmail(e.target.value)}
                  />
                </Col>
                <Col xs={4}>
                  <Button
                    variant="outline-info"
                    className="w-100"
                    onClick={handleTestEmail}
                    disabled={testingSend}
                  >
                    {testingSend ? <Spinner size="sm" /> : 'Send Test'}
                  </Button>
                </Col>
              </Row>
            </Card.Body>
          </Card>
        </Col>

        {/* Auto Email Info */}
        <Col lg={6} className="mb-4">
          <Card className="feature-card h-100">
            <Card.Body>
              <h4 className="mb-4">
                <FaCalendarAlt className="me-2" style={{ color: '#38ef7d' }} />
                Automatic Monthly Reports
              </h4>

              <div className="p-4 mb-3" style={{
                background: 'rgba(56, 239, 125, 0.1)',
                borderRadius: '10px',
                border: '1px solid rgba(56, 239, 125, 0.3)'
              }}>
                <h5 style={{ color: '#38ef7d' }}>Schedule</h5>
                <p className="mb-0">
                  Automatic attendance reports are sent on the <strong>1st of every month at 9:00 AM</strong>
                </p>
              </div>

              <div className="p-4" style={{
                background: 'rgba(102, 126, 234, 0.1)',
                borderRadius: '10px',
                border: '1px solid rgba(102, 126, 234, 0.3)'
              }}>
                <h5 style={{ color: '#667eea' }}>Email Contains</h5>
                <ul className="mb-0">
                  <li>Current attendance percentage</li>
                  <li>Total days present and absent</li>
                  <li>Attendance status (Excellent / Good / Needs Improvement)</li>
                  <li>Personalized message based on attendance rate</li>
                </ul>
              </div>
            </Card.Body>
          </Card>
        </Col>
      </Row>

      {/* Send to All Button */}
      <Row className="mb-4">
        <Col>
          <Card className="feature-card">
            <Card.Body>
              <Row className="align-items-center">
                <Col md={8}>
                  <h5 className="mb-1">
                    <FaUsers className="me-2" style={{ color: '#667eea' }} />
                    Send Reports to All
                  </h5>
                  <p className="text-muted mb-0">
                    {studentsWithEmail.length} people have email addresses configured
                  </p>
                </Col>
                <Col md={4} className="text-end">
                  <Button
                    className="btn-gradient"
                    onClick={handleSendToAll}
                    disabled={sending || studentsWithEmail.length === 0}
                  >
                    {sending ? (
                      <>
                        <Spinner size="sm" className="me-2" />
                        Sending...
                      </>
                    ) : (
                      <>
                        <FaPaperPlane className="me-2" />
                        Send to All ({studentsWithEmail.length})
                      </>
                    )}
                  </Button>
                </Col>
              </Row>
            </Card.Body>
          </Card>
        </Col>
      </Row>

      {/* Students Table */}
      <Row>
        <Col>
          <Card className="feature-card">
            <Card.Body>
              <h4 className="mb-4">
                <FaChartLine className="me-2" style={{ color: '#667eea' }} />
                Email Status
              </h4>

              {loading ? (
                <div className="text-center py-5">
                  <Spinner animation="border" variant="primary" />
                  <p className="mt-3">Loading...</p>
                </div>
              ) : (
                <div className="table-responsive" style={{ borderRadius: '10px', overflow: 'hidden' }}>
                  <Table style={{ marginBottom: 0 }}>
                    <thead style={{ background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)' }}>
                      <tr>
                        <th style={{ color: '#fff', fontWeight: '600', padding: '15px' }}>Name</th>
                        <th style={{ color: '#fff', fontWeight: '600', padding: '15px' }}>ID</th>
                        <th style={{ color: '#fff', fontWeight: '600', padding: '15px' }}>Department</th>
                        <th style={{ color: '#fff', fontWeight: '600', padding: '15px' }}>Email</th>
                        <th style={{ color: '#fff', fontWeight: '600', padding: '15px' }}>Status</th>
                        <th style={{ color: '#fff', fontWeight: '600', padding: '15px', textAlign: 'center' }}>Actions</th>
                      </tr>
                    </thead>
                    <tbody>
                      {students.map((student, index) => (
                        <tr
                          key={student.Student_id}
                          style={{
                            background: index % 2 === 0 ? '#252550' : '#2a2a55',
                            borderBottom: '1px solid rgba(255,255,255,0.1)'
                          }}
                        >
                          <td style={{ color: '#fff', padding: '12px 15px' }}>{student.Name}</td>
                          <td style={{ color: '#fff', padding: '12px 15px' }}>{student.Roll}</td>
                          <td style={{ color: '#fff', padding: '12px 15px' }}>{student.Dep}</td>
                          <td style={{ color: '#fff', padding: '12px 15px' }}>
                            {student.Email || <span className="text-muted">Not set</span>}
                          </td>
                          <td style={{ padding: '12px 15px' }}>
                            {student.Email ? (
                              <Badge bg="success">
                                <FaCheckCircle className="me-1" />
                                Ready
                              </Badge>
                            ) : (
                              <Badge bg="danger">
                                <FaTimesCircle className="me-1" />
                                No Email
                              </Badge>
                            )}
                          </td>
                          <td style={{ padding: '12px 15px', textAlign: 'center' }}>
                            <Button
                              size="sm"
                              variant="outline-info"
                              className="me-2"
                              onClick={() => handlePreview(student.Student_id)}
                            >
                              <FaEye className="me-1" />
                              Preview
                            </Button>
                            <Button
                              size="sm"
                              variant="outline-success"
                              onClick={() => handleSendToStudent(student.Student_id, student.Name)}
                              disabled={!student.Email || sending}
                            >
                              <FaPaperPlane className="me-1" />
                              Send
                            </Button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </Table>
                </div>
              )}

              {studentsWithoutEmail.length > 0 && (
                <Alert variant="warning" className="mt-3">
                  <strong>{studentsWithoutEmail.length} employees</strong> do not have email addresses.
                  Add their emails in the People Management page to send them reports.
                </Alert>
              )}
            </Card.Body>
          </Card>
        </Col>
      </Row>

      {/* Preview Modal */}
      <Modal show={showPreview} onHide={() => setShowPreview(false)} size="lg">
        <Modal.Header closeButton style={{ background: '#1e1e3f', borderBottom: '1px solid rgba(255,255,255,0.1)' }}>
          <Modal.Title style={{ color: '#fff' }}>
            <FaEye className="me-2" />
            Email Preview
          </Modal.Title>
        </Modal.Header>
        <Modal.Body style={{ background: '#f4f4f4', padding: 0 }}>
          {previewLoading ? (
            <div className="text-center py-5">
              <Spinner animation="border" variant="primary" />
              <p className="mt-3">Loading preview...</p>
            </div>
          ) : previewData ? (
            <div>
              <div className="p-3" style={{ background: '#1e1e3f', color: '#fff' }}>
                <Row>
                  <Col md={4}>
                    <strong>Name:</strong> {previewData.student?.Name}
                  </Col>
                  <Col md={4}>
                    <strong>Attendance:</strong> {previewData.stats?.current_percentage}%
                  </Col>
                  <Col md={4}>
                    <strong>Status:</strong>{' '}
                    <Badge bg={previewData.stats?.current_percentage >= 75 ? 'success' : previewData.stats?.current_percentage >= 60 ? 'warning' : 'danger'}>
                      {previewData.stats?.current_percentage >= 90 ? 'Excellent' : previewData.stats?.current_percentage >= 75 ? 'Good' : previewData.stats?.current_percentage >= 60 ? 'Needs Improvement' : 'Low'}
                    </Badge>
                  </Col>
                </Row>
              </div>
              <iframe
                srcDoc={previewData.html_preview}
                style={{ width: '100%', height: '500px', border: 'none' }}
                title="Email Preview"
              />
            </div>
          ) : (
            <p className="text-center py-5">No preview available</p>
          )}
        </Modal.Body>
        <Modal.Footer style={{ background: '#1e1e3f', borderTop: '1px solid rgba(255,255,255,0.1)' }}>
          <Button variant="secondary" onClick={() => setShowPreview(false)}>
            Close
          </Button>
          {previewData?.student?.Email && (
            <Button
              variant="success"
              onClick={() => {
                handleSendToStudent(previewData.student.Student_id, previewData.student.Name);
                setShowPreview(false);
              }}
              disabled={sending}
            >
              <FaPaperPlane className="me-2" />
              Send Email
            </Button>
          )}
        </Modal.Footer>
      </Modal>
    </Container>
  );
};

export default EmailSettings;
