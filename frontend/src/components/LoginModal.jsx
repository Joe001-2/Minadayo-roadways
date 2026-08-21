import React, { useState } from 'react';
import { userAPI } from '../api/client';

function LoginModal({ isOpen, onClose, onLoginSuccess }) {
  const [authMode, setAuthMode] = useState('options'); // 'options' | 'phone'
  const [phoneNumber, setPhoneNumber] = useState('');
  const [otpCode, setOtpCode] = useState('');
  const [otpSent, setOtpSent] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  if (!isOpen) return null;

  const handleGoogleSignIn = async () => {
    setError('');
    setLoading(true);
    try {
      if (window.FirebaseAuth && typeof window.FirebaseAuth.signInWithGoogle === 'function') {
        const res = await window.FirebaseAuth.signInWithGoogle();
        if (res.success) {
          await userAPI.syncAuth({ email: res.user.email, full_name: res.user.displayName });
          if (onLoginSuccess) onLoginSuccess(res.user);
          onClose();
        } else {
          setError(res.error || 'Google sign-in failed');
        }
      } else {
        setError('Firebase Auth is not loaded in this window.');
      }
    } catch (e) {
      setError(e.message || 'Google sign-in error');
    } finally {
      setLoading(false);
    }
  };

  const handleSendOtp = async (e) => {
    e.preventDefault();
    if (!phoneNumber) {
      setError('Please enter a valid phone number');
      return;
    }
    setError('');
    setLoading(true);
    try {
      let formatted = phoneNumber.trim();
      if (!formatted.startsWith('+')) {
        if (formatted.startsWith('0')) formatted = formatted.substring(1);
        formatted = '+251' + formatted;
      }

      if (window.FirebaseAuth && typeof window.FirebaseAuth.sendPhoneOtp === 'function') {
        const appVerifier = window.FirebaseAuth.setupRecaptcha('login-recaptcha-box');
        const res = await window.FirebaseAuth.sendPhoneOtp(formatted, appVerifier);
        if (res.success) {
          setOtpSent(true);
        } else {
          setError(res.error || 'Failed to send SMS code');
        }
      } else {
        setError('Phone verification not available');
      }
    } catch (e) {
      setError(e.message || 'SMS error');
    } finally {
      setLoading(false);
    }
  };

  const handleVerifyOtp = async (e) => {
    e.preventDefault();
    if (!otpCode || otpCode.length < 6) {
      setError('Please enter 6-digit verification code');
      return;
    }
    setError('');
    setLoading(true);
    try {
      if (window.FirebaseAuth && typeof window.FirebaseAuth.verifyPhoneOtp === 'function') {
        const res = await window.FirebaseAuth.verifyPhoneOtp(window.confirmationResult, otpCode);
        if (res.success) {
          await userAPI.syncAuth({ phone_number: res.user.phoneNumber });
          if (onLoginSuccess) onLoginSuccess(res.user);
          onClose();
        } else {
          setError(res.error || 'Invalid verification code');
        }
      }
    } catch (e) {
      setError(e.message || 'Verification error');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="modal-overlay" style={{
      position: 'fixed', top: 0, left: 0, right: 0, bottom: 0,
      backgroundColor: 'rgba(0,0,0,0.6)', display: 'flex',
      alignItems: 'center', justifyContent: 'center', zIndex: 9999, padding: '16px'
    }}>
      <div className="modal-content" style={{
        background: '#fff', borderRadius: '16px', maxWidth: '420px', width: '100%',
        padding: '24px', position: 'relative', boxShadow: '0 20px 25px -5px rgba(0,0,0,0.1)'
      }}>
        <button
          onClick={onClose}
          style={{ position: 'absolute', top: '16px', right: '16px', background: 'none', border: 'none', fontSize: '20px', cursor: 'pointer' }}
        >
          ✕
        </button>

        <h2 style={{ margin: '0 0 8px', fontSize: '20px', fontWeight: 'bold', color: '#003637' }}>
          Sign In to Minadayo Roadways
        </h2>
        <p style={{ margin: '0 0 20px', fontSize: '14px', color: '#666' }}>
          Access your ride history, seat bookings, and preferences.
        </p>

        {error && (
          <div style={{ background: '#fee2e2', color: '#b91c1c', padding: '10px', borderRadius: '8px', fontSize: '13px', marginBottom: '16px' }}>
            {error}
          </div>
        )}

        {authMode === 'options' ? (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
            <button
              onClick={handleGoogleSignIn}
              disabled={loading}
              style={{
                display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '10px',
                padding: '12px', borderRadius: '8px', border: '1px solid #ddd', background: '#fff',
                fontSize: '15px', fontWeight: '600', cursor: 'pointer', transition: 'all 0.2s'
              }}
            >
              <span style={{ fontSize: '18px' }}>🌐</span> Continue with Google
            </button>

            <button
              onClick={() => setAuthMode('phone')}
              disabled={loading}
              style={{
                display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '10px',
                padding: '12px', borderRadius: '8px', border: 'none', background: '#006a6a',
                color: '#fff', fontSize: '15px', fontWeight: '600', cursor: 'pointer'
              }}
            >
              <span style={{ fontSize: '18px' }}>📱</span> Sign In with Phone (SMS)
            </button>

            <div id="login-recaptcha-box"></div>
          </div>
        ) : (
          <div>
            {!otpSent ? (
              <form onSubmit={handleSendOtp} style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                <label style={{ fontSize: '13px', fontWeight: '600', color: '#444' }}>Ethiopian Phone Number</label>
                <div style={{ display: 'flex', gap: '8px' }}>
                  <span style={{ padding: '10px 12px', background: '#f3f4f6', borderRadius: '8px', fontSize: '14px', border: '1px solid #ddd' }}>+251</span>
                  <input
                    type="tel"
                    placeholder="911223344"
                    value={phoneNumber}
                    onChange={(e) => setPhoneNumber(e.target.value)}
                    style={{ flex: 1, padding: '10px 12px', borderRadius: '8px', border: '1px solid #ddd', fontSize: '15px' }}
                    required
                  />
                </div>
                <button
                  type="submit"
                  disabled={loading}
                  style={{ padding: '12px', background: '#006a6a', color: '#fff', border: 'none', borderRadius: '8px', fontWeight: '600', cursor: 'pointer' }}
                >
                  {loading ? 'Sending SMS...' : 'Send Verification Code'}
                </button>
                <button
                  type="button"
                  onClick={() => { setAuthMode('options'); setError(''); }}
                  style={{ background: 'none', border: 'none', color: '#666', cursor: 'pointer', fontSize: '13px' }}
                >
                  ← Back to sign-in options
                </button>
              </form>
            ) : (
              <form onSubmit={handleVerifyOtp} style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                <label style={{ fontSize: '13px', fontWeight: '600', color: '#444' }}>Enter 6-Digit SMS Code</label>
                <input
                  type="text"
                  placeholder="123456"
                  maxLength="6"
                  value={otpCode}
                  onChange={(e) => setOtpCode(e.target.value)}
                  style={{ padding: '10px 12px', borderRadius: '8px', border: '1px solid #ddd', fontSize: '18px', textAlign: 'center', letterSpacing: '4px' }}
                  required
                />
                <button
                  type="submit"
                  disabled={loading}
                  style={{ padding: '12px', background: '#006a6a', color: '#fff', border: 'none', borderRadius: '8px', fontWeight: '600', cursor: 'pointer' }}
                >
                  {loading ? 'Verifying...' : 'Verify & Log In'}
                </button>
                <button
                  type="button"
                  onClick={() => { setOtpSent(false); setError(''); }}
                  style={{ background: 'none', border: 'none', color: '#666', cursor: 'pointer', fontSize: '13px' }}
                >
                  ← Re-enter phone number
                </button>
              </form>
            )}
            <div id="login-recaptcha-box"></div>
          </div>
        )}
      </div>
    </div>
  );
}

export default LoginModal;
