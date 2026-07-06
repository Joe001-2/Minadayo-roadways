import React, { useState } from 'react';
import '../styles/ReceiptSubmission.css';
import { receiptAPI } from '../api/client';

function ReceiptSubmission({ rideId, userId, onSubmit }) {
  const [formData, setFormData] = useState({
    amount: '',
    payment_method: 'cash',
    receipt_image_url: '',
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const paymentMethods = [
    { value: 'cash', label: '💵 Cash' },
    { value: 'bank_transfer', label: '🏦 Bank Transfer' },
    { value: 'mobile_money', label: '📱 Mobile Money' },
    { value: 'digital_wallet', label: '💳 Digital Wallet' },
    { value: 'other', label: '📋 Other' },
  ];

  const handleChange = (e) => {
    const { name, value } = e.target;
    setFormData(prev => ({
      ...prev,
      [name]: value,
    }));
  };

  const handleImageUpload = (e) => {
    const file = e.target.files[0];
    if (file) {
      // In production, upload to Firebase Storage and get URL
      // For now, create a data URL
      const reader = new FileReader();
      reader.onloadend = () => {
        setFormData(prev => ({
          ...prev,
          receipt_image_url: reader.result,
        }));
      };
      reader.readAsDataURL(file);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    
    if (!formData.amount || !formData.receipt_image_url) {
      setError('Please enter amount and upload receipt image');
      return;
    }

    setLoading(true);
    setError('');
    setSuccess('');

    try {
      const receiptData = {
        ride_id: rideId,
        amount: parseFloat(formData.amount),
        payment_method: formData.payment_method,
        receipt_image_url: formData.receipt_image_url,
      };

      const response = await receiptAPI.submitReceipt(rideId, userId, receiptData);
      
      setSuccess('Receipt submitted successfully! ✅ Waiting for verification...');
      setFormData({
        amount: '',
        payment_method: 'cash',
        receipt_image_url: '',
      });

      if (onSubmit) {
        onSubmit(response.data);
      }

      setTimeout(() => setSuccess(''), 3000);
    } catch (err) {
      setError('Failed to submit receipt. Please try again.');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="receipt-submission">
      <h2>🧾 Submit Payment Receipt</h2>
      <p className="info-text">Show your payment receipt or proof to complete the ride payment verification.</p>

      <form onSubmit={handleSubmit} className="receipt-form">
        <div className="form-group">
          <label htmlFor="amount">💰 Amount Paid</label>
          <input
            id="amount"
            type="number"
            name="amount"
            placeholder="0.00"
            step="0.01"
            min="0"
            value={formData.amount}
            onChange={handleChange}
            required
          />
        </div>

        <div className="form-group">
          <label htmlFor="payment_method">💳 Payment Method</label>
          <select
            id="payment_method"
            name="payment_method"
            value={formData.payment_method}
            onChange={handleChange}
          >
            {paymentMethods.map(method => (
              <option key={method.value} value={method.value}>
                {method.label}
              </option>
            ))}
          </select>
        </div>

        <div className="form-group">
          <label htmlFor="receipt_image">📸 Upload Receipt Image</label>
          <div className="file-upload">
            <input
              id="receipt_image"
              type="file"
              accept="image/*"
              onChange={handleImageUpload}
              required
            />
            <label htmlFor="receipt_image" className="file-label">
              {formData.receipt_image_url ? '✓ Image selected' : 'Click to upload receipt image'}
            </label>
          </div>
          {formData.receipt_image_url && (
            <div className="image-preview">
              <img src={formData.receipt_image_url} alt="Receipt" />
            </div>
          )}
        </div>

        <button type="submit" disabled={loading} className="btn-primary">
          {loading ? 'Submitting...' : 'Submit Receipt'}
        </button>
      </form>

      {error && <div className="error-message">{error}</div>}
      {success && <div className="success-message">{success}</div>}
    </div>
  );
}

export default ReceiptSubmission;
