import React, { useState } from 'react';
import '../styles/RideCreate.css';
import { rideAPI } from '../api/client';

function RideCreate({ userId, onRideCreated }) {
  const [formData, setFormData] = useState({
    origin: '',
    destination: '',
    departure_date: '',
    departure_time: '',
    passenger_count: 1,
    notes: '',
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const handleChange = (e) => {
    const { name, value } = e.target;
    setFormData(prev => ({
      ...prev,
      [name]: name === 'passenger_count' ? parseInt(value) : value,
    }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    
    if (!formData.origin || !formData.destination || !formData.departure_date || !formData.departure_time) {
      setError('Please fill in all required fields');
      return;
    }

    setLoading(true);
    setError('');
    setSuccess('');

    try {
      const rideData = {
        origin: formData.origin,
        destination: formData.destination,
        departure_time: `${formData.departure_date}T${formData.departure_time}`,
        passenger_count: formData.passenger_count,
        notes: formData.notes,
      };

      const response = await rideAPI.createRide(userId, rideData);
      
      setSuccess('Ride created successfully! 🎉');
      setFormData({
        origin: '',
        destination: '',
        departure_date: '',
        departure_time: '',
        passenger_count: 1,
        notes: '',
      });
      
      if (onRideCreated) {
        onRideCreated(response.data.ride);
      }

      // Clear success message after 2 seconds
      setTimeout(() => setSuccess(''), 2000);
    } catch (err) {
      setError('Failed to create ride. Please try again.');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="ride-create">
      <h2>✏️ Create a New Ride</h2>
      
      <form onSubmit={handleSubmit} className="create-form">
        <div className="form-group">
          <label htmlFor="origin">📍 From</label>
          <input
            id="origin"
            type="text"
            name="origin"
            placeholder="Starting location"
            value={formData.origin}
            onChange={handleChange}
            required
          />
        </div>

        <div className="form-group">
          <label htmlFor="destination">🎯 To</label>
          <input
            id="destination"
            type="text"
            name="destination"
            placeholder="Destination"
            value={formData.destination}
            onChange={handleChange}
            required
          />
        </div>

        <div className="form-group">
          <label htmlFor="departure_date">📅 Date</label>
          <input
            id="departure_date"
            type="date"
            name="departure_date"
            value={formData.departure_date}
            onChange={handleChange}
            required
          />
        </div>

        <div className="form-group">
          <label htmlFor="departure_time">⏰ Time</label>
          <input
            id="departure_time"
            type="time"
            name="departure_time"
            value={formData.departure_time}
            onChange={handleChange}
            required
          />
        </div>

        <div className="form-group">
          <label htmlFor="passenger_count">👥 I'm traveling with</label>
          <select
            id="passenger_count"
            name="passenger_count"
            value={formData.passenger_count}
            onChange={handleChange}
          >
            {[1, 2, 3, 4].map(num => (
              <option key={num} value={num}>{num} {num === 1 ? 'person' : 'people'}</option>
            ))}
          </select>
        </div>

        <div className="form-group">
          <label htmlFor="notes">💬 Additional Notes (Optional)</label>
          <textarea
            id="notes"
            name="notes"
            placeholder="E.g., luggage, music preferences, etc."
            value={formData.notes}
            onChange={handleChange}
            rows="3"
          />
        </div>

        <button type="submit" disabled={loading} className="btn-primary">
          {loading ? 'Creating...' : 'Create Ride'}
        </button>
      </form>

      {error && <div className="error-message">{error}</div>}
      {success && <div className="success-message">{success}</div>}
    </div>
  );
}

export default RideCreate;
