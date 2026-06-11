import { useState, useRef, useEffect } from 'react';
import { Container, Row, Col, Card, Button, Alert, Badge, Spinner, ProgressBar } from 'react-bootstrap';
import { FaCamera, FaVideo, FaCheckCircle, FaStop, FaUserTimes, FaClipboardCheck, FaSmile, FaShieldAlt, FaQuestionCircle, FaExclamationTriangle } from 'react-icons/fa';
import { recognizeFace, finalizeAttendance, verifyLiveness, getLivenessFeedback } from '../services/api';

const TakeAttendance = () => {
  const [stream, setStream] = useState(null);
  const [isRunning, setIsRunning] = useState(false);
  const [recognizedStudents, setRecognizedStudents] = useState([]);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [isProcessing, setIsProcessing] = useState(false);
  const [isFinalizing, setIsFinalizing] = useState(false);
  const [isFinalized, setIsFinalized] = useState(false);
  const [selectedDate, setSelectedDate] = useState(new Date().toISOString().split('T')[0]);
  const [selectedPurpose, setSelectedPurpose] = useState('');

  // Liveness detection states
  const [livenessMode, setLivenessMode] = useState(false);
  const [currentChallenge, setCurrentChallenge] = useState(null);
  const [pendingStudent, setPendingStudent] = useState(null);
  const [livenessProgress, setLivenessProgress] = useState(0);
  const [livenessStatus, setLivenessStatus] = useState('');
  const [livenessFeedback, setLivenessFeedback] = useState(null);

  // Photo/spoof detection states
  const [photoDetected, setPhotoDetected] = useState(false);
  const [spoofInfo, setSpoofInfo] = useState(null);
  const [spoofWarningTimeout, setSpoofWarningTimeout] = useState(null);

  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const recognitionIntervalRef = useRef(null);
  const livenessIntervalRef = useRef(null);
  const isProcessingRef = useRef(false);  // Synchronous processing flag
  const livenessModeRef = useRef(false);  // Synchronous liveness mode flag
  const performFaceRecognitionRef = useRef(null);  // Always-current function ref

  useEffect(() => {
    return () => {
      stopCamera();
    };
  }, []);

  const startCamera = async () => {
    if (!selectedPurpose.trim()) {
      setError('Please enter a purpose (e.g. subject name) before starting the camera.');
      return;
    }
    try {
      setError('');
      setSuccess('');
      console.log('Requesting camera access...');

      const mediaStream = await navigator.mediaDevices.getUserMedia({
        video: true
      });

      console.log('Camera stream obtained:', mediaStream);
      setStream(mediaStream);
      setIsRunning(true);

      setTimeout(() => {
        if (videoRef.current) {
          const video = videoRef.current;
          video.srcObject = mediaStream;
          video.load();

          const tryPlay = async () => {
            try {
              await video.play();
              console.log('Video playing! Dimensions:', video.videoWidth, 'x', video.videoHeight);

              setTimeout(() => {
                recognitionIntervalRef.current = setInterval(() => {
                  performFaceRecognitionRef.current();
                }, 1000);
              }, 500);
            } catch (err) {
              console.error('Play error:', err);
            }
          };

          tryPlay();
          video.onloadedmetadata = () => tryPlay();
        }
      }, 100);

    } catch (err) {
      console.error('Camera error:', err);
      setError('Cannot access camera. Please grant permission and try again.');
    }
  };

  const stopCamera = () => {
    if (stream) {
      stream.getTracks().forEach(track => track.stop());
      setStream(null);
    }
    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }
    if (recognitionIntervalRef.current) {
      clearInterval(recognitionIntervalRef.current);
    }
    if (livenessIntervalRef.current) {
      clearInterval(livenessIntervalRef.current);
    }
    setIsRunning(false);
    isProcessingRef.current = false;
    livenessModeRef.current = false;
    setLivenessMode(false);
    setCurrentChallenge(null);
    setPendingStudent(null);
    setLivenessFeedback(null);
    processedStudentsRef.current.clear();
  };

  const processedStudentsRef = useRef(new Set());

  const captureFrame = () => {
    if (!videoRef.current || !canvasRef.current) return null;

    const video = videoRef.current;
    const canvas = canvasRef.current;
    const context = canvas.getContext('2d');

    if (video.videoWidth === 0 || video.videoHeight === 0) return null;

    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    context.drawImage(video, 0, 0, canvas.width, canvas.height);

    return canvas.toDataURL('image/jpeg', 0.9);
  };

  const startLivenessChallenge = async (student) => {
    try {
      // Set liveness mode immediately (synchronous)
      livenessModeRef.current = true;

      // Generate challenge locally for instant response
      const challenges = ['smile', 'turn_left', 'turn_right'];
      const randomChallenge = challenges[Math.floor(Math.random() * challenges.length)];

      const instructionMap = {
        'smile': 'Please smile',
        'turn_left': 'Please turn your head left',
        'turn_right': 'Please turn your head right'
      };

      const challengeResponse = {
        success: true,
        challenge: randomChallenge,
        instruction: instructionMap[randomChallenge]
      };

      setPendingStudent(student);
      setCurrentChallenge(challengeResponse);
      setLivenessMode(true);
      setLivenessProgress(0);
      setLivenessStatus('Get ready...');

      // Stop normal recognition
      if (recognitionIntervalRef.current) {
        clearInterval(recognitionIntervalRef.current);
      }

      // Start capturing frames for liveness check
      let capturedImages = [];
      let progress = 0;
      let initialPosition = null;

      livenessIntervalRef.current = setInterval(async () => {
        const frame = captureFrame();
        if (frame) {
          capturedImages.push(frame);
          progress += 20;
          setLivenessProgress(Math.min(progress, 100));

          // Get real-time feedback from backend
          try {
            const feedback = await getLivenessFeedback(
              challengeResponse.challenge,
              frame,
              initialPosition
            );
            if (feedback.success) {
              setLivenessFeedback(feedback);
              setLivenessStatus(feedback.feedback);
              // Store initial position for turn challenges
              if (initialPosition === null && feedback.position != null) {
                initialPosition = feedback.position;
              }
            }
          } catch (e) {
            // Don't block capture on feedback errors
            setLivenessStatus(`Capturing... ${Math.min(progress, 100)}%`);
          }
        }

        // After 5 captures (5 seconds), verify liveness
        if (capturedImages.length >= 5) {
          clearInterval(livenessIntervalRef.current);
          verifyLivenessChallenge(capturedImages, challengeResponse.challenge, student);
        }
      }, 1000);
    } catch (err) {
      console.error('Failed to start liveness challenge:', err);
      setError('Failed to start liveness check');
      setLivenessMode(false);
    }
  };

  const verifyLivenessChallenge = async (images, challenge, student) => {
    try {
      setLivenessStatus('Verifying...');

      const response = await verifyLiveness(challenge, images);

      if (response.success && response.verified) {
        setLivenessStatus('✓ Liveness verified!');

        // Add student to verified list (DON'T save to DB yet - wait for Finalize)
        setRecognizedStudents(prev => [...prev, {
          ...student,
          markedAt: new Date().toLocaleTimeString(),
          status: 'verified',
          livenessVerified: true
        }]);
        setSuccess(`✓ ${student.Name} - Liveness verified! (Will be saved on Finalize)`);
        setTimeout(() => setSuccess(''), 3000);

        // Reset and restart recognition
        setTimeout(() => {
          livenessModeRef.current = false;
          setLivenessMode(false);
          setCurrentChallenge(null);
          setPendingStudent(null);
          setLivenessProgress(0);
          setLivenessStatus('');
          setLivenessFeedback(null);

          recognitionIntervalRef.current = setInterval(() => {
            performFaceRecognitionRef.current();
          }, 1000);
        }, 2000);
      } else {
        // Liveness check failed - add to list as failed (DON'T save to DB yet)
        setLivenessStatus('');
        setLivenessFeedback(null);
        setError(`❌ ${response.message} - Will be marked as ABSENT on Finalize`);

        setRecognizedStudents(prev => [...prev, {
          ...student,
          markedAt: new Date().toLocaleTimeString(),
          status: 'failed_verification',
          livenessVerified: false
        }]);

        // Reset and restart recognition
        setTimeout(() => {
          livenessModeRef.current = false;
          setLivenessMode(false);
          setCurrentChallenge(null);
          setPendingStudent(null);
          setLivenessProgress(0);
          setLivenessStatus('');
          setLivenessFeedback(null);
          setError('');

          recognitionIntervalRef.current = setInterval(() => {
            performFaceRecognitionRef.current();
          }, 1000);
        }, 3000);
      }

    } catch (err) {
      console.error('Liveness verification error:', err);
      // Keep student in processed set to prevent re-recognition even on error
      setError('Liveness verification failed. Please try again.');
      livenessModeRef.current = false;
      setLivenessMode(false);

      // Restart normal recognition
      recognitionIntervalRef.current = setInterval(() => {
        performFaceRecognition();
      }, 1000);
    }
  };

  const performFaceRecognition = async () => {
    // Use refs for synchronous checking to prevent race conditions
    if (!videoRef.current || !canvasRef.current || isProcessingRef.current || livenessModeRef.current) return;

    try {
      isProcessingRef.current = true;  // Set synchronously
      setIsProcessing(true);

      const imageBase64 = captureFrame();
      if (!imageBase64) {
        isProcessingRef.current = false;
        setIsProcessing(false);
        return;
      }

      const response = await recognizeFace(imageBase64, selectedDate, selectedPurpose);

      // Always update spoof info for debug display
      if (response.spoofInfo) {
        setSpoofInfo(response.spoofInfo);
      }

      // Check for photo/spoof detection
      if (response.photoDetected) {
        console.log('[SPOOF] Photo detected!', response.spoofInfo);
        setPhotoDetected(true);
        setError('PHOTO DETECTED! Please use your real face, not a photo or screen.');

        // Clear the warning after 3 seconds
        if (spoofWarningTimeout) {
          clearTimeout(spoofWarningTimeout);
        }
        const timeout = setTimeout(() => {
          setPhotoDetected(false);
        }, 3000);
        setSpoofWarningTimeout(timeout);

        isProcessingRef.current = false;
        setIsProcessing(false);
        return;
      }

      // Clear photo detection if it was previously set
      if (photoDetected && !response.photoDetected) {
        setPhotoDetected(false);
      }

      // Check for already-marked students first (before processing new students)
      if (response.success && response.alreadyMarkedStudents && response.alreadyMarkedStudents.length > 0) {
        const alreadyMarkedStud = response.alreadyMarkedStudents[0];

        // Check if already processed/shown in this session
        if (!processedStudentsRef.current.has(alreadyMarkedStud.Student_id)) {
          processedStudentsRef.current.add(alreadyMarkedStud.Student_id);

          // Show simple error message
          setError(`Attendance already taken for ${alreadyMarkedStud.Name} on ${selectedDate}`);
          setTimeout(() => setError(''), 3000);
        }

        isProcessingRef.current = false;
        setIsProcessing(false);
        return;
      }

      if (response.success && response.students && response.students.length > 0) {
        // Find first student not already processed (use ref only - avoids stale closure issues)
        const student = response.students.find(
          s => !processedStudentsRef.current.has(s.Student_id)
        );

        if (!student) {
          // All detected students already processed
          isProcessingRef.current = false;
          setIsProcessing(false);
          return;
        }

        processedStudentsRef.current.add(student.Student_id);

        // Start liveness challenge instead of marking attendance directly
        setSuccess(`Face recognized: ${student.Name}. Starting liveness check...`);
        startLivenessChallenge(student);
      }
    } catch (err) {
      console.error('Recognition error:', err);
    } finally {
      isProcessingRef.current = false;
      setIsProcessing(false);
    }
  };

  // Always keep the ref pointing to the latest version of the function
  performFaceRecognitionRef.current = performFaceRecognition;

  const clearRecognized = () => {
    setRecognizedStudents([]);
    processedStudentsRef.current.clear();
    setSuccess('');
    setError('');
    setIsFinalized(false);
  };

  const retryStudent = (studentId) => {
    // Remove student from recognized list
    setRecognizedStudents(prev => prev.filter(s => s.Student_id !== studentId));
    // Remove from processed set to allow re-recognition
    processedStudentsRef.current.delete(studentId);
    setSuccess('Person removed. You can now retry recognition.');
    setTimeout(() => setSuccess(''), 2000);
  };

  const handleFinalizeAttendance = async () => {
    try {
      setIsFinalizing(true);
      setError('');

      if (isRunning) {
        stopCamera();
      }

      // Only include students who passed liveness verification as Present
      const presentIds = recognizedStudents
        .filter(s => s.livenessVerified === true)
        .map(s => s.Student_id);

      const presentCount = presentIds.length;
      const failedCount = recognizedStudents.filter(s => s.livenessVerified === false).length;

      console.log('[Finalize] Recognized students:', recognizedStudents);
      console.log('[Finalize] Present IDs being sent:', presentIds);
      console.log('[Finalize] Date:', selectedDate, 'Subject:', selectedPurpose);

      const response = await finalizeAttendance(selectedDate, presentIds, selectedPurpose);

      if (response.success) {
        setSuccess(`Attendance finalized! ${presentCount} Present, ${response.absentCount} Absent (including ${failedCount} failed liveness).`);
        setIsFinalized(true);
      } else {
        setError(response.message || 'Failed to finalize attendance');
      }
    } catch (err) {
      console.error('Finalize error:', err);
      setError('Failed to finalize attendance: ' + err.message);
    } finally {
      setIsFinalizing(false);
    }
  };

  return (
    <Container fluid className="fade-in-up">
      <h1 className="page-title mb-4">Take Attendance</h1>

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

      {/* Date & Subject Selector */}
      <Card className="feature-card mb-4">
        <Card.Body>
          <Row className="align-items-center">
            <Col md={3}>
              <h5 style={{ color: '#fff' }}>Select Date & Purpose</h5>
              <p className="text-muted small mb-0">Choose attendance date and purpose</p>
            </Col>
            <Col md={4}>
              <label className="form-label text-muted small mb-1">Date</label>
              <input
                type="date"
                className="form-control"
                value={selectedDate}
                onChange={(e) => setSelectedDate(e.target.value)}
                style={{ fontSize: '1.1rem', padding: '12px' }}
              />
            </Col>
            <Col md={5}>
              <label className="form-label text-muted small mb-1">
                Purpose <span style={{ color: '#f5576c' }}>*</span>
              </label>
              <input
                type="text"
                className="form-control"
                placeholder="e.g. Math Class, Morning Meeting, Training..."
                value={selectedPurpose}
                onChange={(e) => setSelectedPurpose(e.target.value)}
                style={{
                  fontSize: '1.1rem',
                  padding: '12px',
                  borderColor: !selectedPurpose.trim() ? '#f5576c' : undefined
                }}
              />
              {!selectedPurpose.trim() && (
                <div style={{ color: '#f5576c', fontSize: '0.8rem', marginTop: '4px' }}>
                  Required before starting camera
                </div>
              )}
            </Col>
          </Row>
        </Card.Body>
      </Card>

      <Row>
        <Col lg={8} className="mb-4">
          <Card className="feature-card">
            <Card.Body>
              <div className="d-flex justify-content-between align-items-center mb-4">
                <h4 className="mb-0">
                  <FaCamera className="me-2" />
                  Camera Feed
                </h4>
                <div className="d-flex gap-2">
                  {photoDetected && (
                    <Badge bg="danger" className="d-flex align-items-center" style={{ animation: 'blink 0.5s infinite' }}>
                      <FaExclamationTriangle className="me-1" />
                      PHOTO DETECTED
                    </Badge>
                  )}
                  {livenessMode && (
                    <Badge bg="warning" className="d-flex align-items-center">
                      <FaShieldAlt className="me-1" />
                      Liveness Check
                    </Badge>
                  )}
                  {isRunning && !photoDetected && (
                    <Badge bg="success" className="d-flex align-items-center">
                      <span className="blink-dot me-2"></span>
                      Live
                    </Badge>
                  )}
                </div>
              </div>

              <div
                className="camera-container"
                style={{
                  height: '500px',
                  borderRadius: '15px',
                  overflow: 'hidden',
                  background: '#000',
                  position: 'relative'
                }}
              >
                {!isRunning ? (
                  <div
                    className="d-flex align-items-center justify-content-center h-100"
                    style={{
                      background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)'
                    }}
                  >
                    <div className="text-center">
                      <FaVideo size={80} className="mb-3" />
                      <h3>Click "Start Camera" to begin</h3>
                      <p className="text-muted">Face recognition with liveness detection</p>
                    </div>
                  </div>
                ) : (
                  <>
                    <video
                      ref={videoRef}
                      autoPlay
                      playsInline
                      muted
                      style={{
                        width: '100%',
                        height: '100%',
                        objectFit: 'cover',
                        transform: 'scaleX(-1)'
                      }}
                    />

                    {/* Liveness Challenge Overlay */}
                    {livenessMode && currentChallenge && (
                      <div
                        style={{
                          position: 'absolute',
                          top: 0,
                          left: 0,
                          right: 0,
                          bottom: 0,
                          background: 'rgba(0,0,0,0.7)',
                          display: 'flex',
                          flexDirection: 'column',
                          alignItems: 'center',
                          justifyContent: 'center',
                          padding: '20px'
                        }}
                      >
                        <div
                          style={{
                            background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
                            padding: '30px 50px',
                            borderRadius: '20px',
                            textAlign: 'center',
                            maxWidth: '400px'
                          }}
                        >
                          <div style={{ fontSize: '60px', marginBottom: '15px' }}>
                            {currentChallenge.challenge === 'smile' ? <FaSmile /> :
                             currentChallenge.challenge === 'turn_left' ? '←' :
                             currentChallenge.challenge === 'turn_right' ? '→' : <FaSmile />}
                          </div>
                          <h3 style={{ color: '#fff', marginBottom: '10px' }}>
                            Liveness Check
                          </h3>
                          <p style={{
                            color: livenessFeedback?.quality === 'good' ? '#38ef7d' :
                                   livenessFeedback?.quality === 'partial' ? '#ffc107' : '#e0e0e0',
                            fontSize: '1.2rem',
                            marginBottom: '20px',
                            transition: 'color 0.3s ease'
                          }}>
                            {livenessStatus || currentChallenge.instruction}
                          </p>
                          <ProgressBar
                            now={livenessProgress}
                            animated
                            striped
                            variant="success"
                            style={{ height: '10px', marginBottom: '10px' }}
                          />
                          <p style={{ color: '#c0c0c0' }}>{livenessProgress}% complete</p>
                          {pendingStudent && (
                            <p style={{ color: '#38ef7d', marginTop: '10px' }}>
                              Verifying: {pendingStudent.Name}
                            </p>
                          )}
                        </div>
                      </div>
                    )}

                    {/* Photo/Spoof Detection Warning Overlay */}
                    {photoDetected && (
                      <div
                        style={{
                          position: 'absolute',
                          top: 0,
                          left: 0,
                          right: 0,
                          bottom: 0,
                          background: 'rgba(220, 53, 69, 0.85)',
                          display: 'flex',
                          flexDirection: 'column',
                          alignItems: 'center',
                          justifyContent: 'center',
                          padding: '20px',
                          animation: 'pulseWarning 0.5s ease-in-out'
                        }}
                      >
                        <div
                          style={{
                            background: 'rgba(0, 0, 0, 0.8)',
                            padding: '40px 60px',
                            borderRadius: '20px',
                            textAlign: 'center',
                            border: '3px solid #ff4444',
                            maxWidth: '450px'
                          }}
                        >
                          <FaExclamationTriangle
                            style={{
                              fontSize: '80px',
                              color: '#ff4444',
                              marginBottom: '20px',
                              animation: 'shake 0.5s ease-in-out'
                            }}
                          />
                          <h2 style={{ color: '#ff4444', marginBottom: '15px', fontWeight: 'bold' }}>
                            PHOTO DETECTED!
                          </h2>
                          <p style={{ color: '#fff', fontSize: '1.1rem', marginBottom: '15px' }}>
                            Spoof attempt blocked
                          </p>
                          {spoofInfo && (
                            <div
                              style={{
                                background: 'rgba(255, 68, 68, 0.2)',
                                padding: '10px 15px',
                                borderRadius: '10px',
                                marginBottom: '15px'
                              }}
                            >
                              <p style={{ color: '#ffaaaa', fontSize: '0.9rem', margin: 0 }}>
                                {spoofInfo.reason}
                              </p>
                              <p style={{ color: '#ff8888', fontSize: '0.8rem', margin: '5px 0 0 0' }}>
                                Spoof Score: {spoofInfo.score}/100
                              </p>
                            </div>
                          )}
                          <p style={{ color: '#ccc', fontSize: '0.95rem' }}>
                            Please use your real face, not a photo or screen
                          </p>
                        </div>
                      </div>
                    )}

                    {isProcessing && !livenessMode && !photoDetected && (
                      <div
                        style={{
                          position: 'absolute',
                          top: '20px',
                          right: '20px',
                          background: 'rgba(0,0,0,0.7)',
                          padding: '10px 20px',
                          borderRadius: '10px'
                        }}
                      >
                        <Spinner animation="border" size="sm" className="me-2" />
                        Recognizing...
                      </div>
                    )}

                    {/* Spoof Detection Debug Panel - Always visible when camera is running */}
                    {!photoDetected && !livenessMode && spoofInfo && (
                      <div
                        style={{
                          position: 'absolute',
                          bottom: '20px',
                          left: '20px',
                          background: 'rgba(0,0,0,0.85)',
                          padding: '15px',
                          borderRadius: '10px',
                          maxWidth: '300px',
                          border: `2px solid ${spoofInfo.score >= 35 ? '#ff4444' : spoofInfo.score >= 20 ? '#ffc107' : '#38ef7d'}`
                        }}
                      >
                        <div style={{
                          display: 'flex',
                          alignItems: 'center',
                          marginBottom: '10px',
                          borderBottom: '1px solid rgba(255,255,255,0.2)',
                          paddingBottom: '8px'
                        }}>
                          <FaShieldAlt style={{ marginRight: '8px', color: '#667eea' }} />
                          <span style={{ fontWeight: 'bold', color: '#fff' }}>Spoof Detection</span>
                        </div>

                        {/* Score Bar */}
                        <div style={{ marginBottom: '10px' }}>
                          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '5px' }}>
                            <span style={{ color: '#aaa', fontSize: '0.85rem' }}>Score:</span>
                            <span style={{
                              color: spoofInfo.score >= 35 ? '#ff4444' : spoofInfo.score >= 20 ? '#ffc107' : '#38ef7d',
                              fontWeight: 'bold'
                            }}>
                              {spoofInfo.score}/100 {spoofInfo.score >= 35 ? '(SPOOF!)' : spoofInfo.score >= 20 ? '(Warning)' : '(OK)'}
                            </span>
                          </div>
                          <div style={{
                            width: '100%',
                            height: '8px',
                            background: 'rgba(255,255,255,0.1)',
                            borderRadius: '4px',
                            overflow: 'hidden'
                          }}>
                            <div style={{
                              width: `${Math.min(spoofInfo.score, 100)}%`,
                              height: '100%',
                              background: spoofInfo.score >= 35 ? '#ff4444' : spoofInfo.score >= 20 ? '#ffc107' : '#38ef7d',
                              transition: 'width 0.3s ease'
                            }} />
                          </div>
                        </div>

                        {/* Reason */}
                        <div style={{ fontSize: '0.8rem', color: '#ccc' }}>
                          <strong style={{ color: '#aaa' }}>Analysis:</strong>
                          <div style={{
                            marginTop: '5px',
                            padding: '8px',
                            background: 'rgba(255,255,255,0.05)',
                            borderRadius: '5px',
                            maxHeight: '80px',
                            overflowY: 'auto'
                          }}>
                            {spoofInfo.reason || 'Analyzing...'}
                          </div>
                        </div>
                      </div>
                    )}
                  </>
                )}
                <canvas ref={canvasRef} style={{ display: 'none' }} />
              </div>

              <div className="mt-4 d-flex gap-3 flex-wrap">
                {!isRunning ? (
                  <Button
                    className="btn-gradient"
                    onClick={startCamera}
                    disabled={isFinalized || !selectedPurpose.trim()}
                    title={!selectedPurpose.trim() ? 'Enter a purpose first' : ''}
                  >
                    <FaCamera className="me-2" />
                    Start Camera
                  </Button>
                ) : (
                  <Button className="btn-outline-gradient" onClick={stopCamera}>
                    <FaStop className="me-2" />
                    Stop Camera
                  </Button>
                )}

                <Button
                  variant="danger"
                  onClick={handleFinalizeAttendance}
                  disabled={isFinalizing || isFinalized}
                  style={{
                    background: isFinalized ? '#28a745' : 'linear-gradient(135deg, #f093fb 0%, #f5576c 100%)',
                    border: 'none'
                  }}
                >
                  {isFinalizing ? (
                    <>
                      <Spinner animation="border" size="sm" className="me-2" />
                      Finalizing...
                    </>
                  ) : isFinalized ? (
                    <>
                      <FaClipboardCheck className="me-2" />
                      Attendance Finalized
                    </>
                  ) : (
                    <>
                      <FaUserTimes className="me-2" />
                      Finalize & Mark Absent
                    </>
                  )}
                </Button>
              </div>
            </Card.Body>
          </Card>
        </Col>

        <Col lg={4} className="mb-4" style={{ position: 'relative', zIndex: 1, alignSelf: 'flex-start' }}>
          <Card className="feature-card mb-4" style={{ maxHeight: '450px', overflowY: 'auto' }}>
            <Card.Body>
              <div className="d-flex justify-content-between align-items-center mb-3">
                <h5 className="mb-0">
                  <FaCheckCircle className="me-2 text-success" />
                  Verified
                </h5>
                <div className="d-flex gap-2 align-items-center">
                  <Badge bg="primary">{recognizedStudents.length}</Badge>
                  {recognizedStudents.length > 0 && !isFinalized && (
                    <Button
                      variant="outline-danger"
                      size="sm"
                      onClick={clearRecognized}
                      title="Clear all recognized students"
                    >
                      Clear All
                    </Button>
                  )}
                </div>
              </div>

              <div className="recognized-list" style={{ maxHeight: '400px', overflowY: 'auto' }}>
                {recognizedStudents.length === 0 ? (
                  <div className="text-center text-muted py-4">
                    <p>No one verified yet</p>
                    <p className="small">Start the camera to begin</p>
                  </div>
                ) : (
                  recognizedStudents.map((student) => (
                    <div
                      key={student.Student_id}
                      className="p-3 mb-2"
                      style={{
                        background: student.status === 'failed_verification'
                          ? 'rgba(220, 53, 69, 0.25)'
                          : student.status === 'already_marked'
                          ? 'rgba(255, 193, 7, 0.25)'
                          : 'rgba(56, 239, 125, 0.25)',
                        borderRadius: '10px',
                        borderLeft: student.status === 'failed_verification'
                          ? '4px solid #dc3545'
                          : student.status === 'already_marked'
                          ? '4px solid #ffc107'
                          : '4px solid #38ef7d',
                        animation: 'slideInRight 0.3s ease'
                      }}
                    >
                      <div className="d-flex justify-content-between align-items-start">
                        <div>
                          <div className="d-flex align-items-center gap-2 mb-1">
                            <strong style={{ color: '#ffffff', fontSize: '1.1rem', fontWeight: '600' }}>{student.Name}</strong>
                            {student.status === 'failed_verification' ? (
                              <Badge bg="danger" style={{ fontSize: '0.75rem' }}>
                                {isFinalized ? 'Absent' : 'Failed (Absent)'}
                              </Badge>
                            ) : student.status === 'already_marked' ? (
                              <Badge bg={student.actualStatus === 'Present' ? 'success' : 'danger'} style={{ fontSize: '0.75rem' }}>
                                {student.actualStatus || 'Present'}
                              </Badge>
                            ) : (
                              <Badge bg="success" style={{ fontSize: '0.75rem' }}>
                                {isFinalized ? 'Present' : 'Verified ✓'}
                              </Badge>
                            )}
                          </div>
                          <div style={{ color: '#e0e0e0', fontWeight: '500' }} className="small">{student.Roll}</div>
                          <div style={{ color: '#e0e0e0', fontWeight: '500' }} className="small">{student.Dep}</div>
                        </div>
                        {student.livenessVerified && (
                          <Badge bg="info" style={{ fontSize: '0.7rem' }}>
                            <FaShieldAlt className="me-1" />
                            Verified
                          </Badge>
                        )}
                      </div>
                      {!isFinalized && (
                        <div className="mt-2">
                          <Button
                            variant="outline-warning"
                            size="sm"
                            onClick={() => retryStudent(student.Student_id)}
                            style={{ width: '100%', fontSize: '0.85rem' }}
                          >
                            🔄 Retry
                          </Button>
                        </div>
                      )}
                    </div>
                  ))
                )}
              </div>
            </Card.Body>
          </Card>

        </Col>
      </Row>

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
                    <h6 style={{ color: '#667eea' }}>1. Start Attendance</h6>
                    <ol className="small" style={{ color: '#c0c0c8' }}>
                      <li>Select the attendance date</li>
                      <li>Click "Start Camera" to begin</li>
                      <li>Allow camera permission if prompted</li>
                    </ol>
                  </div>
                </Col>
                <Col md={4}>
                  <div className="mb-3">
                    <h6 style={{ color: '#38ef7d' }}>2. Face Recognition</h6>
                    <ol className="small" style={{ color: '#c0c0c8' }}>
                      <li>Position your face in front of the camera</li>
                      <li>System will automatically recognize registered faces</li>
                      <li>Complete the liveness check (blink or smile)</li>
                    </ol>
                  </div>
                </Col>
                <Col md={4}>
                  <div className="mb-3">
                    <h6 style={{ color: '#f5576c' }}>3. Finalize</h6>
                    <ol className="small" style={{ color: '#c0c0c8' }}>
                      <li>Click "Finalize & Mark Absent" when done</li>
                      <li>All unrecognized people will be marked Absent</li>
                      <li>Review attendance in Analytics page</li>
                    </ol>
                  </div>
                </Col>
              </Row>
            </Card.Body>
          </Card>
        </Col>
      </Row>

      <style>{`
        .blink-dot {
          display: inline-block;
          width: 8px;
          height: 8px;
          background: #fff;
          border-radius: 50%;
          animation: blink 1s infinite;
        }

        @keyframes blink {
          0%, 100% { opacity: 1; }
          50% { opacity: 0.3; }
        }

        @keyframes slideInRight {
          from {
            transform: translateX(100%);
            opacity: 0;
          }
          to {
            transform: translateX(0);
            opacity: 1;
          }
        }

        @keyframes pulseWarning {
          0% { opacity: 0; transform: scale(0.9); }
          50% { opacity: 1; transform: scale(1.02); }
          100% { opacity: 1; transform: scale(1); }
        }

        @keyframes shake {
          0%, 100% { transform: translateX(0); }
          10%, 30%, 50%, 70%, 90% { transform: translateX(-5px); }
          20%, 40%, 60%, 80% { transform: translateX(5px); }
        }
      `}</style>
    </Container>
  );
};

export default TakeAttendance;

