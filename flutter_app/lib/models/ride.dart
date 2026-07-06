class Ride {
  final String rideId;
  final String creatorTelegramId;
  final String origin;
  final String destination;
  final String departureTime;
  final List<String> passengers;
  final int maxPassengers;
  final String status;
  final String createdAt;
  final String? notes;
  final int? availableSeats;
  final List<User>? passengerDetails;

  const Ride({
    required this.rideId,
    required this.creatorTelegramId,
    required this.origin,
    required this.destination,
    required this.departureTime,
    required this.passengers,
    required this.maxPassengers,
    required this.status,
    required this.createdAt,
    this.notes,
    this.availableSeats,
    this.passengerDetails,
  });

  factory Ride.fromJson(Map<String, dynamic> json) {
    return Ride(
      rideId: json['ride_id'] as String,
      creatorTelegramId: json['creator_telegram_id'] as String,
      origin: json['origin'] as String,
      destination: json['destination'] as String,
      departureTime: json['departure_time'] as String,
      passengers: List<String>.from(json['passengers'] as List<dynamic>),
      maxPassengers: json['max_passengers'] as int,
      status: json['status'] as String,
      createdAt: json['created_at'] as String,
      notes: json['notes'] as String?,
      availableSeats: json['available_seats'] as int?,
      passengerDetails: json['passenger_details'] != null
          ? (json['passenger_details'] as List<dynamic>)
              .map((e) => User.fromJson(e as Map<String, dynamic>))
              .toList()
          : null,
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'ride_id': rideId,
      'creator_telegram_id': creatorTelegramId,
      'origin': origin,
      'destination': destination,
      'departure_time': departureTime,
      'passengers': passengers,
      'max_passengers': maxPassengers,
      'status': status,
      'created_at': createdAt,
      if (notes != null) 'notes': notes,
    };
  }
}
