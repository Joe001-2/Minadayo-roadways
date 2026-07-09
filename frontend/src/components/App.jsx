import React, { useState, useEffect } from 'react';
import '../styles/App.css';
import RideSearch from './RideSearch';
import RideCreate from './RideCreate';
import ReceiptSubmission from './ReceiptSubmission';
import DigitalReceipt from './DigitalReceipt';
import MyRides from './MyRides';
import AdminPanel from './AdminPanel';

function App() {
  const [currentView, setCurrentView] = useState('home');
  const [userId, setUserId] = useState('');
  const [selectedRide, setSelectedRide] = useState(null);

  useEffect(() => {
    // Get Telegram user info
    if (window.Telegram?.WebApp) {
      const user = window.Telegram.WebApp.initData?.user;
      if (user) {
        setUserId(user.id.toString());
      }
    }
  }, []);

  const handleRideSelect = (ride) => {
    setSelectedRide(ride);
    setCurrentView('joinRide');
  };

  const renderView = () => {
    switch (currentView) {
      case 'home':
        return (
          <div className="home-view">
            <header className="app-header">
              <h1>🚕 Minadayo Roadways</h1>
              <p>Save money. Share rides. Help the environment.</p>
            </header>

            <nav className="main-nav">
              <button
                className={`nav-btn ${currentView === 'search' ? 'active' : ''}`}
                onClick={() => setCurrentView('search')}
              >
                🔍 Find Rides
              </button>
              <button
                className={`nav-btn ${currentView === 'create' ? 'active' : ''}`}
                onClick={() => setCurrentView('create')}
              >
                ✏️ Create Ride
              </button>
              <button
                className={`nav-btn ${currentView === 'myRides' ? 'active' : ''}`}
                onClick={() => setCurrentView('myRides')}
              >
                📋 My Rides
              </button>
              <button
                className={`nav-btn ${currentView === 'admin' ? 'active' : ''}`}
                onClick={() => setCurrentView('admin')}
              >
                🛠️ Admin
              </button>
            </nav>

            <div className="features">
              <div className="feature-card">
                <span className="icon">💰</span>
                <h3>Save Money</h3>
                <p>Split ride costs with others</p>
              </div>
              <div className="feature-card">
                <span className="icon">👥</span>
                <h3>Match Rides</h3>
                <p>Find passengers going your way</p>
              </div>
              <div className="feature-card">
                <span className="icon">🧾</span>
                <h3>Digital Receipts</h3>
                <p>Instant payment verification</p>
              </div>
              <div className="feature-card">
                <span className="icon">🌍</span>
                <h3>Eco-Friendly</h3>
                <p>Reduce carbon footprint together</p>
              </div>
            </div>
          </div>
        );

      case 'search':
        return <RideSearch onRideSelect={handleRideSelect} />;

      case 'create':
        return <RideCreate userId={userId} onRideCreated={() => setCurrentView('myRides')} />;

      case 'myRides':
        return <MyRides userId={userId} />;

      case 'admin':
        return <AdminPanel />;

      case 'joinRide':
        return (
          <div className="join-ride-view">
            <button className="btn-back" onClick={() => setCurrentView('search')}>← Back</button>
            <div className="ride-preview">
              <h2>Confirm Ride Details</h2>
              {selectedRide && (
                <div className="ride-details">
                  <div className="detail-row">
                    <span>From:</span>
                    <strong>{selectedRide.origin}</strong>
                  </div>
                  <div className="detail-row">
                    <span>To:</span>
                    <strong>{selectedRide.destination}</strong>
                  </div>
                  <div className="detail-row">
                    <span>Time:</span>
                    <strong>{new Date(selectedRide.departure_time).toLocaleString()}</strong>
                  </div>
                  <div className="detail-row">
                    <span>Available Seats:</span>
                    <strong>{selectedRide.available_seats}</strong>
                  </div>
                  <button className="btn-primary" onClick={() => setCurrentView('receipt')}>
                    Join & Submit Payment
                  </button>
                </div>
              )}
            </div>
          </div>
        );

      case 'receipt':
        return (
          <div className="receipt-view">
            <button className="btn-back" onClick={() => setCurrentView('joinRide')}>← Back</button>
            {selectedRide && (
              <ReceiptSubmission
                rideId={selectedRide.ride_id}
                userId={userId}
                onSubmit={() => setCurrentView('digitalReceipt')}
              />
            )}
          </div>
        );

      case 'digitalReceipt':
        return (
          <div className="digital-receipt-view">
            <DigitalReceipt
              receipt={{
                receipt_code: 'ABC12345',
                verified: true,
                amount: 15.50,
                payment_method: 'cash',
                created_at: new Date().toISOString(),
                ride_id: selectedRide?.ride_id || '',
                message: 'Show this receipt to the driver',
              }}
              onShowDriver={() => alert('Showing receipt to driver...')}
            />
            <button className="btn-primary" onClick={() => setCurrentView('myRides')}>
              Back to My Rides
            </button>
          </div>
        );

      default:
        return null;
    }
  };

  return (
    <div className="app">
      <div className="app-container">
        {renderView()}
      </div>
    </div>
  );
}

export default App;
