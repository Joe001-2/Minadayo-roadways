import axios from 'axios';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000/api/v1';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor: Attach Bearer token and Telegram initData
api.interceptors.request.use(async (config) => {
  // 1. Check for Firebase Auth Token
  let token = localStorage.getItem('md_firebase_id_token');
  if (window.FirebaseAuth && typeof window.FirebaseAuth.getIdToken === 'function') {
    try {
      const liveToken = await window.FirebaseAuth.getIdToken();
      if (liveToken) token = liveToken;
    } catch (e) {}
  }
  if (token) {
    config.headers['Authorization'] = `Bearer ${token}`;
  }

  // 2. Attach Telegram WebApp initData if running in Telegram
  const tgInitData = window.Telegram?.WebApp?.initData;
  if (tgInitData) {
    config.headers['X-Telegram-Init-Data'] = tgInitData;
  }

  return config;
}, (error) => Promise.reject(error));

// Response interceptor: Auto token refresh on 401
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;
    if (error.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true;
      try {
        if (window.FirebaseAuth && typeof window.FirebaseAuth.getIdToken === 'function') {
          const freshToken = await window.FirebaseAuth.getIdToken(true);
          if (freshToken) {
            originalRequest.headers['Authorization'] = `Bearer ${freshToken}`;
            return api(originalRequest);
          }
        }
      } catch (refreshErr) {
        console.warn('Token auto-refresh failed:', refreshErr);
      }
    }
    return Promise.reject(error);
  }
);

export const userAPI = {
  // Session & Auth
  getMySession: () => api.get('/users/session/me'),
  syncAuth: (profileData) => api.post('/users/auth/sync', profileData),

  // Canonical /me endpoints
  getMyProfile: () => api.get('/users/me/profile'),
  updateMyProfile: (profileData) => api.put('/users/me/profile', profileData),
  getMyPreferences: () => api.get('/users/me/preferences'),
  updateMyPreferences: (preferences) => api.put('/users/me/preferences', preferences),
  getMyRides: (status = '', limit = 50, cursor = '') => {
    let url = `/users/me/rides?limit=${limit}`;
    if (status) url += `&status=${status}`;
    if (cursor) url += `&cursor=${cursor}`;
    return api.get(url);
  },
  getMyBookings: () => api.get('/users/me/bookings'),
  getMyNotifications: () => api.get('/users/me/notifications'),
  markNotificationsRead: (notificationId = null, markAll = false) =>
    api.post('/users/me/notifications/read', { notification_id: notificationId, all: markAll }),

  // Legacy/path-based guarded endpoints
  getProfile: (userId) => api.get(`/users/${userId}/profile`),
  updateProfile: (userId, profileData) => api.put(`/users/${userId}/profile`, profileData),
  updatePhone: (userId, phoneNumber) => api.put(`/users/${userId}/phone?phone_number=${phoneNumber}`),
  submitFaydaId: (userId, faydaIdUrl) => api.post(`/users/${userId}/fayda_id`, { fayda_id_url: faydaIdUrl }),
  verifyAndSaveFayda: (userId, data) => api.post(`/users/${userId}/fayda/verify_and_save`, data),
  requestAdmin: () => api.post('/users/request_admin'),
};

export const adminAPI = {
  getDashboard: () => api.get('/admin/dashboard'),
  getPendingAdmins: () => api.get('/admin/pending_admins'),
  getUsers: () => api.get('/users/all/list'),
  approveAdmin: (userId) => api.post(`/users/approve_admin/${userId}`),
  revokeAdmin: (userId) => api.post(`/users/revoke_admin/${userId}`),
  banUser: (userId) => api.post(`/users/${userId}/ban`),
  unbanUser: (userId) => api.post(`/users/${userId}/unban`),
  getPricing: () => api.get('/admin/config/pricing'),
  updatePricing: (pricing) => api.put('/admin/config/pricing', pricing),
  getPaymentMethods: () => api.get('/admin/payment_methods'),
  updatePaymentMethods: (methods) => api.put('/admin/payment_methods', methods),
  updateTrip: (tripId, updates) => api.put(`/trips/${tripId}`, updates),
  sendNotification: (notificationData) => api.post('/admin/notifications', notificationData),
};

export const rideAPI = {
  createRide: (rideData) => api.post('/rides/create', rideData),
  joinRide: (rideId) => api.post(`/rides/join/${rideId}`),
  getRideDetails: (rideId) => api.get(`/rides/${rideId}`),
  searchRides: (destination, departureTime) =>
    api.get(`/rides/search/${destination}?departure_time=${departureTime}`),
  cancelRide: (rideId) => api.post(`/rides/${rideId}/cancel`),
  completeRide: (rideId) => api.post(`/rides/${rideId}/complete`),
};

export const bookingAPI = {
  createBooking: (bookingData) => api.post('/bookings', bookingData),
  getBooking: (bookingId) => api.get(`/bookings/${bookingId}`),
  cancelBooking: (bookingId) => api.post(`/bookings/${bookingId}/cancel`),
  payBooking: (bookingId, payData) => api.post(`/bookings/${bookingId}/pay`, payData),
  confirmPayment: (bookingId, transactionId) =>
    api.post(`/bookings/${bookingId}/confirm?telebirr_transaction_id=${transactionId}`),
  getMyTickets: () => api.get('/tickets/my'),
  getTicket: (ticketCode) => api.get(`/tickets/${ticketCode}`),
  generateTicket: (bookingId) => api.post(`/tickets/${bookingId}/generate`),
};

export const receiptAPI = {
  submitReceipt: (rideId, receiptData) =>
    api.post(`/receipts/submit?ride_id=${rideId}`, receiptData),
  getReceipt: (receiptId) => api.get(`/receipts/${receiptId}`),
  verifyReceipt: (receiptId, verified, notes = '') =>
    api.post(`/receipts/${receiptId}/verify?verified=${verified}&notes=${notes}`),
  getRideReceipts: (rideId) => api.get(`/receipts/ride/${rideId}/all`),
  getDigitalReceipt: (receiptId, rideId) =>
    api.get(`/receipts/${receiptId}/digital?ride_id=${rideId}`),
};

export default api;
