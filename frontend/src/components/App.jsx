import React, { useState, useEffect } from 'react';
import '../styles/App.css';
import RideSearch from './RideSearch';
import RideCreate from './RideCreate';
import ReceiptSubmission from './ReceiptSubmission';
import DigitalReceipt from './DigitalReceipt';
import MyRides from './MyRides';
import Profile from './Profile';
import AdminPanel from './AdminPanel';
import LoginModal from './LoginModal';
import { userAPI } from '../api/client';

function App() {
  const [currentView, setCurrentView] = useState('home');
  const [session, setSession] = useState(null);
  const [isLoginModalOpen, setIsLoginModalOpen] = useState(false);
  const [selectedRide, setSelectedRide] = useState(null);

  const loadSession = async () => {
    try {
      const res = await userAPI.getMySession();
      if (res.data?.session) {
        setSession(res.data.session);
      }
    } catch (e) {
      console.warn('Session check note:', e);
    }
  };

  useEffect(() => {
    loadSession();
    // Initialize Firebase Auth listener if available
    if (window.FirebaseAuth && typeof window.FirebaseAuth.init === 'function') {
      window.FirebaseAuth.init(async (user) => {
        if (user) {
          await userAPI.syncAuth({
            email: user.email,
            phone_number: user.phoneNumber,
            full_name: user.displayName,
            profile_picture_url: user.photoURL
          });
        }
        loadSession();
      });
    }
  }, []);

  const handleRideSelect = (ride) => {
    setSelectedRide(ride);
    setCurrentView('joinRide');
  };

  const handleSignOut = async () => {
    if (window.FirebaseAuth && typeof window.FirebaseAuth.signOut === 'function') {
      await window.FirebaseAuth.signOut();
    }
    localStorage.removeItem('md_firebase_id_token');
    setSession(null);
    setCurrentView('home');
  };

  const isUserAdmin = session?.role === 'admin' || session?.role === 'superadmin';

  const renderView = () => {
    switch (currentView) {
      case 'home':
        return (
          <div className="home-view">
            <header className="app-header">
              <h1>🚕 Minadayo Roadways</h1>
              <p>Save money. Share rides. Safe & verified travel across Ethiopia.</p>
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
                className={`nav-btn ${currentView === 'profile' ? 'active' : ''}`}
                onClick={() => setCurrentView('profile')}
              >
                👤 Profile
              </button>
              {isUserAdmin && (
                <button
                  className={`nav-btn ${currentView === 'admin' ? 'active' : ''}`}
                  onClick={() => setCurrentView('admin')}
                >
                  🛠️ Admin
                </button>
              )}
            </nav>

            <div className="features">
              <div className="feature-card">
                <span className="icon">💰</span>
                <h3>Save Money</h3>
                <p>Split ride costs with other passengers</p>
              </div>
              <div className="feature-card">
                <span className="icon">🆔</span>
                <h3>FAYDA Verified</h3>
                <p>Digital national ID identity verification</p>
              </div>
              <div className="feature-card">
                <span className="icon">🧾</span>
                <h3>Digital Tickets</h3>
                <p>Instant TeleBirr payment & QR verification</p>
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
        return <RideCreate userId={session?.user_id} onRideCreated={() => setCurrentView('myRides')} />;

      case 'myRides':
        return <MyRides userId={session?.user_id} />;

      case 'profile':
        return <Profile session={session} onRefreshSession={loadSession} />;

      case 'admin':
        return isUserAdmin ? <AdminPanel /> : <div style={{ padding: '20px', textAlign: 'center' }}>Access Restricted: Admins only.</div>;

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
                userId={session?.user_id}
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
      {/* Auth bar */}
      <div style={{
        display: 'flex', justifyContent: 'flex-end', alignItems: 'center', gap: '12px',
        padding: '8px 16px', background: '#f8fafc', borderBottom: '1px solid #e2e8f0', fontSize: '13px'
      }}>
        {session?.verified ? (
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <span>👤 {session.name || session.email || session.phone_number || 'Signed In'}</span>
            <button
              onClick={handleSignOut}
              style={{ padding: '4px 10px', background: '#fee2e2', color: '#b91c1c', border: 'none', borderRadius: '6px', cursor: 'pointer', fontWeight: '600' }}
            >
              Sign Out
            </button>
          </div>
        ) : (
          <button
            onClick={() => setIsLoginModalOpen(true)}
            style={{ padding: '6px 14px', background: '#006a6a', color: '#fff', border: 'none', borderRadius: '6px', cursor: 'pointer', fontWeight: '600' }}
          >
            🔑 Sign In
          </button>
        )}
      </div>

      <div className="app-container">
        {renderView()}
      </div>

      <LoginModal
        isOpen={isLoginModalOpen}
        onClose={() => setIsLoginModalOpen(false)}
        onLoginSuccess={() => {
          loadSession();
          setIsLoginModalOpen(false);
        }}
      />
    </div>
  );
}

export default App;
