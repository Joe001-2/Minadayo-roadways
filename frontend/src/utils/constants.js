export const RIDE_STATUS = {
  PENDING: 'pending',
  CONFIRMED: 'confirmed',
  IN_PROGRESS: 'in_progress',
  COMPLETED: 'completed',
  CANCELLED: 'cancelled',
};

export const PAYMENT_METHODS = {
  CASH: 'cash',
  BANK_TRANSFER: 'bank_transfer',
  MOBILE_MONEY: 'mobile_money',
  DIGITAL_WALLET: 'digital_wallet',
  OTHER: 'other',
};

export const formatDate = (dateString) => {
  return new Date(dateString).toLocaleDateString('en-US', {
    weekday: 'short',
    month: 'short',
    day: 'numeric',
  });
};

export const formatTime = (dateString) => {
  return new Date(dateString).toLocaleTimeString('en-US', {
    hour: '2-digit',
    minute: '2-digit',
  });
};

export const getTimeUntilDeparture = (departureTime) => {
  const now = new Date();
  const departure = new Date(departureTime);
  const diffMs = departure - now;
  const diffMins = Math.floor(diffMs / 60000);
  
  if (diffMins < 0) return 'Departed';
  if (diffMins < 60) return `${diffMins} min`;
  
  const hours = Math.floor(diffMins / 60);
  const mins = diffMins % 60;
  return `${hours}h ${mins}m`;
};
