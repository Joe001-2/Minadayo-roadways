import React, { useState, useEffect } from 'react';
import '../styles/MyRides.css';
import { rideAPI } from '../api/client';

function MyRides({ userId }) {
  const [activeTab, setActiveTab] = useState('active');
  const [rides, setRides] = useState([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    // In production, fetch user's rides from backend
    // For now, use mock data
    setRides([
      {
        ride_id: '1',
        origin: 'Downtown Station',
        destination: 'Airport',
        departure_time: new Date(Date.now() + 3600000).toISOString(),
        status: 'confirmed',
        passengers: ['user1', 'user2', 'user3'],
        available_seats: 1,
        created_at: new Date().toISOString(),
      },
      {
        ride_id: '2',
        origin: 'Home',
        destination: 'Shopping Mall',
        departure_time: new Date(Date.now() - 7200000).toISOString(),
        status: 'completed',
        passengers: ['user1'],
        available_seats: 3,
        created_at: new Date(Date.now() - 86400000).toISOString(),
      },
    ]);
  }, [userId]);

  const activeRides = rides.filter(r => r.status === 'confirmed' || r.status === 'pending');
  const pastRides = rides.filter(r => r.status === 'completed' || r.status === 'cancelled');
  const displayRides = activeTab === 'active' ? activeRides : pastRides;

  return (
    <div className="my-rides">
      <h2>🚕 My Rides</h2>

      <div className="tabs">
        <button
          className={`tab ${activeTab === 'active' ? 'active' : ''}`}
          onClick={() => setActiveTab('active')}
        >
          Active ({activeRides.length})
        </button>
        <button
          className={`tab ${activeTab === 'past' ? 'active' : ''}`}
          onClick={() => setActiveTab('past')}
        >
          History ({pastRides.length})
        </button>
      </div>

      <div className="rides-container">
        {displayRides.length > 0 ? (
          displayRides.map(ride => (
            <div key={ride.ride_id} className={`ride-item ${ride.status}`}>
              <div className="ride-main">
                <div className="route">
                  <div className="location from">📍 {ride.origin}</div>
                  <div className="arrow">→</div>
                  <div className="location to">🎯 {ride.destination}</div>
                </div>

                <div className="ride-info">
                  <span>
                    ⏰ {new Date(ride.departure_time).toLocaleTimeString([], {
                      hour: '2-digit',
                      minute: '2-digit',
                    })}
                  </span>
                  <span>👥 {ride.passengers.length} passengers</span>
                  <span className={`status-badge ${ride.status}`}>
                    {ride.status.charAt(0).toUpperCase() + ride.status.slice(1)}
                  </span>
                </div>
              </div>

              {activeTab === 'active' && (
                <div className="ride-actions">
                  <button className="btn-small btn-primary">View Details</button>
                  {ride.status === 'pending' && (
                    <button className="btn-small btn-danger">Cancel</button>
                  )}
                </div>
              )}

              {activeTab === 'past' && ride.status === 'completed' && (
                <div className="ride-rating">
                  ⭐ Rate this ride
                </div>
              )}
            </div>
          ))
        ) : (
          <div className="empty-state">
            <p>No {activeTab === 'active' ? 'active' : 'past'} rides</p>
            <p className="text-muted">Create or join a ride to get started!</p>
          </div>
        )}
      </div>
    </div>
  );
}

export default MyRides;
