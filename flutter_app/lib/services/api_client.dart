import 'package:dio/dio.dart';
import 'package:flutter_dotenv/flutter_dotenv.dart';
import 'package:minadayo_roadways/models/trip.dart';
import 'package:minadayo_roadways/models/booking.dart';
import 'package:minadayo_roadways/services/telegram_web_app.dart';

class ApiClient {
  static final ApiClient _instance = ApiClient._internal();
  factory ApiClient() => _instance;

  ApiClient._internal() {
    _dio = Dio(BaseOptions(
      baseUrl: dotenv.env['API_BASE_URL'] ?? 'http://localhost:8000/api/v1',
      connectTimeout: const Duration(seconds: 30),
      receiveTimeout: const Duration(seconds: 30),
      headers: {'Content-Type': 'application/json'},
    ));

    _dio.interceptors.add(InterceptorsWrapper(
      onRequest: (options, handler) {
        final telegramUser = TelegramWebApp().user;
        if (telegramUser != null && telegramUser.telegramId != null) {
          options.headers['X-User-ID'] = telegramUser.telegramId!;
        }
        return handler.next(options);
      },
    ));
  }

  late final Dio _dio;
  Dio get dio => _dio;

  Future<List<Trip>> getActiveTrips() async {
    try {
      final response = await _dio.get('/trips');
      final tripsJson = response.data['trips'] as List<dynamic>;
      return tripsJson.map((e) => Trip.fromJson(e as Map<String, dynamic>)).toList();
    } on DioException catch (e) {
      throw _handleError(e);
    }
  }

  Future<List<Trip>> searchTrips(String destination, {String? date}) async {
    try {
      final encoded = Uri.encodeComponent(destination);
      final response = await _dio.get('/trips/search/$encoded');
      var tripsJson = response.data['trips'] as List<dynamic>;
      if (date != null && date.isNotEmpty) {
        tripsJson = tripsJson.where((t) {
          final tripDate = t['departure_date']?.toString() ?? '';
          return tripDate.contains(date) || tripDate == date;
        }).toList();
      }
      return tripsJson.map((e) => Trip.fromJson(e as Map<String, dynamic>)).toList();
    } on DioException catch (e) {
      throw _handleError(e);
    }
  }

  Future<Trip> getTripDetails(String tripId) async {
    try {
      final response = await _dio.get('/trips/$tripId');
      return Trip.fromJson(response.data['trip'] as Map<String, dynamic>);
    } on DioException catch (e) {
      throw _handleError(e);
    }
  }

  Future<Map<String, dynamic>> createBooking(String userId, Map<String, dynamic> bookingData) async {
    try {
      final response = await _dio.post(
        '/bookings',
        data: bookingData,
        queryParameters: {'user_telegram_id': userId},
      );
      return response.data as Map<String, dynamic>;
    } on DioException catch (e) {
      throw _handleError(e);
    }
  }

  Future<Map<String, dynamic>> initiatePayment(String bookingId, String telebirrPhone, double amount) async {
    try {
      final response = await _dio.post(
        '/bookings/$bookingId/pay',
        data: {
          'telebirr_phone': telebirrPhone,
          'amount': amount,
        },
        queryParameters: {'booking_id': bookingId},
      );
      return response.data as Map<String, dynamic>;
    } on DioException catch (e) {
      throw _handleError(e);
    }
  }

  Future<Map<String, dynamic>> confirmPayment(String bookingId, String transactionId) async {
    try {
      final response = await _dio.post(
        '/bookings/$bookingId/confirm',
        queryParameters: {'telebirr_transaction_id': transactionId},
      );
      return response.data as Map<String, dynamic>;
    } on DioException catch (e) {
      throw _handleError(e);
    }
  }

  Future<Ticket> getTicket(String ticketCode) async {
    try {
      final response = await _dio.get('/tickets/$ticketCode');
      return Ticket.fromJson(response.data['ticket'] as Map<String, dynamic>);
    } on DioException catch (e) {
      throw _handleError(e);
    }
  }

  Future<Map<String, dynamic>> getUserBookings(String userId) async {
    try {
      final response = await _dio.get('/users/$userId/bookings');
      return response.data as Map<String, dynamic>;
    } on DioException catch (e) {
      throw _handleError(e);
    }
  }

  Future<Map<String, dynamic>> cancelBooking(String bookingId, String userId) async {
    try {
      final response = await _dio.post(
        '/bookings/$bookingId/cancel',
        queryParameters: {'user_telegram_id': userId},
      );
      return response.data as Map<String, dynamic>;
    } on DioException catch (e) {
      throw _handleError(e);
    }
  }

  String _handleError(DioException e) {
    if (e.response != null) {
      final data = e.response?.data;
      if (data is Map && data.containsKey('detail')) return data['detail'] as String;
      return 'Server error (${e.response?.statusCode})';
    }
    return 'Network error: ${e.message}';
  }
}
