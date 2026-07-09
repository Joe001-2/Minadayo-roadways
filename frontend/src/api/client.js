import axios from 'axios';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000/api/v1';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Add telegram user ID to all requests
api.interceptors.request.use((config) => {
  const userId = window.Telegram?.WebApp?.initData?.user?.id;
  if (userId) {
    config.headers['X-User-ID'] = userId;
  }
  return config;
});

export const userAPI = {
  register: (userData) => api.post('/users/register', userData),
  getProfile: (telegramId) => api.get(`/users/${telegramId}/profile`),
  updatePhone: (telegramId, phoneNumber) => api.put(`/users/${telegramId}/phone?phone_number=${phoneNumber}`),
  updateProfile: (telegramId, profileData) => api.put(`/users/${telegramId}/profile`, profileData),
  submitFaydaId: (telegramId, faydaIdUrl) => api.post(`/users/${telegramId}/fayda_id`, { fayda_id_url: faydaIdUrl }),
  requestAdmin: (telegramId) => api.post('/users/request_admin', { telegram_id: telegramId }),
};

export const adminAPI = {
  getDashboard: () => api.get('/admin/dashboard'),
  getPendingAdmins: () => api.get('/admin/pending_admins'),
  getUsers: () => api.get('/users/all/list'),
  approveAdmin: (telegramId) => api.post(`/users/approve_admin/${telegramId}`),
  banUser: (telegramId) => api.post(`/users/${telegramId}/ban`),
  unbanUser: (telegramId) => api.post(`/users/${telegramId}/unban`),
  getPricing: () => api.get('/admin/config/pricing'),
  updatePricing: (pricing) => api.put('/admin/config/pricing', pricing),
  getPaymentMethods: () => api.get('/admin/payment_methods'),
  updatePaymentMethods: (methods) => api.put('/admin/payment_methods', methods),
  updateTrip: (tripId, updates) => api.put(`/trips/${tripId}`, updates),
};

export const rideAPI = {
  createRide: (telegramId, rideData) => api.post(`/rides/create?telegram_id=${telegramId}`, rideData),
  joinRide: (rideId, telegramId) => api.post(`/rides/join/${rideId}?telegram_id=${telegramId}`),
  getRideDetails: (rideId) => api.get(`/rides/${rideId}`),
  searchRides: (destination, departureTime) => 
    api.get(`/rides/search/${destination}?departure_time=${departureTime}`),
  cancelRide: (rideId, telegramId) => api.post(`/rides/${rideId}/cancel?telegram_id=${telegramId}`),
  completeRide: (rideId, telegramId) => api.post(`/rides/${rideId}/complete?telegram_id=${telegramId}`),
};

export const receiptAPI = {
  submitReceipt: (rideId, telegramId, receiptData) =>
    api.post(`/receipts/submit?ride_id=${rideId}&telegram_id=${telegramId}`, receiptData),
  getReceipt: (receiptId) => api.get(`/receipts/${receiptId}`),
  verifyReceipt: (receiptId, adminId, verified, notes) =>
    api.post(`/receipts/${receiptId}/verify?verified=${verified}&admin_telegram_id=${adminId}&notes=${notes}`),
  getRideReceipts: (rideId) => api.get(`/receipts/ride/${rideId}/all`),
  getDigitalReceipt: (receiptId, rideId, telegramId) =>
    api.get(`/receipts/${receiptId}/digital?ride_id=${rideId}&telegram_id=${telegramId}`),
};

export default api;
