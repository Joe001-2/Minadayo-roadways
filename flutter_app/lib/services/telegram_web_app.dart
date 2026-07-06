@JS('Telegram.WebApp')
library telegram_web_app;

import 'package:js/js.dart';

@JS('initDataUnsafe')
external dynamic get initDataUnsafe;

@JS('version')
external String get version;

@JS('HapticFeedback')
external dynamic get hapticFeedback;

@JS('MainButton')
external dynamic get mainButton;

@JS('BackButton')
external dynamic get backButton;

class TelegramUser {
  final String? id;
  final String? firstName;
  final String? lastName;
  final String? username;
  final String? phoneNumber;
  final String? photoUrl;

  TelegramUser({
    this.id,
    this.firstName,
    this.lastName,
    this.username,
    this.phoneNumber,
    this.photoUrl,
  });

  factory TelegramUser.fromJson(Map<String, dynamic> json) {
    return TelegramUser(
      id: json['id']?.toString(),
      firstName: json['first_name'] as String?,
      lastName: json['last_name'] as String?,
      username: json['username'] as String?,
      phoneNumber: json['phone_number'] as String?,
      photoUrl: json['photo_url'] as String?,
    );
  }

  String? get telegramId => id;
}

class TelegramWebApp {
  TelegramUser? _user;

  TelegramUser? get user => _user;

  bool get isTelegramWebApp {
    try {
      return initDataUnsafe != null && initDataUnsafe['user'] != null;
    } catch (_) {
      return false;
    }
  }

  void init() {
    if (isTelegramWebApp) {
      final userMap = initDataUnsafe['user'] as Map<String, dynamic>?;
      if (userMap != null) {
        _user = TelegramUser.fromJson(userMap);
      }
    }
  }

  void hapticImpact() {
    try {
      hapticFeedback?.impactOccurred('medium');
    } catch (_) {}
  }

  void showAlert(String message) {
    try {
      // Bridge to actual Telegram Web App
      // In production, this would call the actual methods
    } catch (_) {}
  }
}
