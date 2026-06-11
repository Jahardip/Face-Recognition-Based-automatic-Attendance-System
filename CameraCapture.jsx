import { useState, useRef, useEffect } from 'react';
import { Modal, Button, Alert, Spinner } from 'react-bootstrap';
import { FaCamera, FaStop, FaCheck } from 'react-icons/fa';
import './CameraCapture.css';
import { uploadPhotos } from '../services/api';

const CameraCapture = ({ show, onHide, studentName, studentId, onPhotosSaved }) => {
  const [stream, setStream] = useState(null);
  const [capturedPhotos, setCapturedPhotos] = useState([]);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [isCapturing, setIsCapturing] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const videoRef = useRef(null);
  const canvasRef = useRef(null);

  // Start camera when modal opens
  useEffect(() => {
    if (show) {
      startCamera();
    } else {
      stopCamera();
    }

    return () => {
      stopCamera();
    };
  }, [show]);

  const startCamera = async () => {
    try {
      const mediaStream = await navigator.mediaDevices.getUserMedia({
        video: {
          width: { ideal: 1280 },
          height: { ideal: 720 },
          facingMode: 'user'
        }
      });

      setStream(mediaStream);
      if (videoRef.current) {
        videoRef.current.srcObject = mediaStream;
      }
      setError('');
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
  };

  const capturePhoto = () => {
    if (!videoRef.current || !canvasRef.current) return;

    const video = videoRef.current;
    const canvas = canvasRef.current;
    const context = canvas.getContext('2d');

    // Set canvas size to match video
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;

    // Flip horizontally to match the mirrored video display
    context.translate(canvas.width, 0);
    context.scale(-1, 1);

    // Draw current video frame to canvas (flipped)
    context.drawImage(video, 0, 0, canvas.width, canvas.height);

    // Reset transform for next capture
    context.setTransform(1, 0, 0, 1, 0, 0);

    // Convert to base64 for API upload
    const base64Image = canvas.toDataURL('image/jpeg', 0.95);

    // Also create blob URL for preview
    canvas.toBlob((blob) => {
      const photoUrl = URL.createObjectURL(blob);
      const photoData = {
        url: photoUrl,
        base64: base64Image,
        blob: blob,
        timestamp: new Date().toISOString(),
        index: capturedPhotos.length + 1
      };

      setCapturedPhotos(prev => [...prev, photoData]);
    }, 'image/jpeg', 0.95);
  };

  const startAutoCaptureMultiple = () => {
    setIsCapturing(true);
    let count = 0;
    const targetCount = 50;

    const interval = setInterval(() => {
      if (count >= targetCount) {
        clearInterval(interval);
        setIsCapturing(false);
        return;
      }

      capturePhoto();
      count++;
    }, 200); // Capture every 200ms (5 photos per second)

    // Store interval ID to clear if needed
    return () => clearInterval(interval);
  };

  const deletePhoto = (index) => {
    setCapturedPhotos(prev => prev.filter((_, i) => i !== index));
  };

  const savePhotos = async () => {
    try {
      setIsUploading(true);
      setError('');
      setSuccess('');

      // Extract base64 images from captured photos
      const base64Photos = capturedPhotos.map(photo => photo.base64);

      // Upload to backend
      const response = await uploadPhotos(studentId, base64Photos);

      if (response.success) {
        setSuccess(response.message);

        // Clean up blob URLs
        capturedPhotos.forEach(photo => URL.revokeObjectURL(photo.url));
        setCapturedPhotos([]);

        // Call parent callback
        if (onPhotosSaved) {
          onPhotosSaved();
        }

        // Close modal after short delay
        setTimeout(() => {
          onHide();
        }, 2000);
      }
    } catch (err) {
      setError('Failed to upload photos: ' + err.message);
    } finally {
      setIsUploading(false);
    }
  };

  const clearAll = () => {
    capturedPhotos.forEach(photo => URL.revokeObjectURL(photo.url));
    setCapturedPhotos([]);
  };

  return (
    <Modal show={show} onHide={onHide} size="xl" centered>
      <Modal.Header closeButton className="camera-modal-header">
        <Modal.Title>
          <FaCamera className="me-2" />
          Capture Photos - {studentName}
        </Modal.Title>
      </Modal.Header>

      <Modal.Body className="camera-modal-body">
        {error && (
          <Alert variant="danger" className="mb-3" dismissible onClose={() => setError('')}>
            {error}
          </Alert>
        )}

        {success && (
          <Alert variant="success" className="mb-3">
            {success}
          </Alert>
        )}

        <div className="camera-container">
          <div className="video-section">
            <video
              ref={videoRef}
              autoPlay
              playsInline
              muted
              className="camera-video"
              style={{ transform: 'scaleX(-1)' }}
            />
            <canvas ref={canvasRef} style={{ display: 'none' }} />

            <div className="camera-controls">
              <Button
                variant="primary"
                onClick={capturePhoto}
                disabled={isCapturing || !stream}
                className="btn-gradient"
              >
                <FaCamera className="me-2" />
                Take Photo
              </Button>

              <Button
                variant="success"
                onClick={startAutoCaptureMultiple}
                disabled={isCapturing || !stream}
                className="btn-gradient"
                style={{ background: 'linear-gradient(135deg, #11998e 0%, #38ef7d 100%)' }}
              >
                {isCapturing ? (
                  <>
                    <FaStop className="me-2" />
                    Capturing... ({capturedPhotos.length}/50)
                  </>
                ) : (
                  <>
                    <FaCamera className="me-2" />
                    Auto-Capture 50 Photos
                  </>
                )}
              </Button>

              <Button
                variant="danger"
                onClick={clearAll}
                disabled={capturedPhotos.length === 0}
                className="btn-outline-gradient"
              >
                Clear All
              </Button>
            </div>

            <div className="photo-counter">
              <span className="badge bg-primary">
                {capturedPhotos.length} Photos Captured
              </span>
              {capturedPhotos.length >= 50 && (
                <span className="badge bg-success ms-2">
                  <FaCheck /> Ready to Save!
                </span>
              )}
            </div>
          </div>

          <div className="photos-grid-section">
            <h5>Captured Photos</h5>
            <div className="photos-grid">
              {capturedPhotos.map((photo, index) => (
                <div key={index} className="photo-thumbnail">
                  <img src={photo.url} alt={`Capture ${index + 1}`} />
                  <button
                    className="delete-photo-btn"
                    onClick={() => deletePhoto(index)}
                  >
                    ×
                  </button>
                  <span className="photo-number">{index + 1}</span>
                </div>
              ))}
            </div>
          </div>
        </div>

        <div className="instructions-box mt-3">
          <h6>📋 Instructions:</h6>
          <ul>
            <li>Position your face in the camera frame</li>
            <li>Click "Auto-Capture 50 Photos" for automatic capture</li>
            <li>Or click "Take Photo" manually for each shot</li>
            <li>Move your head slightly between captures (left, right, up, down)</li>
            <li>Try different expressions for better recognition</li>
            <li>Minimum 50 photos recommended for best accuracy</li>
          </ul>
        </div>
      </Modal.Body>

      <Modal.Footer className="camera-modal-footer">
        <Button variant="secondary" onClick={onHide} disabled={isUploading}>
          Cancel
        </Button>
        <Button
          variant="success"
          onClick={savePhotos}
          disabled={capturedPhotos.length === 0 || isUploading}
          className="btn-gradient"
        >
          {isUploading ? (
            <>
              <Spinner animation="border" size="sm" className="me-2" />
              Uploading & Training...
            </>
          ) : (
            <>
              <FaCheck className="me-2" />
              Save & Train ({capturedPhotos.length} Photos)
            </>
          )}
        </Button>
      </Modal.Footer>
    </Modal>
  );
};

export default CameraCapture;
