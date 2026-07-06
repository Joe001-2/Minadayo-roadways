class AppConstants {
  static const String apiBaseUrl = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: 'http://localhost:8000/api/v1',
  );
  static const String appName = 'Minadayo Roadways';
  static const String appVersion = '1.0.0';

  static const int maxPassengers = 4;
  static const int rideSearchLimit = 10;

  static const Duration rideMatchTimeWindow = Duration(minutes: 30);

  static const Map<String, String> paymentMethods = {
    'cash': 'Cash',
    'bank_transfer': 'Bank Transfer',
    'mobile_money': 'Mobile Money',
    'digital_wallet': 'Digital Wallet',
    'other': 'Other',
  };

  static const Map<String, String> rideStatusLabels = {
    'pending': 'Pending',
    'confirmed': 'Confirmed',
    'completed': 'Completed',
    'cancelled': 'Cancelled',
  };
}
