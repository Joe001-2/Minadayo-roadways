import React, { useState } from 'react';
import '../styles/RideSearch.css';
import { rideAPI } from '../api/client';

function RideSearch({ onRideSelect }) {
  const [destination, setDestination] = useState('');
  const [departureDate, setDepartureDate] = useState('');
  const [departureTime, setDepartureTime] = useState('');
  const [rides, setRides] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSearch = async (e) => {
    e.preventDefault();
    
    if (!destination || !departureDate || !departureTime) {
      setError('Please fill in all fields');
      return;
    }

    setLoading(true);
    setError('');

    try {
      const departureDateTime = `${departureDate}T${departureTime}`;
      const response = await rideAPI.searchRides(destination, departureDateTime);
      setRides(response.data.rides || []);
    } catch (err) {
      setError('Failed to search rides. Please try again.');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="ride-search">
      <h2>🔍 Find a Ride</h2>
      
      <form onSubmit={handleSearch} className="search-form">
        <div className="form-group">
          <label htmlFor="destination">📍 Destination</label>
          <input
            id="destination"
            type="text"
            placeholder="Where are you going?"
            value={destination}
            onChange={(e) => setDestination(e.target.value)}
            required
          />
        </div>

        <div className="form-group">
          <label htmlFor="date">📅 Date</label>
          <input
            id="date"
            type="date"
            value={departureDate}
            onChange={(e) => setDepartureDate(e.target.value)}
            required
          />
        </div>

        <div className="form-group">
          <label htmlFor="time">⏰ Time</label>
          <input
            id="time"
            type="time"
            value={departureTime}
            onChange={(e) => setDepartureTime(e.target.value)}
            required
          />
        </div>

        <button type="submit" disabled={loading} className="btn-primary">
          {loading ? 'Searching...' : 'Search Rides'}
        </button>
      </form>

      {error && <div className="error-message">{error}</div>}

      <div className="rides-list">
        {rides.length > 0 ? (
          rides.map((ride) => (
            <div key={ride.ride_id} className="ride-card">
              <div className="ride-header">
                <h3>📍 {ride.destination}</h3>
                <span className="available-seats">
                  {ride.available_seats} seat{ride.available_seats !== 1 ? 's' : ''} available
                </span>
              </div>
              
              <div className="ride-details">
                <p><strong>From:</strong> {ride.origin}</p>
                <p><strong>Departure:</strong> {new Date(ride.departure_time).toLocaleString()}</p>
                <p><strong>Status:</strong> <span className={`status ${ride.status}`}>{ride.status}</span></p>
                {ride.notes && <p><strong>Notes:</strong> {ride.notes}</p>}
              </div>

              <button 
                className="btn-join"
                onClick={() => onRideSelect(ride)}
              >
                Join This Ride
              </button>
            </div>
          ))
        ) : (
          !loading && destination && <p className="no-results">No rides found. Try creating one!</p>
        )}
      </div>
    </div>
  );
}

export default RideSearch;
