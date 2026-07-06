import 'package:flutter/material.dart';

class Booking {
  final String bookingId;
  final String tripId;
  final String userTelegramId;
  final int seatsBooked;
  final double totalAmount;
  final String paymentMethod;
  final String telebirrPhone;
  final String telebirrTransactionId;
  final String paymentStatus;
  final String bookingStatus;
  final String ticketCode;
  final String ticketUrl;
  final String createdAt;
  final String paidAt;

  const Booking({
    required this.bookingId,
    required this.tripId,
    required this.userTelegramId,
    required this.seatsBooked,
    required this.totalAmount,
    this.paymentMethod = 'telebirr',
    this.telebirrPhone = '',
    this.telebirrTransactionId = '',
    this.paymentStatus = 'pending',
    this.bookingStatus = 'pending',
    this.ticketCode = '',
    this.ticketUrl = '',
    required this.createdAt,
    this.paidAt = '',
  });

  factory Booking.fromJson(Map<String, dynamic> json) {
    return Booking(
      bookingId: json['booking_id'] ?? json['bookingId'] ?? '',
      tripId: json['trip_id'] ?? json['tripId'] ?? '',
      userTelegramId: json['user_telegram_id'] ?? json['userTelegramId'] ?? '',
      seatsBooked: json['seats_booked'] ?? 1,
      totalAmount: (json['total_amount'] ?? 0).toDouble(),
      paymentMethod: json['payment_method'] ?? 'telebirr',
      telebirrPhone: json['telebirr_phone'] ?? '',
      telebirrTransactionId: json['telebirr_transaction_id'] ?? '',
      paymentStatus: json['payment_status'] ?? 'pending',
      bookingStatus: json['booking_status'] ?? 'pending',
      ticketCode: json['ticket_code'] ?? '',
      ticketUrl: json['ticket_url'] ?? '',
      createdAt: json['created_at'] ?? '',
      paidAt: json['paid_at'] ?? '',
    );
  }

  Map<String, dynamic> toJson() => {
    'booking_id': bookingId,
    'trip_id': tripId,
    'user_telegram_id': userTelegramId,
    'seats_booked': seatsBooked,
    'total_amount': totalAmount,
    'payment_method': paymentMethod,
    'telebirr_phone': telebirrPhone,
    'telebirr_transaction_id': telebirrTransactionId,
    'payment_status': paymentStatus,
    'booking_status': bookingStatus,
    'ticket_code': ticketCode,
    'ticket_url': ticketUrl,
    'created_at': createdAt,
    'paid_at': paidAt,
  };
}

class Ticket {
  final String ticketCode;
  final String bookingId;
  final String tripId;
  final String origin;
  final String destination;
  final String departureDate;
  final String departureTime;
  final String arrivalTime;
  final double farePrice;
  final int seatsBooked;
  final double totalAmount;
  final String driverName;
  final String driverPhone;
  final String vehicleInfo;
  final String paymentStatus;
  final String bookingStatus;
  final String createdAt;
  final String passengerName;
  final String passengerPhone;
  final String ticketId;

  const Ticket({
    required this.ticketCode,
    required this.bookingId,
    required this.tripId,
    required this.origin,
    required this.destination,
    required this.departureDate,
    required this.departureTime,
    this.arrivalTime = '',
    required this.farePrice,
    required this.seatsBooked,
    required this.totalAmount,
    required this.driverName,
    required this.driverPhone,
    this.vehicleInfo = '',
    required this.paymentStatus,
    required this.bookingStatus,
    required this.createdAt,
    required this.passengerName,
    required this.passengerPhone,
    required this.ticketId,
  });

  factory Ticket.fromJson(Map<String, dynamic> json) {
    return Ticket(
      ticketCode: json['ticket_code'] ?? json['ticketCode'] ?? '',
      bookingId: json['booking_id'] ?? json['bookingId'] ?? '',
      tripId: json['trip_id'] ?? json['tripId'] ?? '',
      origin: json['origin'] ?? '',
      destination: json['destination'] ?? '',
      departureDate: json['departure_date'] ?? '',
      departureTime: json['departure_time'] ?? '',
      arrivalTime: json['arrival_time'] ?? '',
      farePrice: (json['fare_price'] ?? 0).toDouble(),
      seatsBooked: json['seats_booked'] ?? 1,
      totalAmount: (json['total_amount'] ?? 0).toDouble(),
      driverName: json['driver_name'] ?? '',
      driverPhone: json['driver_phone'] ?? '',
      vehicleInfo: json['vehicle_info'] ?? '',
      paymentStatus: json['payment_status'] ?? 'pending',
      bookingStatus: json['booking_status'] ?? 'pending',
      createdAt: json['created_at'] ?? '',
      passengerName: json['passenger_name'] ?? '',
      passengerPhone: json['passenger_phone'] ?? '',
      ticketId: json['ticket_id'] ?? json['ticketId'] ?? '',
    );
  }
}
