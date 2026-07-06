import 'package:flutter/material.dart';
import 'package:minadayo_roadways/models/trip.dart';
import 'package:minadayo_roadways/models/booking.dart';
import 'package:minadayo_roadways/services/api_client.dart';
import 'package:minadayo_roadways/services/telegram_web_app.dart';
import 'package:intl/intl.dart';
import 'ticket_screen.dart';

class BookingScreen extends StatefulWidget {
  final Trip trip;
  final String userId;
  const BookingScreen({super.key, required this.trip, required this.userId});

  @override
  State<BookingScreen> createState() => _BookingScreenState();
}

class _BookingScreenState extends State<BookingScreen> {
  final ApiClient _api = ApiClient();
  final TelegramWebApp _telegram = TelegramWebApp();
  int _seats = 1;
  final TextEditingController _phoneController = TextEditingController();
  bool _isSubmitting = false;

  @override
  void initState() {
    super.initState();
    final user = _telegram.user;
    if (user != null && user.phoneNumber != null && user.phoneNumber!.isNotEmpty) {
      _phoneController.text = user.phoneNumber!;
    }
  }

  double get totalAmount => _seats * widget.trip.farePrice;

  Future<void> _submitBooking() async {
    if (_phoneController.text.trim().length < 10) {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Enter a valid TeleBirr phone number')));
      return;
    }
    if (_seats > widget.trip.availableSeats) {
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Only ${widget.trip.availableSeats} seats available')));
      return;
    }

    setState(() => _isSubmitting = true);
    try {
      final response = await _api.createBooking(widget.userId, {
        'trip_id': widget.trip.tripId,
        'seats_booked': _seats,
        'telebirr_phone': _phoneController.text.trim(),
      });
      final booking = Booking.fromJson(response['booking'] ?? response);
      if (!mounted) return;
      _showPaymentSheet(booking);
    } catch (e) {
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(e.toString().replaceAll('Exception: ', ''))));
    } finally {
      setState(() => _isSubmitting = false);
    }
  }

  Future<void> _showPaymentSheet(Booking booking) async {
    await showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      builder: (ctx) => _PaymentSheet(booking: booking, trip: widget.trip, api: _api, userId: widget.userId),
    );
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);

    return Scaffold(
      appBar: AppBar(title: const Text('Book Seats'), backgroundColor: theme.colorScheme.primary, foregroundColor: Colors.white),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Container(
            padding: const EdgeInsets.all(16),
            decoration: BoxDecoration(color: theme.colorScheme.primaryContainer, borderRadius: BorderRadius.circular(12)),
            child: Row(children: [
              const Icon(Icons.directions_car, size: 32),
              const SizedBox(width: 12),
              Expanded(
                child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  Text('${widget.trip.origin} → ${widget.trip.destination}', style: const TextStyle(fontWeight: FontWeight.w600)),
                  const SizedBox(height: 4),
                  Text('${widget.trip.departureDate}  ${widget.trip.departureTime}', style: TextStyle(color: Colors.grey[700])),
                ]),
              ),
            ]),
          ),
          const SizedBox(height: 24),
          Row(mainAxisAlignment: MainAxisAlignment.spaceBetween, children: [
            const Text('Seats', style: TextStyle(fontSize: 16, fontWeight: FontWeight.w600)),
            Text('${widget.trip.availableSeats} available', style: TextStyle(color: Colors.grey[600])),
          ]),
          const SizedBox(height: 8),
          Slider(
            value: _seats.toDouble(),
            min: 1.0,
            max: max(1.0, widget.trip.availableSeats.toDouble()),
            divisions: widget.trip.availableSeats > 1 ? widget.trip.availableSeats - 1 : null,
            label: '$_seats',
            onChanged: (v) => setState(() => _seats = v.toInt()),
          ),
          const SizedBox(height: 16),
          TextField(
            controller: _phoneController,
            keyboardType: TextInputType.phone,
            decoration: const InputDecoration(
              labelText: 'Your TeleBirr Phone',
              hintText: '09XXXXXXXX',
              prefixIcon: Icon(Icons.phone_android),
              border: OutlineInputBorder(),
            ),
          ),
          const SizedBox(height: 16),
          Container(
            width: double.infinity,
            padding: const EdgeInsets.all(16),
            decoration: BoxDecoration(color: Colors.grey[50], borderRadius: BorderRadius.circular(12), border: Border.all(color: Colors.grey[300]!)),
            child: Row(mainAxisAlignment: MainAxisAlignment.spaceBetween, children: [
              Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text('${_seats} seat(s) × ${NumberFormat.currency(symbol: '', decimalDigits: 0).format(widget.trip.farePrice)} ETB', style: const TextStyle(fontSize: 14)),
                Text('Phone pay to ${widget.trip.driverName}', style: TextStyle(fontSize: 12, color: Colors.grey[600])),
              ]),
              Text(NumberFormat.currency(symbol: '', decimalDigits: 0).format(totalAmount), style: const TextStyle(fontSize: 20, fontWeight: FontWeight.bold, color: Color(0xFF667eea))),
            ]),
          ),
          const SizedBox(height: 24),
          SizedBox(
            width: double.infinity,
            child: ElevatedButton(
              onPressed: _isSubmitting ? null : _submitBooking,
              style: ElevatedButton(primary: theme.colorScheme.primary, onPrimary: Colors.white).style?.copyWith(
                backgroundColor: WidgetStatePropertyAll(const Color(0xFF23a55a)), foregroundColor: WidgetStatePropertyAll(Colors.white), padding: WidgetStatePropertyAll(const EdgeInsets.symmetric(vertical: 16)),
              ),
              child: _isSubmitting ? const SizedBox(height: 20, width: 20, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white)) : Text('Pay ${NumberFormat.currency(symbol: '', decimalDigits: 0).format(totalAmount)} ETB via TeleBirr', style: const TextStyle(fontSize: 16)),
            ),
          ),
          const SizedBox(height: 32),
        ]),
      ),
    );
  }
}

class _PaymentSheet extends StatefulWidget {
  final Booking booking;
  final Trip trip;
  final ApiClient api;
  final String userId;
  const _PaymentSheet({required this.booking, required this.trip, required this.api, required this.userId});

  @override
  State<_PaymentSheet> createState() => _PaymentSheetState();
}

class _PaymentSheetState extends State<_PaymentSheet> {
  final TextEditingController _txnController = TextEditingController();
  bool _confirming = false;

  Future<void> _confirmPaid() async {
    if (_txnController.text.trim().isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Enter your TeleBirr transaction ID from SMS')));
      return;
    }
    setState(() => _confirming = true);
    try {
      final res = await widget.api.confirmPayment(widget.booking.bookingId, _txnController.text.trim());
      final updated = Booking.fromJson(res['booking'] ?? res);
      if (!mounted) return;
      Navigator.pop(context);
      Navigator.push(context, MaterialPageRoute(builder: (_) => TicketScreen(booking: updated, trip: widget.trip)));
    } catch (e) {
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(e.toString().replaceAll('Exception: ', ''))));
    } finally {
      setState(() => _confirming = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final f = NumberFormat.currency(symbol: '', decimalDigits: 0);
    return Padding(
      padding: EdgeInsets.only(bottom: MediaQuery.of(context).viewInsets.bottom, left: 16, right: 16, top: 20),
      child: Column(mainAxisSize: MainAxisSize.min, children: [
        const Text('Pay with TeleBirr', style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
        const SizedBox(height: 12),
        Text('Amount: ${f.format(widget.booking.totalAmount)} ETB', style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w700, color: Color(0xFF23a55a))),
        const SizedBox(height: 4),
        Text('Ticket: ${widget.booking.ticketCode}', style: const TextStyle(fontSize: 14, fontWeight: FontWeight.w600, letterSpacing: 1)),
        const SizedBox(height: 4),
        Text('Send to: ${widget.trip.driverName} (${widget.trip.driverPhone})', style: TextStyle(color: Colors.grey[700])),
        const SizedBox(height: 16),
        TextField(controller: _txnController, decoration: const InputDecoration(labelText: 'TeleBirr Transaction ID (from SMS)', border: OutlineInputBorder(), isDense: true)),
        const SizedBox(height: 16),
        SizedBox(
          width: double.infinity,
          child: ElevatedButton(
            onPressed: _confirming ? null : _confirmPaid,
            style: ElevatedButton(primary: Colors.green, onPrimary: Colors.white).style?.copyWith(
              backgroundColor: WidgetStatePropertyAll(Colors.green), foregroundColor: WidgetStatePropertyAll(Colors.white), padding: WidgetStatePropertyAll(const EdgeInsets.symmetric(vertical: 16)),
            ),
            child: _confirming ? const SizedBox(height: 20, width: 20, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white)) : const Text('I have paid — Confirm & Get Ticket', style: TextStyle(fontSize: 16)),
          ),
        ),
        const SizedBox(height: 12),
      ]),
    );
  }
}
