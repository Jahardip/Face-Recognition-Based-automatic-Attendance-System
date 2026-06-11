import { useState, useEffect } from 'react';
import { Container, Row, Col, Card, Form, Button, Table, Spinner, Alert, Modal } from 'react-bootstrap';
import { FaUserPlus, FaSave, FaCamera, FaEdit, FaTrash, FaQuestionCircle } from 'react-icons/fa';
import CameraCapture from '../components/CameraCapture';
import { addStudent, getStudents, updateStudent, deleteStudent } from '../services/api';

const StudentDetails = () => {
  const [formData, setFormData] = useState({
    name: '',
    rollNo: '',
    department: '',
    designation: '',
    phone: '',
    email: '',
    gender: '',
    dob: '',
  });

  const [showCamera, setShowCamera] = useState(false);
  const [savedStudent, setSavedStudent] = useState(null);
  const [students, setStudents] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(null);

  // Edit modal state
  const [showEditModal, setShowEditModal] = useState(false);
  const [editingStudent, setEditingStudent] = useState(null);
  const [editFormData, setEditFormData] = useState({});

  // Delete confirmation state
  const [showDeleteModal, setShowDeleteModal] = useState(false);
  const [deletingStudent, setDeletingStudent] = useState(null);

  // Retake photos state
  const [retakeStudent, setRetakeStudent] = useState(null);
  const [showRetakeCamera, setShowRetakeCamera] = useState(false);

  // Load students on component mount
  useEffect(() => {
    loadStudents();
  }, []);

  const loadStudents = async () => {
    try {
      setLoading(true);
      const response = await getStudents();
      if (response.success) {
        setStudents(response.students);
      }
    } catch (err) {
      setError('Failed to load records: ' + err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleChange = (e) => {
    setFormData({
      ...formData,
      [e.target.name]: e.target.value
    });
    // Clear messages on change
    setError(null);
    setSuccess(null);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();

    if (!formData.name || !formData.rollNo) {
      setError('Please fill in at least Name and ID');
      return;
    }

    try {
      setLoading(true);
      setError(null);
      setSuccess(null);

      // Add student to database
      const response = await addStudent(formData);

      if (response.success) {
        setSavedStudent({ ...formData, id: response.student_id });
        setSuccess(`Employee ${formData.name} saved successfully! Now click "Capture Photos" to train face recognition.`);

        // Reload students list
        await loadStudents();

        // Clear form
        setFormData({
          name: '',
          rollNo: '',
          department: '',
          designation: '',
          phone: '',
          email: '',
          gender: '',
          dob: '',
              });
      }
    } catch (err) {
      setError('Failed to save record: ' + err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleCapturePhotos = () => {
    if (!savedStudent) {
      setError('Please save the information first!');
      return;
    }
    setShowCamera(true);
  };

  const handlePhotosSaved = () => {
    // Clear saved student after photos are uploaded
    setSavedStudent(null);
    setSuccess('Photos uploaded and face recognition trained successfully!');
    loadStudents();
  };

  // Edit student handlers
  const handleEditClick = (student) => {
    setEditingStudent(student);
    setEditFormData({
      name: student.Name || '',
      rollNo: student.Roll || '',
      department: student.Dep || '',
      designation: student.Designation || '',
      phone: student.Phone || '',
      email: student.Email || '',
      gender: student.Gender || '',
      dob: student.Dob || '',
    });
    setShowEditModal(true);
  };

  const handleEditFormChange = (e) => {
    setEditFormData({
      ...editFormData,
      [e.target.name]: e.target.value
    });
  };

  const handleEditSubmit = async (e) => {
    e.preventDefault();

    try {
      setLoading(true);
      setError(null);

      const response = await updateStudent(editingStudent.Student_id, editFormData);

      if (response.success) {
        setSuccess('Employee updated successfully!');
        setShowEditModal(false);
        setEditingStudent(null);
        await loadStudents();
      }
    } catch (err) {
      setError('Failed to update record: ' + err.message);
    } finally {
      setLoading(false);
    }
  };

  // Delete student handlers
  const handleDeleteClick = (student) => {
    setDeletingStudent(student);
    setShowDeleteModal(true);
  };

  const handleDeleteConfirm = async () => {
    try {
      setLoading(true);
      setError(null);

      const response = await deleteStudent(deletingStudent.Student_id);

      if (response.success) {
        setSuccess('Employee deleted successfully!');
        setShowDeleteModal(false);
        setDeletingStudent(null);
        await loadStudents();
      }
    } catch (err) {
      setError('Failed to delete record: ' + err.message);
    } finally {
      setLoading(false);
    }
  };

  // Retake photos handler
  const handleRetakePhotos = (student) => {
    setRetakeStudent({
      name: student.Name,
      id: student.Student_id
    });
    setShowRetakeCamera(true);
  };

  const handleRetakePhotosSaved = () => {
    setShowRetakeCamera(false);
    setRetakeStudent(null);
    setSuccess('Photos updated and face recognition retrained successfully!');
    loadStudents();
  };

  return (
    <Container fluid className="fade-in-up">
      <h1 className="page-title mb-4">People Management</h1>

      <Row>
        <Col lg={6} className="mb-4">
          <Card className="feature-card">
            <Card.Body>
              <h4 className="mb-4">
                <FaUserPlus className="me-2" />
                Add New Person
              </h4>

              {error && (
                <Alert variant="danger" dismissible onClose={() => setError(null)}>
                  {error}
                </Alert>
              )}

              {success && (
                <Alert variant="success" dismissible onClose={() => setSuccess(null)}>
                  {success}
                </Alert>
              )}

              <Form onSubmit={handleSubmit}>
                <Row>
                  <Col md={6}>
                    <Form.Group className="mb-3">
                      <Form.Label>Full Name</Form.Label>
                      <Form.Control
                        type="text"
                        name="name"
                        value={formData.name}
                        onChange={handleChange}
                        placeholder="Enter full name"
                        required
                      />
                    </Form.Group>
                  </Col>
                  <Col md={6}>
                    <Form.Group className="mb-3">
                      <Form.Label>ID</Form.Label>
                      <Form.Control
                        type="text"
                        name="rollNo"
                        value={formData.rollNo}
                        onChange={handleChange}
                        placeholder="Enter employee ID"
                        required
                      />
                    </Form.Group>
                  </Col>
                </Row>

                <Row>
                  <Col md={6}>
                    <Form.Group className="mb-3">
                      <Form.Label>Group / Category</Form.Label>
                      <Form.Control
                        type="text"
                        name="department"
                        value={formData.department}
                        onChange={handleChange}
                        placeholder="e.g. Class 10A, Staff, Security..."
                      />
                    </Form.Group>
                  </Col>
                </Row>

                <Row>
                  <Col md={6}>
                    <Form.Group className="mb-3">
                      <Form.Label>Designation</Form.Label>
                      <Form.Control
                        type="text"
                        name="designation"
                        value={formData.designation}
                        onChange={handleChange}
                        placeholder="e.g. Software Engineer, QA Lead"
                        required
                      />
                    </Form.Group>
                  </Col>
                  <Col md={6}>
                    <Form.Group className="mb-3">
                      <Form.Label>Gender</Form.Label>
                      <Form.Select
                        name="gender"
                        value={formData.gender}
                        onChange={handleChange}
                        required
                      >
                        <option value="">Select Gender</option>
                        <option>Male</option>
                        <option>Female</option>
                        <option>Other</option>
                      </Form.Select>
                    </Form.Group>
                  </Col>
                </Row>

                <Row>
                  <Col md={6}>
                    <Form.Group className="mb-3">
                      <Form.Label>Phone Number</Form.Label>
                      <Form.Control
                        type="tel"
                        name="phone"
                        value={formData.phone}
                        onChange={handleChange}
                        placeholder="10-digit number"
                        required
                      />
                    </Form.Group>
                  </Col>
                  <Col md={6}>
                    <Form.Group className="mb-3">
                      <Form.Label>Email</Form.Label>
                      <Form.Control
                        type="email"
                        name="email"
                        value={formData.email}
                        onChange={handleChange}
                        placeholder="email@example.com"
                        required
                      />
                    </Form.Group>
                  </Col>
                </Row>

                <Row>
                  <Col md={6}>
                    <Form.Group className="mb-3">
                      <Form.Label>Date of Birth</Form.Label>
                      <Form.Control
                        type="date"
                        name="dob"
                        value={formData.dob}
                        onChange={handleChange}
                        required
                      />
                    </Form.Group>
                  </Col>
                </Row>

                <div className="d-flex gap-3">
                  <Button type="submit" className="btn-gradient" disabled={loading}>
                    {loading ? (
                      <>
                        <Spinner animation="border" size="sm" className="me-2" />
                        Saving...
                      </>
                    ) : (
                      <>
                        <FaSave className="me-2" />
                        Save
                      </>
                    )}
                  </Button>
                  <Button
                    className="btn-outline-gradient"
                    onClick={handleCapturePhotos}
                    type="button"
                    disabled={!savedStudent}
                  >
                    <FaCamera className="me-2" />
                    Capture Photos
                  </Button>
                </div>
              </Form>
            </Card.Body>
          </Card>
        </Col>

        <Col lg={6} className="mb-4">
          <Card className="feature-card">
            <Card.Body>
              <h4 className="mb-4">Recent Records</h4>
              {loading && students.length === 0 ? (
                <div className="text-center py-4">
                  <Spinner animation="border" variant="primary" />
                  <p className="mt-2">Loading...</p>
                </div>
              ) : (
                <Table responsive hover className="table table-dark">
                  <thead>
                    <tr>
                      <th>ID</th>
                      <th>Name</th>
                      <th>ID</th>
                      <th>Group / Category</th>
                      <th>Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {students.length === 0 ? (
                      <tr>
                        <td colSpan="5" className="text-center py-4">
                          No records found. Add your first person above!
                        </td>
                      </tr>
                    ) : (
                      students.map((student) => (
                        <tr key={student.Student_id}>
                          <td>{student.Student_id}</td>
                          <td>{student.Name}</td>
                          <td>{student.Roll}</td>
                          <td>{student.Dep}</td>
                          <td>
                            <Button
                              variant="outline-info"
                              size="sm"
                              className="me-2"
                              onClick={() => handleRetakePhotos(student)}
                              title="Retake Photos"
                            >
                              <FaCamera />
                            </Button>
                            <Button
                              variant="outline-primary"
                              size="sm"
                              className="me-2"
                              onClick={() => handleEditClick(student)}
                              title="Edit Person"
                            >
                              <FaEdit />
                            </Button>
                            <Button
                              variant="outline-danger"
                              size="sm"
                              onClick={() => handleDeleteClick(student)}
                              title="Delete Person"
                            >
                              <FaTrash />
                            </Button>
                          </td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </Table>
              )}
            </Card.Body>
          </Card>
        </Col>
      </Row>

      {/* Camera Capture Modal - For new students */}
      <CameraCapture
        show={showCamera}
        onHide={() => setShowCamera(false)}
        studentName={savedStudent?.name || 'Employee'}
        studentId={savedStudent?.id || 'ID'}
        onPhotosSaved={handlePhotosSaved}
      />

      {/* Camera Capture Modal - For retaking photos */}
      <CameraCapture
        show={showRetakeCamera}
        onHide={() => {
          setShowRetakeCamera(false);
          setRetakeStudent(null);
        }}
        studentName={retakeStudent?.name || 'Employee'}
        studentId={retakeStudent?.id || 'ID'}
        onPhotosSaved={handleRetakePhotosSaved}
      />

      {/* Edit Student Modal */}
      <Modal show={showEditModal} onHide={() => setShowEditModal(false)} size="lg">
        <Modal.Header closeButton>
          <Modal.Title>
            <FaEdit className="me-2" />
            Edit Person - {editingStudent?.Name}
          </Modal.Title>
        </Modal.Header>
        <Modal.Body>
          <Form onSubmit={handleEditSubmit}>
            <Row>
              <Col md={6}>
                <Form.Group className="mb-3">
                  <Form.Label>Full Name</Form.Label>
                  <Form.Control
                    type="text"
                    name="name"
                    value={editFormData.name || ''}
                    onChange={handleEditFormChange}
                    required
                  />
                </Form.Group>
              </Col>
              <Col md={6}>
                <Form.Group className="mb-3">
                  <Form.Label>ID</Form.Label>
                  <Form.Control
                    type="text"
                    name="rollNo"
                    value={editFormData.rollNo || ''}
                    onChange={handleEditFormChange}
                    required
                  />
                </Form.Group>
              </Col>
            </Row>

            <Row>
              <Col md={6}>
                <Form.Group className="mb-3">
                  <Form.Label>Group / Category</Form.Label>
                  <Form.Control
                    type="text"
                    name="department"
                    value={editFormData.department || ''}
                    onChange={handleEditFormChange}
                    placeholder="e.g. Class 10A, Staff, Security..."
                  />
                </Form.Group>
              </Col>
            </Row>

            <Row>
              <Col md={6}>
                <Form.Group className="mb-3">
                  <Form.Label>Designation</Form.Label>
                  <Form.Control
                    type="text"
                    name="designation"
                    value={editFormData.designation || ''}
                    onChange={handleEditFormChange}
                  />
                </Form.Group>
              </Col>
              <Col md={6}>
                <Form.Group className="mb-3">
                  <Form.Label>Phone</Form.Label>
                  <Form.Control
                    type="tel"
                    name="phone"
                    value={editFormData.phone || ''}
                    onChange={handleEditFormChange}
                  />
                </Form.Group>
              </Col>
            </Row>

            <Row>
              <Col md={6}>
                <Form.Group className="mb-3">
                  <Form.Label>Email</Form.Label>
                  <Form.Control
                    type="email"
                    name="email"
                    value={editFormData.email || ''}
                    onChange={handleEditFormChange}
                  />
                </Form.Group>
              </Col>
              <Col md={6}>
                <Form.Group className="mb-3">
                  <Form.Label>Gender</Form.Label>
                  <Form.Select
                    name="gender"
                    value={editFormData.gender || ''}
                    onChange={handleEditFormChange}
                    style={{ backgroundColor: '#252550', color: '#ffffff', border: '1px solid rgba(102, 126, 234, 0.3)' }}
                  >
                    <option value="" style={{ backgroundColor: '#1e1e3f', color: '#ffffff' }}>Select Gender</option>
                    <option value="Male" style={{ backgroundColor: '#1e1e3f', color: '#ffffff' }}>Male</option>
                    <option value="Female" style={{ backgroundColor: '#1e1e3f', color: '#ffffff' }}>Female</option>
                    <option value="Other" style={{ backgroundColor: '#1e1e3f', color: '#ffffff' }}>Other</option>
                  </Form.Select>
                </Form.Group>
              </Col>
            </Row>

            <Row>
              <Col md={6}>
                <Form.Group className="mb-3">
                  <Form.Label>Date of Birth</Form.Label>
                  <Form.Control
                    type="date"
                    name="dob"
                    value={editFormData.dob || ''}
                    onChange={handleEditFormChange}
                  />
                </Form.Group>
              </Col>
            </Row>

            <div className="d-flex justify-content-between">
              <Button
                variant="outline-info"
                onClick={() => {
                  setShowEditModal(false);
                  handleRetakePhotos(editingStudent);
                }}
              >
                <FaCamera className="me-2" />
                Retake Photos
              </Button>
              <div className="d-flex gap-3">
                <Button variant="secondary" onClick={() => setShowEditModal(false)}>
                  Cancel
                </Button>
                <Button type="submit" className="btn-gradient" disabled={loading}>
                  {loading ? (
                    <>
                      <Spinner animation="border" size="sm" className="me-2" />
                      Updating...
                    </>
                  ) : (
                    <>
                      <FaSave className="me-2" />
                      Update
                    </>
                  )}
                </Button>
              </div>
            </div>
          </Form>
        </Modal.Body>
      </Modal>

      {/* Delete Confirmation Modal */}
      <Modal show={showDeleteModal} onHide={() => setShowDeleteModal(false)}>
        <Modal.Header closeButton>
          <Modal.Title>
            <FaTrash className="me-2 text-danger" />
            Confirm Delete
          </Modal.Title>
        </Modal.Header>
        <Modal.Body>
          <Alert variant="warning">
            <strong>Warning!</strong> This action cannot be undone.
          </Alert>
          <p>Are you sure you want to delete this person?</p>
          {deletingStudent && (
            <div className="p-3" style={{ background: '#f8f9fa', borderRadius: '8px' }}>
              <strong>Name:</strong> {deletingStudent.Name}<br />
              <strong>ID:</strong> {deletingStudent.Roll}<br />
              <strong>Group / Category:</strong> {deletingStudent.Dep}
            </div>
          )}
          <p className="mt-3 text-muted small">
            This will also delete:
          </p>
          <ul className="text-muted small">
            <li>All attendance records for this person</li>
            <li>All captured photos for face recognition</li>
          </ul>
        </Modal.Body>
        <Modal.Footer>
          <Button variant="secondary" onClick={() => setShowDeleteModal(false)}>
            Cancel
          </Button>
          <Button variant="danger" onClick={handleDeleteConfirm} disabled={loading}>
            {loading ? (
              <>
                <Spinner animation="border" size="sm" className="me-2" />
                Deleting...
              </>
            ) : (
              <>
                <FaTrash className="me-2" />
                Delete Person
              </>
            )}
          </Button>
        </Modal.Footer>
      </Modal>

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
                <Col md={4}>
                  <div className="mb-3">
                    <h6 style={{ color: '#667eea' }}>Add New Person</h6>
                    <ol className="small" style={{ color: '#c0c0c8' }}>
                      <li>Fill in all details in the form</li>
                      <li>Click "Save" to save the record</li>
                      <li>Click "Capture Photos" to train face recognition</li>
                      <li>Take multiple photos from different angles</li>
                    </ol>
                  </div>
                </Col>
                <Col md={4}>
                  <div className="mb-3">
                    <h6 style={{ color: '#38ef7d' }}>Edit Person</h6>
                    <ol className="small" style={{ color: '#c0c0c8' }}>
                      <li>Find the person in the "Recent Records" table</li>
                      <li>Click the edit (pencil) icon</li>
                      <li>Modify the details in the modal</li>
                      <li>Click "Update" to save changes</li>
                    </ol>
                  </div>
                </Col>
                <Col md={4}>
                  <div className="mb-3">
                    <h6 style={{ color: '#f5576c' }}>Delete Person</h6>
                    <ol className="small" style={{ color: '#c0c0c8' }}>
                      <li>Find the person in the table</li>
                      <li>Click the delete (trash) icon</li>
                      <li>Confirm deletion in the popup</li>
                      <li>Note: This removes all associated data</li>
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

export default StudentDetails;
