import 'package:minadayo_roadways/constants/app_constants.dart';

class User {
  final String telegramId;
  final String firstName;
  final String? lastName;
  final String? username;
  final String? phoneNumber;
  final String createdAt;
  final int ridesCompleted;
  final double rating;

  const User({
    required this.telegramId,
    required this.firstName,
    this.lastName,
    this.username,
    this.phoneNumber,
    required this.createdAt,
    required this.ridesCompleted,
    required this.rating,
  });

  factory User.fromJson(Map<String, dynamic> json) {
    return User(
      telegramId: json['telegram_id'] as String,
      firstName: json['first_name'] as String,
      lastName: json['last_name'] as String?,
      username: json['username'] as String?,
      phoneNumber: json['phone_number'] as String?,
      createdAt: json['created_at'] as String,
      ridesCompleted: json['rides_completed'] as int? ?? 0,
      rating: (json['rating'] as num?)?.toDouble() ?? 0.0,
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'telegram_id': telegramId,
      'first_name': firstName,
      if (lastName != null) 'last_name': lastName,
      if (username != null) 'username': username,
      if (phoneNumber != null) 'phone_number': phoneNumber,
      'created_at': createdAt,
      'rides_completed': ridesCompleted,
      'rating': rating,
    };
  }
}
