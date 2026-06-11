import { useState, useEffect } from 'react';
import { Container, Row, Col, Card, Button, Spinner } from 'react-bootstrap';
import { Link } from 'react-router-dom';
import {
  FaUserGraduate,
  FaCamera,
  FaChartLine,
  FaUsers,
  FaCheckCircle,
  FaArrowRight,
  FaQuestionCircle
} from 'react-icons/fa';
import './Dashboard.css';
import { getAnalyticsStats } from '../services/api';

const Dashboard = () => {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadStats();
  }, []);

  const loadStats = async () => {
    try {
      setLoading(true);
      const response = await getAnalyticsStats();
      if (response.success) {
        setStats(response.stats);
      }
    } catch (error) {
      console.error('Failed to load stats:', error);
    } finally {
      setLoading(false);
    }
  };

  const features = [
    {
      title: 'People Management',
      description: 'Add, edit, and manage employee records with face recognition data',
      icon: <FaUserGraduate />,
      link: '/students',
      gradient: 'gradient-bg'
    },
    {
      title: 'Take Attendance',
      description: 'Mark attendance using advanced face recognition technology',
      icon: <FaCamera />,
      link: '/attendance',
      gradient: 'gradient-success'
    },
    {
      title: 'View Analytics',
      description: 'Track attendance patterns and generate detailed reports',
      icon: <FaChartLine />,
      link: '/analytics',
      gradient: 'gradient-warning'
    }
  ];

  const statsDisplay = stats ? [
    {
      title: 'Total People',
      value: stats.totalStudents.toString(),
      icon: <FaUsers />,
      color: '#667eea'
    },
    {
      title: 'Present Today',
      value: stats.presentToday.toString(),
      icon: <FaCheckCircle />,
      color: '#38ef7d'
    },
    {
      title: 'Average Attendance',
      value: `${stats.averageAttendance}%`,
      icon: <FaChartLine />,
      color: '#f5576c'
    }
  ] : [];

  return (
    <Container className="dashboard-container fade-in-up">
      {/* Hero Section */}
      <div className="hero-section text-center mb-5">
        <h1 className="page-title mb-3">Face Recognition Attendance System</h1>
        <p className="lead text-muted">
          Streamline attendance tracking with AI-powered face recognition technology
        </p>
      </div>

      {/* Stats Cards */}
      <Row className="mb-5">
        {loading ? (
          <Col className="text-center py-5">
            <Spinner animation="border" variant="primary" />
            <p className="mt-3 text-muted">Loading statistics...</p>
          </Col>
        ) : (
          statsDisplay.map((stat, index) => (
            <Col md={4} key={index} className="mb-3">
              <div
                className="stats-card fade-in-up"
                style={{
                  borderLeftColor: stat.color,
                  animationDelay: `${index * 0.1}s`
                }}
              >
                <div className="d-flex justify-content-between align-items-center">
                  <div>
                    <p className="text-muted mb-1">{stat.title}</p>
                    <h2 className="mb-0" style={{ color: stat.color }}>
                      {stat.value}
                    </h2>
                  </div>
                  <div
                    className="stat-icon"
                    style={{
                      background: `${stat.color}20`,
                      color: stat.color
                    }}
                  >
                    {stat.icon}
                  </div>
                </div>
              </div>
            </Col>
          ))
        )}
      </Row>

      {/* Feature Cards */}
      <Row className="g-4">
        {features.map((feature, index) => (
          <Col md={4} key={index}>
            <Card
              className={`feature-card fade-in-up h-100`}
              style={{ animationDelay: `${index * 0.15}s` }}
            >
              <Card.Body className="d-flex flex-column">
                <div className={`icon-wrapper ${feature.gradient} mb-3`}>
                  {feature.icon}
                </div>
                <Card.Title className="mb-3">{feature.title}</Card.Title>
                <Card.Text className="text-muted mb-4 flex-grow-1">
                  {feature.description}
                </Card.Text>
                <Link to={feature.link} className="text-decoration-none">
                  <Button className="btn-gradient w-100">
                    Get Started
                    <FaArrowRight className="ms-2" />
                  </Button>
                </Link>
              </Card.Body>
            </Card>
          </Col>
        ))}
      </Row>

      {/* Quick Actions */}
      <div className="quick-actions-section mt-5">
        <h3 className="mb-4 text-center">Quick Actions</h3>
        <Row className="justify-content-center">
          <Col md={3} className="mb-3">
            <Link to="/students" className="text-decoration-none">
              <Button variant="outline-light" className="w-100 py-3 btn-outline-gradient">
                Add New Person
              </Button>
            </Link>
          </Col>
          <Col md={3} className="mb-3">
            <Link to="/attendance" className="text-decoration-none">
              <Button variant="outline-light" className="w-100 py-3 btn-outline-gradient">
                Mark Attendance
              </Button>
            </Link>
          </Col>
          <Col md={3} className="mb-3">
            <Link to="/analytics" className="text-decoration-none">
              <Button variant="outline-light" className="w-100 py-3 btn-outline-gradient">
                View Reports
              </Button>
            </Link>
          </Col>
        </Row>
      </div>

      {/* How to Use Section */}
      <Row style={{ position: 'relative', zIndex: 2, clear: 'both' }}>
        <Col xs={12}>
          <Card className="feature-card mt-5" style={{ position: 'relative' }}>
            <Card.Body>
              <h4 className="mb-4">
                <FaQuestionCircle className="me-2" style={{ color: '#667eea' }} />
                How to Use This System
              </h4>
              <Row>
                <Col md={3}>
                  <div className="mb-3">
                    <h6 style={{ color: '#667eea' }}>1. Add People</h6>
                    <p className="small" style={{ color: '#c0c0c8' }}>
                      Go to People Management to add new employees and capture their photos for face recognition training.
                    </p>
                  </div>
                </Col>
                <Col md={3}>
                  <div className="mb-3">
                    <h6 style={{ color: '#38ef7d' }}>2. Take Attendance</h6>
                    <p className="small" style={{ color: '#c0c0c8' }}>
                      Use the camera to automatically recognize people and mark their attendance with liveness verification.
                    </p>
                  </div>
                </Col>
                <Col md={3}>
                  <div className="mb-3">
                    <h6 style={{ color: '#f5576c' }}>3. View Analytics</h6>
                    <p className="small" style={{ color: '#c0c0c8' }}>
                      Check attendance reports, view individual statistics, and export data as needed.
                    </p>
                  </div>
                </Col>
                <Col md={3}>
                  <div className="mb-3">
                    <h6 style={{ color: '#4facfe' }}>4. Manage Data</h6>
                    <p className="small" style={{ color: '#c0c0c8' }}>
                      Use Privacy Settings to export, import, or delete attendance records as required.
                    </p>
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

export default Dashboard;
