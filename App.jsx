import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { Container } from 'react-bootstrap';
import NavigationBar from './components/NavigationBar';
import Dashboard from './pages/Dashboard';
import StudentDetails from './pages/StudentDetails';
import TakeAttendance from './pages/TakeAttendance';
import Analytics from './pages/Analytics';
import PrivacySettings from './pages/PrivacySettings';
import EmailSettings from './pages/EmailSettings';
import 'bootstrap/dist/css/bootstrap.min.css';
import './App.css';

function App() {
  return (
    <Router>
      <div className="app-container">
        <NavigationBar />
        <Container fluid className="main-content p-4">
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/students" element={<StudentDetails />} />
            <Route path="/attendance" element={<TakeAttendance />} />
            <Route path="/analytics" element={<Analytics />} />
            <Route path="/privacy" element={<PrivacySettings />} />
            <Route path="/email" element={<EmailSettings />} />
          </Routes>
        </Container>
      </div>
    </Router>
  );
}

export default App;
