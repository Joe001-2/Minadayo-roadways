class Receipt {
  final String receiptId;
  final String rideId;
  final String userTelegramId;
  final String receiptImageUrl;
  final double amount;
  final String paymentMethod;
  final bool verified;
  final String createdAt;
  final String? verificationNotes;

  const Receipt({
    required this.receiptId,
    required this.rideId,
    required this.userTelegramId,
    required this.receiptImageUrl,
    required this.amount,
    required this.paymentMethod,
    required this.verified,
    required this.createdAt,
    this.verificationNotes,
  });

  factory Receipt.fromJson(Map<String, dynamic> json) {
    return Receipt(
      receiptId: json['receipt_id'] as String,
      rideId: json['ride_id'] as String,
      userTelegramId: json['user_telegram_id'] as String,
      receiptImageUrl: json['receipt_image_url'] as String,
      amount: (json['amount'] as num).toDouble(),
      paymentMethod: json['payment_method'] as String,
      verified: json['verified'] as bool,
      createdAt: json['created_at'] as String,
      verificationNotes: json['verification_notes'] as String?,
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'receipt_id': receiptId,
      'ride_id': rideId,
      'user_telegram_id': userTelegramId,
      'receipt_image_url': receiptImageUrl,
      'amount': amount,
      'payment_method': paymentMethod,
      'verified': verified,
      'created_at': createdAt,
      if (verificationNotes != null) 'verification_notes': verificationNotes,
    };
  }

  String get receiptCode => receiptId.substring(0, 8).toUpperCase();
}

class DigitalReceipt {
  final String receiptId;
  final String receiptCode;
  final String rideId;
  final String userId;
  final double amount;
  final String paymentMethod;
  final bool verified;
  final String createdAt;
  final String? qrData;
  final String message;

  const DigitalReceipt({
    required this.receiptId,
    required this.receiptCode,
    required this.rideId,
    required this.userId,
    required this.amount,
    required this.paymentMethod,
    required this.verified,
    required this.createdAt,
    this.qrData,
    required this.message,
  });

  factory DigitalReceipt.fromJson(Map<String, dynamic> json) {
    return DigitalReceipt(
      receiptId: json['receipt_id'] as String,
      receiptCode: json['receipt_code'] as String,
      rideId: json['ride_id'] as String,
      userId: json['user_id'] as String,
      amount: (json['amount'] as num).toDouble(),
      paymentMethod: json['payment_method'] as String,
      verified: json['verified'] as bool,
      createdAt: json['created_at'] as String,
      qrData: json['qr_data'] as String?,
      message: json['message'] as String,
    );
  }
}
