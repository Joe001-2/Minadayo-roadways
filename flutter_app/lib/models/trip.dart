import 'package:flutter/material.dart';
import 'package:minadayo_roadways/constants/app_constants.dart';

class Trip {
  final String tripId;
  final String origin;
  final String destination;
  final String departureDate;
  final String departureTime;
  final String arrivalTime;
  final double farePrice;
  final int totalSeats;
  final int availableSeats;
  final String vehicleInfo;
  final String driverName;
  final String driverPhone;
  final String notes;
  final String status;
  final String createdAt;

  const Trip({
    required this.tripId,
    required this.origin,
    required this.destination,
    required this.departureDate,
    required this.departureTime,
    this.arrivalTime = '',
    required this.farePrice,
    required this.totalSeats,
    required this.availableSeats,
    this.vehicleInfo = '',
    required this.driverName,
    required this.driverPhone,
    this.notes = '',
    required this.status,
    required this.createdAt,
  });

  factory Trip.fromJson(Map<String, dynamic> json) {
    return Trip(
      tripId: json['trip_id'] ?? json['tripId'] ?? '',
      origin: json['origin'] ?? '',
      destination: json['destination'] ?? '',
      departureDate: json['departure_date'] ?? '',
      departureTime: json['departure_time'] ?? '',
      arrivalTime: json['arrival_time'] ?? '',
      farePrice: (json['fare_price'] ?? 0).toDouble(),
      totalSeats: json['total_seats'] ?? 0,
      availableSeats: json['available_seats'] ?? 0,
      vehicleInfo: json['vehicle_info'] ?? '',
      driverName: json['driver_name'] ?? '',
      driverPhone: json['driver_phone'] ?? '',
      notes: json['notes'] ?? '',
      status: json['status'] ?? 'active',
      createdAt: json['created_at'] ?? '',
    );
  }

  Map<String, dynamic> toJson() => {
    'trip_id': tripId,
    'origin': origin,
    'destination': destination,
    'departure_date': departureDate,
    'departure_time': departureTime,
    'arrival_time': arrivalTime,
    'fare_price': farePrice,
    'total_seats': totalSeats,
    'available_seats': availableSeats,
    'vehicle_info': vehicleInfo,
    'driver_name': driverName,
    'driver_phone': driverPhone,
    'notes': notes,
    'status': status,
    'created_at': createdAt,
  };
}
