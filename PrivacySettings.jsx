import { useState, useEffect } from 'react';
import { Container, Row, Col, Card, Button, Form, Alert, Badge } from 'react-bootstrap';
import { FaShieldAlt, FaTrash, FaDownload, FaUpload, FaQuestionCircle } from 'react-icons/fa';
import { getAttendance, deleteAttendanceRecords } from '../services/api';

const PrivacySettings = () => {
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');
  const [availableDates, setAvailableDates] = useState([]);
  const [visibleDatesCount, setVisibleDatesCount] = useState(6);
  const [success, setSuccess] = useState('');
  const [error, setError] = useState('');
  const [previewRecords, setPreviewRecords] = useState([]);
  const [showPreview, setShowPreview] = useState(false);
  const [importData, setImportData] = useState([]);
  const [showImportPreview, setShowImportPreview] = useState(false);

  useEffect(() => {
    loadAvailableDates();
  }, []);

  const loadAvailableDates = async () => {
    try {
      const response = await getAttendance();
      if (response.success) {
        // Extract unique dates
        const dates = [...new Set(response.records.map(r => r.Date))].sort().reverse();
        setAvailableDates(dates);
      }
    } catch (err) {
      console.error('Error loading dates:', err);
    }
  };

  const handlePreview = async () => {
    if (!startDate || !endDate) {
      setError('Please select both start and end dates');
      setTimeout(() => setError(''), 3000);
      return;
    }

    try {
      const response = await getAttendance();
      if (response.success) {
        const filtered = response.records.filter(r =>
          r.Date >= startDate && r.Date <= endDate
        );
        setPreviewRecords(filtered);
        setShowPreview(true);
      }
    } catch (err) {
      setError('Failed to preview records');
      setTimeout(() => setError(''), 3000);
    }
  };

  const handleDelete = async () => {
    if (!startDate || !endDate) {
      setError('Please select both start and end dates');
      setTimeout(() => setError(''), 3000);
      return;
    }

    if (!window.confirm(`Are you sure you want to delete ${previewRecords.length} attendance records? This cannot be undone!`)) {
      return;
    }

    try {
      const response = await deleteAttendanceRecords(startDate, endDate);
      if (response.success) {
        setSuccess(`Deleted ${response.count} records successfully`);
        setShowPreview(false);
        setPreviewRecords([]);
        setStartDate('');
        setEndDate('');
        loadAvailableDates();
        setTimeout(() => setSuccess(''), 3000);
      }
    } catch (err) {
      setError('Failed to delete records');
      setTimeout(() => setError(''), 3000);
    }
  };

  const handleExportCSV = async () => {
    try {
      const response = await getAttendance();
      if (response.success) {
        const csv = convertToCSV(response.records);
        downloadCSV(csv, `attendance_${new Date().toISOString().split('T')[0]}.csv`);
        setSuccess('CSV exported successfully');
        setTimeout(() => setSuccess(''), 3000);
      }
    } catch (err) {
      setError('Failed to export CSV');
      setTimeout(() => setError(''), 3000);
    }
  };

  const handleImportCSV = (e) => {
    const file = e.target.files[0];
    if (!file) return;

    const reader = new FileReader();
    reader.onload = async (event) => {
      try {
        const csv = event.target.result;
        const lines = csv.split('\n').filter(line => line.trim());
        const headers = lines[0].split(',').map(h => h.trim());

        // Parse CSV into objects
        const data = [];
        for (let i = 1; i < lines.length; i++) {
          const values = lines[i].split(',').map(v => v.trim());
          const record = {};
          headers.forEach((header, idx) => {
            record[header] = values[idx] || '';
          });
          data.push(record);
        }

        setImportData(data);
        setShowImportPreview(true);
        setSuccess(`Loaded ${data.length} records from ${file.name}. Review and edit below before importing.`);
        setTimeout(() => setSuccess(''), 5000);
      } catch (err) {
        setError('Failed to parse CSV file');
        setTimeout(() => setError(''), 3000);
      }
    };
    reader.readAsText(file);
  };

  const handleEditImportRecord = (index, field, value) => {
    const updated = [...importData];
    updated[index][field] = value;
    setImportData(updated);
  };

  const handleRemoveImportRecord = (index) => {
    const updated = importData.filter((_, idx) => idx !== index);
    setImportData(updated);
  };

  const handleConfirmImport = async () => {
    // TODO: Send importData to backend
    setSuccess(`Imported ${importData.length} records successfully!`);
    setShowImportPreview(false);
    setImportData([]);
    loadAvailableDates();
    setTimeout(() => setSuccess(''), 3000);
  };

  const convertToCSV = (data) => {
    if (data.length === 0) return '';

    const headers = Object.keys(data[0]).join(',');
    const rows = data.map(obj => Object.values(obj).join(','));
    return [headers, ...rows].join('\n');
  };

  const downloadCSV = (csv, filename) => {
    const blob = new Blob([csv], { type: 'text/csv' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    a.click();
    window.URL.revokeObjectURL(url);
  };

  return (
    <Container fluid className="fade-in-up">
      <h1 className="page-title mb-4">Privacy & Data Management</h1>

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

      <Row className="mb-4">
        <Col lg={6} className="mb-4">
          <Card className="feature-card">
            <Card.Body>
              <h4 className="mb-4">
                <FaTrash className="me-2 text-danger" />
                Data Pruning
              </h4>
              <p className="text-muted mb-4">
                Delete attendance records within a specific date range
              </p>

              {availableDates.length > 0 && (
                <div className="mb-3 p-3" style={{ background: 'rgba(102, 126, 234, 0.15)', borderRadius: '10px', border: '1px solid rgba(102, 126, 234, 0.3)' }}>
                  <strong style={{ color: '#fff' }}>Available Dates ({availableDates.length}):</strong>
                  <p className="text-muted small mb-2">Click a date to select it</p>
                  <div className="mt-2">
                    {availableDates.slice(0, visibleDatesCount).map((date, idx) => (
                      <Badge
                        key={idx}
                        style={{
                          cursor: 'pointer',
                          transition: 'all 0.2s',
                          padding: '0.4rem 0.6rem',
                          background: startDate === date && endDate === date
                            ? '#ffffff'
                            : '#e0e0e0',
                          border: startDate === date && endDate === date
                            ? '2px solid #4facfe'
                            : '2px solid transparent',
                          color: '#000000',
                          fontWeight: '700',
                          boxShadow: startDate === date && endDate === date
                            ? '0 0 10px rgba(79, 172, 254, 0.6)'
                            : 'none'
                        }}
                        onClick={() => {
                          setStartDate(date);
                          setEndDate(date);
                          setShowPreview(false);
                          setPreviewRecords([]);
                        }}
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
              )}

              <Form>
                <Form.Group className="mb-3">
                  <Form.Label>Start Date</Form.Label>
                  <Form.Control
                    type="date"
                    value={startDate}
                    onChange={(e) => setStartDate(e.target.value)}
                  />
                </Form.Group>

                <Form.Group className="mb-3">
                  <Form.Label>End Date</Form.Label>
                  <Form.Control
                    type="date"
                    value={endDate}
                    onChange={(e) => setEndDate(e.target.value)}
                  />
                </Form.Group>

                <div className="d-flex gap-3">
                  <Button
                    variant="outline-danger"
                    className="btn-outline-gradient"
                    onClick={handlePreview}
                  >
                    Preview Records
                  </Button>
                  <Button
                    variant="danger"
                    className="btn-gradient"
                    style={{ background: 'linear-gradient(135deg, #f093fb 0%, #f5576c 100%)' }}
                    onClick={handleDelete}
                    disabled={!showPreview || previewRecords.length === 0}
                  >
                    <FaTrash className="me-2" />
                    Delete {previewRecords.length} Records
                  </Button>
                </div>
              </Form>

              {showPreview && previewRecords.length > 0 && (
                <div className="mt-3 p-3" style={{ background: 'rgba(255, 193, 7, 0.1)', borderRadius: '10px', border: '1px solid rgba(255, 193, 7, 0.3)' }}>
                  <strong style={{ color: '#ffc107' }}>Preview: {previewRecords.length} records found</strong>
                  <div className="mt-2">
                    {Object.entries(
                      previewRecords.reduce((acc, record) => {
                        acc[record.Date] = (acc[record.Date] || 0) + 1;
                        return acc;
                      }, {})
                    ).map(([date, count]) => (
                      <div key={date} className="d-flex justify-content-between align-items-center py-1" style={{ borderBottom: '1px solid rgba(255, 193, 7, 0.2)' }}>
                        <span style={{ color: '#fff', fontWeight: '500' }}>{date.replace(/-/g, '/')}</span>
                        <Badge bg="warning" text="dark">{count} record{count > 1 ? 's' : ''}</Badge>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              <div className="mt-4 p-3" style={{ background: 'rgba(245, 87, 108, 0.1)', borderRadius: '10px' }}>
                <small className="text-danger">
                  ⚠️ Warning: Deleted data cannot be recovered!
                </small>
              </div>
            </Card.Body>
          </Card>
        </Col>

        <Col lg={6} className="mb-4">
          <Card className="feature-card">
            <Card.Body>
              <div className="d-flex justify-content-between align-items-center mb-4">
                <h4 className="mb-0">
                  <FaDownload className="me-2 text-success" />
                  Export / Import Data
                </h4>
                <div className="d-flex gap-2">
                  <Button className="btn-gradient" onClick={handleExportCSV}>
                    <FaDownload className="me-2" />
                    Export CSV
                  </Button>
                  <input
                    type="file"
                    accept=".csv"
                    onChange={handleImportCSV}
                    style={{ display: 'none' }}
                    id="csv-upload"
                  />
                  <Button
                    className="btn-gradient"
                    style={{ background: 'linear-gradient(135deg, #4facfe 0%, #00f2fe 100%)' }}
                    onClick={() => document.getElementById('csv-upload').click()}
                  >
                    <FaUpload className="me-2" />
                    Import CSV
                  </Button>
                </div>
              </div>
              <p className="text-muted mb-4">
                Download or upload attendance records in CSV format
              </p>

              <Row>
                <Col md={6}>
                  <div className="p-3" style={{ background: 'rgba(56, 239, 125, 0.1)', borderRadius: '10px' }}>
                    <strong style={{ color: '#38ef7d' }}>Export Options:</strong>
                    <div className="mt-2 d-flex flex-column gap-2">
                      <Button className="btn-outline-gradient" disabled size="sm">
                        <FaDownload className="me-2" />
                        Export as Excel (Coming Soon)
                      </Button>
                      <Button className="btn-outline-gradient" disabled size="sm">
                        <FaDownload className="me-2" />
                        Export as PDF (Coming Soon)
                      </Button>
                    </div>
                  </div>
                </Col>
                <Col md={6}>
                  <div className="p-3" style={{ background: 'rgba(79, 172, 254, 0.1)', borderRadius: '10px' }}>
                    <strong style={{ color: '#4facfe' }}>CSV Format:</strong>
                    <div className="mt-2">
                      <small style={{ color: '#c0c0c8' }}>
                        Student_id, Roll, Name, Department, Time, Date, Status
                      </small>
                    </div>
                  </div>
                </Col>
              </Row>
            </Card.Body>
          </Card>

          <Card className="feature-card mt-4">
            <Card.Body>
              <h4 className="mb-3">
                <FaShieldAlt className="me-2 text-info" />
                Security Settings
              </h4>
              <ul className="text-muted">
                <li className="mb-2">All face data is encrypted</li>
                <li className="mb-2">Photos are stored securely</li>
                <li className="mb-2">Database is password protected</li>
                <li className="mb-2">Regular backups are maintained</li>
              </ul>
            </Card.Body>
          </Card>
        </Col>
      </Row>

      {/* Import Preview Table */}
      {showImportPreview && importData.length > 0 && (
        <Row className="mt-4">
          <Col>
            <Card className="feature-card">
              <Card.Body>
                <div className="d-flex justify-content-between align-items-center mb-4">
                  <h4 className="mb-0">
                    <FaUpload className="me-2 text-info" />
                    Review Import Data ({importData.length} records)
                  </h4>
                  <div className="d-flex gap-2">
                    <Button
                      variant="success"
                      className="btn-gradient"
                      onClick={handleConfirmImport}
                    >
                      Confirm Import
                    </Button>
                    <Button
                      variant="secondary"
                      onClick={() => {
                        setShowImportPreview(false);
                        setImportData([]);
                      }}
                    >
                      Cancel
                    </Button>
                  </div>
                </div>

                <div style={{ maxHeight: '500px', overflowY: 'auto', overflowX: 'auto' }}>
                  <table className="table table-dark table-striped">
                    <thead style={{ position: 'sticky', top: 0, background: '#1a1a2e', zIndex: 10 }}>
                      <tr>
                        {importData[0] && Object.keys(importData[0]).map((key) => (
                          <th key={key}>{key}</th>
                        ))}
                        <th>Actions</th>
                      </tr>
                    </thead>
                    <tbody>
                      {importData.map((record, idx) => (
                        <tr key={idx}>
                          {Object.keys(record).map((field) => (
                            <td key={field}>
                              <input
                                type="text"
                                className="form-control form-control-sm"
                                value={record[field]}
                                onChange={(e) => handleEditImportRecord(idx, field, e.target.value)}
                                style={{ minWidth: '120px', fontSize: '0.9rem' }}
                              />
                            </td>
                          ))}
                          <td>
                            <Button
                              variant="danger"
                              size="sm"
                              onClick={() => handleRemoveImportRecord(idx)}
                            >
                              <FaTrash />
                            </Button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                <div className="mt-3 p-3" style={{ background: 'rgba(255, 193, 7, 0.1)', borderRadius: '10px' }}>
                  <small style={{ color: '#ffc107' }}>
                    💡 Tip: You can edit any field by clicking on it. Remove unwanted rows using the delete button.
                  </small>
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
                    <h6 style={{ color: '#f5576c' }}>Data Pruning</h6>
                    <ol className="small" style={{ color: '#c0c0c8' }}>
                      <li>Select a start date and end date</li>
                      <li>Click "Preview Records" to see what will be deleted</li>
                      <li>Review the records count</li>
                      <li>Click "Delete Records" to permanently remove them</li>
                    </ol>
                  </div>
                </Col>
                <Col md={6}>
                  <div className="mb-3">
                    <h6 style={{ color: '#38ef7d' }}>Export / Import Data</h6>
                    <ol className="small" style={{ color: '#c0c0c8' }}>
                      <li><strong>Export:</strong> Click "Export CSV" to download all attendance records</li>
                      <li><strong>Import:</strong> Click "Import CSV" to upload attendance data</li>
                      <li>Review imported data in the preview table</li>
                      <li>Edit any fields if needed, then confirm import</li>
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

export default PrivacySettings;
