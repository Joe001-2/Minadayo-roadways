import React, { useEffect, useState } from 'react';
import { adminAPI } from '../api/client';
import '../styles/AdminPanel.css';

function AdminPanel() {
  const [dashboard, setDashboard] = useState(null);
  const [pendingAdmins, setPendingAdmins] = useState([]);
  const [users, setUsers] = useState([]);
  const [pricing, setPricing] = useState({ base_fare: 0, per_seat_fee: 0 });
  const [paymentMethods, setPaymentMethods] = useState([]);
  const [newMethod, setNewMethod] = useState({ name: '', provider: '', instructions: '' });
  const [tripUpdate, setTripUpdate] = useState({ trip_id: '', fare_price: '', status: 'active' });
  const [message, setMessage] = useState('');
  const [loading, setLoading] = useState(false);

  const getTelegramId = () => {
    const user = window.Telegram?.WebApp?.initDataUnsafe?.user || window.Telegram?.WebApp?.initData?.user;
    return user?.id?.toString() || '';
  };

  const loadAdminData = async () => {
    setLoading(true);
    try {
      const [dashRes, pendingRes, usersRes, pricingRes, methodsRes] = await Promise.all([
        adminAPI.getDashboard(),
        adminAPI.getPendingAdmins(),
        adminAPI.getUsers(),
        adminAPI.getPricing(),
        adminAPI.getPaymentMethods(),
      ]);
      setDashboard(dashRes.data.stats || null);
      setPendingAdmins(pendingRes.data.pending || []);
      setUsers(usersRes.data.users || []);
      setPricing(pricingRes.data.pricing || { base_fare: 0, per_seat_fee: 0 });
      setPaymentMethods(methodsRes.data.payment_methods || []);
      setMessage('Admin dashboard loaded.');
    } catch (error) {
      setMessage(error?.response?.data?.detail || 'Unable to load admin dashboard.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAdminData();
  }, []);

  const handlePricingSave = async (e) => {
    e.preventDefault();
    try {
      const response = await adminAPI.updatePricing(pricing);
      setMessage(response.data.message || 'Pricing updated.');
    } catch (error) {
      setMessage(error?.response?.data?.detail || 'Pricing update failed.');
    }
  };

  const handlePaymentSave = async (e) => {
    e.preventDefault();
    try {
      const response = await adminAPI.updatePaymentMethods(paymentMethods);
      setMessage(response.data.message || 'Payment methods updated.');
    } catch (error) {
      setMessage(error?.response?.data?.detail || 'Payment methods update failed.');
    }
  };

  const addMethod = () => {
    if (!newMethod.name || !newMethod.provider) {
      setMessage('Please enter a method name and provider.');
      return;
    }
    setPaymentMethods([...paymentMethods, { ...newMethod, is_active: true }]);
    setNewMethod({ name: '', provider: '', instructions: '' });
  };

  const approveAdmin = async (telegramId) => {
    try {
      const response = await adminAPI.approveAdmin(telegramId);
      setMessage(response.data.message || 'Admin approved.');
      loadAdminData();
    } catch (error) {
      setMessage(error?.response?.data?.detail || 'Approval failed.');
    }
  };

  const toggleBan = async (telegramId, isBanned) => {
    try {
      const response = isBanned
        ? await adminAPI.unbanUser(telegramId)
        : await adminAPI.banUser(telegramId);
      setMessage(response.data.message || 'User updated.');
      loadAdminData();
    } catch (error) {
      setMessage(error?.response?.data?.detail || 'User update failed.');
    }
  };

  const updateTrip = async (e) => {
    e.preventDefault();
    try {
      const payload = {};
      if (tripUpdate.fare_price) payload.fare_price = Number(tripUpdate.fare_price);
      if (tripUpdate.status) payload.status = tripUpdate.status;
      const response = await adminAPI.updateTrip(tripUpdate.trip_id, payload);
      setMessage(response.data.message || 'Trip updated.');
    } catch (error) {
      setMessage(error?.response?.data?.detail || 'Trip update failed.');
    }
  };

  return (
    <div className="admin-panel">
      <div className="admin-panel__header">
        <div>
          <p className="eyebrow">Operations</p>
          <h2>Administration Console</h2>
        </div>
        <span className="admin-panel__badge">{getTelegramId() ? 'Live access' : 'Preview'}</span>
      </div>

      {message && <div className="admin-panel__message">{message}</div>}
      {loading && <p>Loading dashboard…</p>}

      {dashboard && (
        <div className="stats-grid">
          <div className="stat-card"><strong>{dashboard.total_users}</strong><span>Total users</span></div>
          <div className="stat-card"><strong>{dashboard.active_trips}</strong><span>Active trips</span></div>
          <div className="stat-card"><strong>{dashboard.pending_admins}</strong><span>Pending admins</span></div>
          <div className="stat-card"><strong>{dashboard.pending_fayda}</strong><span>FAYDA pending</span></div>
        </div>
      )}

      <section className="admin-panel__section">
        <h3>Pricing control</h3>
        <form onSubmit={handlePricingSave} className="admin-panel__form">
          <label>
            Base fare
            <input type="number" value={pricing.base_fare || ''} onChange={(e) => setPricing({ ...pricing, base_fare: Number(e.target.value) })} />
          </label>
          <label>
            Per-seat fee
            <input type="number" value={pricing.per_seat_fee || ''} onChange={(e) => setPricing({ ...pricing, per_seat_fee: Number(e.target.value) })} />
          </label>
          <button type="submit">Save pricing</button>
        </form>
      </section>

      <section className="admin-panel__section">
        <h3>Payment methods</h3>
        <div className="method-form">
          <input placeholder="Method name" value={newMethod.name} onChange={(e) => setNewMethod({ ...newMethod, name: e.target.value })} />
          <input placeholder="Provider" value={newMethod.provider} onChange={(e) => setNewMethod({ ...newMethod, provider: e.target.value })} />
          <input placeholder="Instructions" value={newMethod.instructions} onChange={(e) => setNewMethod({ ...newMethod, instructions: e.target.value })} />
          <button type="button" onClick={addMethod}>Add</button>
        </div>
        <form onSubmit={handlePaymentSave} className="admin-panel__form">
          <ul className="chip-list">
            {paymentMethods.map((method, index) => (
              <li key={`${method.name}-${index}`}>
                <span>{method.name} • {method.provider}</span>
                <button type="button" onClick={() => setPaymentMethods(paymentMethods.filter((_, item) => item !== index))}>Remove</button>
              </li>
            ))}
          </ul>
          <button type="submit">Save methods</button>
        </form>
      </section>

      <section className="admin-panel__section">
        <h3>Trip management</h3>
        <form onSubmit={updateTrip} className="admin-panel__form">
          <label>
            Trip ID
            <input value={tripUpdate.trip_id} onChange={(e) => setTripUpdate({ ...tripUpdate, trip_id: e.target.value })} />
          </label>
          <label>
            New fare
            <input type="number" value={tripUpdate.fare_price} onChange={(e) => setTripUpdate({ ...tripUpdate, fare_price: e.target.value })} />
          </label>
          <label>
            Status
            <select value={tripUpdate.status} onChange={(e) => setTripUpdate({ ...tripUpdate, status: e.target.value })}>
              <option value="active">Active</option>
              <option value="cancelled">Cancelled</option>
              <option value="completed">Completed</option>
            </select>
          </label>
          <button type="submit">Update trip</button>
        </form>
      </section>

      <section className="admin-panel__section">
        <h3>Access requests</h3>
        <div className="list-block">
          {pendingAdmins.length === 0 ? <p>No pending admin requests.</p> : pendingAdmins.map((user) => (
            <div key={user.telegram_id} className="list-item">
              <strong>{user.first_name || user.telegram_id}</strong>
              <button onClick={() => approveAdmin(user.telegram_id)}>Approve</button>
            </div>
          ))}
        </div>
      </section>

      <section className="admin-panel__section">
        <h3>User moderation</h3>
        <div className="list-block">
          {users.map((user) => (
            <div key={user.telegram_id || user.uid} className="list-item">
              <div>
                <strong>{user.full_name || user.first_name || user.telegram_id || user.uid}</strong>
                <p>{user.role} • {user.is_banned ? 'Banned' : 'Active'}</p>
              </div>
              <button onClick={() => toggleBan(user.telegram_id || user.uid, user.is_banned)}>
                {user.is_banned ? 'Unban' : 'Ban'}
              </button>
            </div>
          ))}
        </div>
      </section>

      <section className="admin-panel__section">
        <h3>Targeted & Broadcast Notifications</h3>
        <form onSubmit={async (e) => {
          e.preventDefault();
          const target = e.target.target.value;
          const user_id = e.target.user_id?.value;
          const title = e.target.title.value;
          const messageText = e.target.message.value;
          try {
            const res = await adminAPI.sendNotification({ target, user_id, title, message: messageText });
            setMessage(res.data.message || 'Notification dispatched!');
            e.target.reset();
          } catch (err) {
            setMessage(err?.response?.data?.detail || 'Failed to send notification');
          }
        }} className="form-grid">
          <label>
            Target Audience
            <select name="target" defaultValue="all">
              <option value="all">Broadcast to All Users</option>
              <option value="user">Specific User ID</option>
            </select>
          </label>
          <label>
            User ID (Optional if All)
            <input type="text" name="user_id" placeholder="Firebase UID or Telegram ID" />
          </label>
          <label>
            Notification Title
            <input type="text" name="title" placeholder="e.g. Schedule Update" required />
          </label>
          <label>
            Notification Message
            <textarea name="message" placeholder="Message content..." rows="3" required style={{ width: '100%', padding: '8px', borderRadius: '4px' }} />
          </label>
          <button type="submit">Dispatch Notification</button>
        </form>
      </section>
    </div>
  );
}

export default AdminPanel;

