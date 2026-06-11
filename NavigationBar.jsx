import { Navbar, Nav, Container } from 'react-bootstrap';
import { Link, useLocation } from 'react-router-dom';
import { FaUserGraduate, FaCamera, FaChartLine, FaShieldAlt, FaHome, FaEnvelope } from 'react-icons/fa';
import './NavigationBar.css';

const NavigationBar = () => {
  const location = useLocation();

  return (
    <Navbar expand="lg" className="navbar-custom" fixed="top">
      <Container fluid>
        <Navbar.Brand as={Link} to="/" className="brand-logo">
          <div className="logo-wrapper">
            <FaCamera className="logo-icon" />
            <span className="brand-text">FaceAttend</span>
          </div>
        </Navbar.Brand>

        <Navbar.Toggle aria-controls="basic-navbar-nav" className="custom-toggler" />

        <Navbar.Collapse id="basic-navbar-nav">
          <Nav className="ms-auto nav-links">
            <Nav.Link
              as={Link}
              to="/"
              className={`nav-item-custom ${location.pathname === '/' ? 'active' : ''}`}
            >
              <FaHome className="nav-icon" />
              <span>Dashboard</span>
            </Nav.Link>

            <Nav.Link
              as={Link}
              to="/students"
              className={`nav-item-custom ${location.pathname === '/students' ? 'active' : ''}`}
            >
              <FaUserGraduate className="nav-icon" />
              <span>People</span>
            </Nav.Link>

            <Nav.Link
              as={Link}
              to="/attendance"
              className={`nav-item-custom ${location.pathname === '/attendance' ? 'active' : ''}`}
            >
              <FaCamera className="nav-icon" />
              <span>Attendance</span>
            </Nav.Link>

            <Nav.Link
              as={Link}
              to="/analytics"
              className={`nav-item-custom ${location.pathname === '/analytics' ? 'active' : ''}`}
            >
              <FaChartLine className="nav-icon" />
              <span>Analytics</span>
            </Nav.Link>

            <Nav.Link
              as={Link}
              to="/privacy"
              className={`nav-item-custom ${location.pathname === '/privacy' ? 'active' : ''}`}
            >
              <FaShieldAlt className="nav-icon" />
              <span>Privacy</span>
            </Nav.Link>

            <Nav.Link
              as={Link}
              to="/email"
              className={`nav-item-custom ${location.pathname === '/email' ? 'active' : ''}`}
            >
              <FaEnvelope className="nav-icon" />
              <span>Email</span>
            </Nav.Link>
          </Nav>
        </Navbar.Collapse>
      </Container>
    </Navbar>
  );
};

export default NavigationBar;
