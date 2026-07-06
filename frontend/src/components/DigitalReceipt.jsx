import React from 'react';
import '../styles/DigitalReceipt.css';

function DigitalReceipt({ receipt, onShowDriver }) {
  if (!receipt) return null;

  return (
    <div className="digital-receipt">
      <div className="receipt-header">
        <h2>✅ Digital Receipt</h2>
        <p className={`status ${receipt.verified ? 'verified' : 'pending'}`}>
          {receipt.verified ? '✓ Verified' : '⏳ Pending Verification'}
        </p>
      </div>

      <div className="receipt-card">
        <div className="receipt-code">
          <h3>Receipt Code</h3>
          <div className="code-display">{receipt.receipt_code}</div>
          <p>Show this code to the driver</p>
        </div>

        <div className="receipt-details">
          <div className="detail-row">
            <span className="label">Amount:</span>
            <span className="value">${receipt.amount.toFixed(2)}</span>
          </div>
          <div className="detail-row">
            <span className="label">Payment Method:</span>
            <span className="value">{receipt.payment_method}</span>
          </div>
          <div className="detail-row">
            <span className="label">Date:</span>
            <span className="value">{new Date(receipt.created_at).toLocaleString()}</span>
          </div>
          <div className="detail-row">
            <span className="label">Ride ID:</span>
            <span className="value">{receipt.ride_id.substring(0, 8)}...</span>
          </div>
        </div>

        <div className="qr-code-section">
          <div className="qr-placeholder">
            📱 QR Code
            <p>(Generated for quick verification)</p>
          </div>
        </div>

        <div className="message">
          <p>{receipt.message}</p>
        </div>

        <button className="btn-primary btn-show" onClick={onShowDriver}>
          Show Driver 📲
        </button>
      </div>

      <div className="receipt-footer">
        <p>Keep this receipt for your records</p>
      </div>
    </div>
  );
}

export default DigitalReceipt;
