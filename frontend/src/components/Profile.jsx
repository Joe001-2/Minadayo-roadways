import React, { useState, useEffect } from 'react';
import { userAPI } from '../api/client';
import '../styles/App.css';

function Profile({ session, onRefreshSession }) {
  const [activeTab, setActiveTab] = useState('history'); // 'history' | 'preferences' | 'notifications'
  const [profile, setProfile] = useState(null);
  const [rides, setRides] = useState([]);
  const [rideFilter, setRideFilter] = useState('');
  const [preferences, setPreferences] = useState({
    home_location: '',
    work_location: '',
    preferred_payment_method: 'telebirr',
    notify_new_rides: true,
    notify_promotions: true,
    preferred_departure_window: 'any'
  });
  const [notifications, setNotifications] = useState([]);
  const [telegramInput, setTelegramInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [statusMsg, setStatusMsg] = useState('');

  useEffect(() => {
    loadProfileData();
  }, []);

  const loadProfileData = async () => {
    setLoading(true);
    try {
      const [profRes, prefRes, ridesRes, notifRes] = await Promise.all([
        userAPI.getMyProfile().catch(() => ({ data: {} })),
        userAPI.getMyPreferences().catch(() => ({ data: {} })),
        userAPI.getMyRides().catch(() => ({ data: { rides: [] } })),
        userAPI.getMyNotifications().catch(() => ({ data: { notifications: [] } })),
      ]);

      if (profRes.data?.user) setProfile(profRes.data.user);
      if (prefRes.data?.preferences) setPreferences(prev => ({ ...prev, ...prefRes.data.preferences }));
      if (ridesRes.data?.rides) setRides(ridesRes.data.rides);
      if (notifRes.data?.notifications) setNotifications(notifRes.data.notifications);
    } catch (e) {
      console.warn('Error loading profile data:', e);
    } finally {
      setLoading(false);
    }
  };

  const handlePreferencesSave = async (e) => {
    e.preventDefault();
    setStatusMsg('Saving preferences...');
    try {
      const res = await userAPI.updateMyPreferences(preferences);
      if (res.data?.success) {
        setStatusMsg('✅ Preferences saved successfully!');
        setTimeout(() => setStatusMsg(''), 3000);
      }
    } catch (e) {
      setStatusMsg('❌ Failed to save preferences: ' + (e.response?.data?.detail || e.message));
    }
  };

  const handleLinkTelegram = async (e) => {
    e.preventDefault();
    if (!telegramInput) return;
    setStatusMsg('Linking Telegram account...');
    try {
      await userAPI.updateMyProfile({ telegram_id: telegramInput });
      setStatusMsg('✅ Telegram account linked successfully!');
      setTelegramInput('');
      loadProfileData();
      if (onRefreshSession) onRefreshSession();
    } catch (e) {
      setStatusMsg('❌ Failed to link Telegram: ' + (e.response?.data?.detail || e.message));
    }
  };

  const handleMarkRead = async (notificationId) => {
    try {
      await userAPI.markNotificationsRead(notificationId);
      setNotifications(prev =>
        prev.map(n => n.notification_id === notificationId ? { ...n, read: true } : n)
      );
    } catch (e) {
      console.warn('Error marking notification as read:', e);
    }
  };

  const handleMarkAllRead = async () => {
    try {
      await userAPI.markNotificationsRead(null, true);
      setNotifications(prev => prev.map(n => ({ ...n, read: true })));
    } catch (e) {
      console.warn('Error marking all notifications as read:', e);
    }
  };

  const unreadCount = notifications.filter(n => !n.read).length;
  const filteredRides = rideFilter ? rides.filter(r => r.status === rideFilter) : rides;

  return (
    <div style={{ maxWidth: '800px', margin: '0 auto', padding: '16px' }}>
      {/* Profile Header */}
      <div style={{
        background: 'linear-gradient(135deg, #003637 0%, #006a6a 100%)',
        color: '#fff', padding: '24px', borderRadius: '16px', marginBottom: '20px',
        display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '16px'
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
          <div style={{
            width: '64px', height: '64px', borderRadius: '50%', background: '#fff',
            display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '28px', color: '#006a6a'
          }}>
            {profile?.profile_picture_url ? (
              <img src={profile.profile_picture_url} alt="Profile" style={{ width: '100%', height: '100%', borderRadius: '50%', objectFit: 'cover' }} />
            ) : '👤'}
          </div>
          <div>
            <h2 style={{ margin: 0, fontSize: '22px' }}>{profile?.full_name || profile?.first_name || 'Passenger'}</h2>
            <p style={{ margin: '4px 0 0', opacity: 0.85, fontSize: '14px' }}>
              {profile?.email || profile?.phone_number || `@${profile?.username || 'user'}`}
            </p>
          </div>
        </div>

        <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
          <span style={{
            padding: '6px 12px', borderRadius: '20px', fontSize: '12px', fontWeight: 'bold',
            background: profile?.role === 'superadmin' ? '#fbbf24' : profile?.role === 'admin' ? '#60a5fa' : '#34d399',
            color: '#1e293b', textTransform: 'uppercase'
          }}>
            {profile?.role || 'user'}
          </span>
          {profile?.fayda_verified && (
            <span style={{ padding: '6px 12px', borderRadius: '20px', fontSize: '12px', background: '#10b981', color: '#fff', fontWeight: 'bold' }}>
              ✓ FAYDA Verified
            </span>
          )}
        </div>
      </div>

      {statusMsg && (
        <div style={{ padding: '12px', background: '#f1f5f9', borderRadius: '8px', marginBottom: '16px', fontWeight: '500' }}>
          {statusMsg}
        </div>
      )}

      {/* Tabs */}
      <div style={{ display: 'flex', gap: '8px', borderBottom: '2px solid #e2e8f0', marginBottom: '20px' }}>
        <button
          onClick={() => setActiveTab('history')}
          style={{
            padding: '12px 20px', border: 'none', background: 'none', cursor: 'pointer',
            fontWeight: activeTab === 'history' ? 'bold' : 'normal',
            borderBottom: activeTab === 'history' ? '3px solid #006a6a' : 'none',
            color: activeTab === 'history' ? '#006a6a' : '#64748b', fontSize: '15px'
          }}
        >
          🚕 Ride History ({rides.length})
        </button>

        <button
          onClick={() => setActiveTab('preferences')}
          style={{
            padding: '12px 20px', border: 'none', background: 'none', cursor: 'pointer',
            fontWeight: activeTab === 'preferences' ? 'bold' : 'normal',
            borderBottom: activeTab === 'preferences' ? '3px solid #006a6a' : 'none',
            color: activeTab === 'preferences' ? '#006a6a' : '#64748b', fontSize: '15px'
          }}
        >
          ⚙️ Preferences
        </button>

        <button
          onClick={() => setActiveTab('notifications')}
          style={{
            padding: '12px 20px', border: 'none', background: 'none', cursor: 'pointer',
            fontWeight: activeTab === 'notifications' ? 'bold' : 'normal',
            borderBottom: activeTab === 'notifications' ? '3px solid #006a6a' : 'none',
            color: activeTab === 'notifications' ? '#006a6a' : '#64748b', fontSize: '15px',
            position: 'relative'
          }}
        >
          🔔 Notifications
          {unreadCount > 0 && (
            <span style={{
              marginLeft: '6px', background: '#ef4444', color: '#fff',
              borderRadius: '10px', padding: '2px 8px', fontSize: '11px', fontWeight: 'bold'
            }}>
              {unreadCount}
            </span>
          )}
        </button>
      </div>

      {/* Tab 1: Ride History */}
      {activeTab === 'history' && (
        <div>
          <div style={{ display: 'flex', gap: '8px', marginBottom: '16px', alignItems: 'center' }}>
            <span style={{ fontSize: '14px', color: '#64748b' }}>Filter by status:</span>
            {['', 'confirmed', 'completed', 'cancelled'].map(st => (
              <button
                key={st}
                onClick={() => setRideFilter(st)}
                style={{
                  padding: '6px 12px', borderRadius: '6px', border: '1px solid #cbd5e1',
                  background: rideFilter === st ? '#006a6a' : '#fff',
                  color: rideFilter === st ? '#fff' : '#334155', cursor: 'pointer', fontSize: '13px'
                }}
              >
                {st ? st.charAt(0).toUpperCase() + st.slice(1) : 'All'}
              </button>
            ))}
          </div>

          {filteredRides.length === 0 ? (
            <div style={{ textAlign: 'center', padding: '40px 20px', background: '#f8fafc', borderRadius: '12px', color: '#64748b' }}>
              <p style={{ fontSize: '16px', margin: '0 0 8px' }}>No rides found in this category.</p>
              <p style={{ fontSize: '13px', margin: 0 }}>Book a trip to see your ride history indexed here!</p>
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              {filteredRides.map(ride => (
                <div key={ride.ride_id} style={{
                  border: '1px solid #e2e8f0', borderRadius: '12px', padding: '16px',
                  background: '#fff', boxShadow: '0 1px 3px rgba(0,0,0,0.05)',
                  display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '12px'
                }}>
                  <div>
                    <div style={{ fontWeight: 'bold', fontSize: '16px', color: '#0f172a' }}>
                      {ride.trip?.origin || 'Trip'} → {ride.trip?.destination || ride.trip_id}
                    </div>
                    <div style={{ fontSize: '13px', color: '#64748b', marginTop: '4px' }}>
                      📅 {ride.trip?.departure_date || ride.booked_at?.slice(0, 10) || 'Date'} | ⏰ {ride.trip?.departure_time || ''}
                    </div>
                    <div style={{ fontSize: '13px', color: '#334155', marginTop: '4px' }}>
                      💺 {ride.seats || 1} seat(s) | 💰 {ride.amount || ride.trip?.fare_price || '0'} ETB
                    </div>
                  </div>

                  <div>
                    <span style={{
                      padding: '6px 12px', borderRadius: '20px', fontSize: '12px', fontWeight: '600',
                      background: ride.status === 'confirmed' ? '#dbeafe' : ride.status === 'completed' ? '#dcfce7' : '#fee2e2',
                      color: ride.status === 'confirmed' ? '#1d4ed8' : ride.status === 'completed' ? '#15803d' : '#b91c1c'
                    }}>
                      {(ride.status || 'active').toUpperCase()}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Tab 2: Preferences */}
      {activeTab === 'preferences' && (
        <form onSubmit={handlePreferencesSave} style={{
          background: '#fff', border: '1px solid #e2e8f0', borderRadius: '12px', padding: '24px',
          display: 'flex', flexDirection: 'column', gap: '16px'
        }}>
          <div>
            <label style={{ display: 'block', fontSize: '14px', fontWeight: '600', marginBottom: '6px' }}>Home / Pickup Location</label>
            <input
              type="text"
              placeholder="e.g. Bole Atlas, Addis Ababa"
              value={preferences.home_location || ''}
              onChange={e => setPreferences({ ...preferences, home_location: e.target.value })}
              style={{ width: '100%', padding: '10px 12px', borderRadius: '8px', border: '1px solid #cbd5e1', fontSize: '14px' }}
            />
          </div>

          <div>
            <label style={{ display: 'block', fontSize: '14px', fontWeight: '600', marginBottom: '6px' }}>Work / Destination Location</label>
            <input
              type="text"
              placeholder="e.g. Kazanchis, Addis Ababa"
              value={preferences.work_location || ''}
              onChange={e => setPreferences({ ...preferences, work_location: e.target.value })}
              style={{ width: '100%', padding: '10px 12px', borderRadius: '8px', border: '1px solid #cbd5e1', fontSize: '14px' }}
            />
          </div>

          <div>
            <label style={{ display: 'block', fontSize: '14px', fontWeight: '600', marginBottom: '6px' }}>Preferred Payment Method</label>
            <select
              value={preferences.preferred_payment_method || 'telebirr'}
              onChange={e => setPreferences({ ...preferences, preferred_payment_method: e.target.value })}
              style={{ width: '100%', padding: '10px 12px', borderRadius: '8px', border: '1px solid #cbd5e1', fontSize: '14px', background: '#fff' }}
            >
              <option value="telebirr">Telebirr</option>
              <option value="cbe_birr">CBE Birr</option>
              <option value="cash">Cash to Driver</option>
            </select>
          </div>

          <div>
            <label style={{ display: 'block', fontSize: '14px', fontWeight: '600', marginBottom: '6px' }}>Preferred Departure Window</label>
            <select
              value={preferences.preferred_departure_window || 'any'}
              onChange={e => setPreferences({ ...preferences, preferred_departure_window: e.target.value })}
              style={{ width: '100%', padding: '10px 12px', borderRadius: '8px', border: '1px solid #cbd5e1', fontSize: '14px', background: '#fff' }}
            >
              <option value="any">Any Time</option>
              <option value="morning">Morning (6:00 AM - 12:00 PM)</option>
              <option value="afternoon">Afternoon (12:00 PM - 6:00 PM)</option>
              <option value="evening">Evening (6:00 PM - 11:00 PM)</option>
            </select>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', paddingTop: '8px' }}>
            <label style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '14px', cursor: 'pointer' }}>
              <input
                type="checkbox"
                checked={preferences.notify_new_rides !== false}
                onChange={e => setPreferences({ ...preferences, notify_new_rides: e.target.checked })}
              />
              Notify me about matching new trips & seat updates
            </label>
            <label style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '14px', cursor: 'pointer' }}>
              <input
                type="checkbox"
                checked={preferences.notify_promotions !== false}
                onChange={e => setPreferences({ ...preferences, notify_promotions: e.target.checked })}
              />
              Receive promotional discounts and travel announcements
            </label>
          </div>

          <button
            type="submit"
            style={{
              marginTop: '8px', padding: '12px', background: '#006a6a', color: '#fff',
              border: 'none', borderRadius: '8px', fontWeight: '600', fontSize: '15px', cursor: 'pointer'
            }}
          >
            Save Preferences
          </button>
        </form>
      )}

      {/* Tab 3: Notifications */}
      {activeTab === 'notifications' && (
        <div>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
            <h3 style={{ margin: 0, fontSize: '18px' }}>Recent Notifications</h3>
            {unreadCount > 0 && (
              <button
                onClick={handleMarkAllRead}
                style={{ padding: '6px 12px', border: '1px solid #cbd5e1', background: '#fff', borderRadius: '6px', cursor: 'pointer', fontSize: '13px' }}
              >
                Mark All as Read
              </button>
            )}
          </div>

          {notifications.length === 0 ? (
            <div style={{ textAlign: 'center', padding: '40px 20px', background: '#f8fafc', borderRadius: '12px', color: '#64748b' }}>
              <p style={{ margin: 0, fontSize: '15px' }}>📭 No notifications yet.</p>
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
              {notifications.map(n => (
                <div
                  key={n.notification_id}
                  style={{
                    padding: '16px', borderRadius: '10px',
                    background: n.read ? '#fff' : '#f0fdfa',
                    border: n.read ? '1px solid #e2e8f0' : '1px solid #99f6e4',
                    display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: '12px'
                  }}
                >
                  <div>
                    <div style={{ fontWeight: n.read ? '600' : 'bold', color: '#0f172a', fontSize: '15px' }}>
                      {n.title}
                    </div>
                    <div style={{ color: '#334155', fontSize: '14px', marginTop: '4px' }}>
                      {n.message}
                    </div>
                    <div style={{ color: '#94a3b8', fontSize: '12px', marginTop: '6px' }}>
                      {new Date(n.created_at || n.timestamp || Date.now()).toLocaleString()}
                    </div>
                  </div>

                  {!n.read && (
                    <button
                      onClick={() => handleMarkRead(n.notification_id)}
                      style={{ padding: '4px 8px', background: '#006a6a', color: '#fff', border: 'none', borderRadius: '4px', fontSize: '12px', cursor: 'pointer' }}
                    >
                      Mark Read
                    </button>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

export default Profile;
