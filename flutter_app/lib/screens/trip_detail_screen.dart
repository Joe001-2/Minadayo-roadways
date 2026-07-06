import 'package:flutter/material.dart';
import 'package:minadayo_roadways/models/trip.dart';
import 'package:minadayo_roadways/models/booking.dart';
import 'package:minadayo_roadways/services/api_client.dart';
import 'package:minadayo_roadways/services/telegram_web_app.dart';
import 'package:intl/intl.dart';
import 'booking_screen.dart';
import 'ticket_screen.dart';

class TripDetailScreen extends StatefulWidget {
  final String tripId;
  const TripDetailScreen({super.key, required this.tripId});

  @override
  State<TripDetailScreen> createState() => _TripDetailScreenState();
}

class _TripDetailScreenState extends State<TripDetailScreen> {
  final ApiClient _api = ApiClient();
  final TelegramWebApp _telegram = TelegramWebApp();
  bool _isLoading = true;
  String? _error;
  Trip? _trip;

  @override
  void initState() {
    super.initState();
    _loadTrip();
  }

  Future<void> _loadTrip() async {
    setState(() => _isLoading = true);
    try {
      final trip = await _api.getTripDetails(widget.tripId);
      setState(() => _trip = trip);
    } catch (e) {
      setState(() => _error = e.toString());
    } finally {
      setState(() => _isLoading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    if (_isLoading) return Scaffold(appBar: AppBar(title: const Text('Trip Details'), backgroundColor: theme.colorScheme.primary, foregroundColor: Colors.white), body: const Center(child: CircularProgressIndicator()));
    if (_error != null || _trip == null) return Scaffold(appBar: AppBar(title: const Text('Trip Details'), backgroundColor: theme.colorScheme.primary, foregroundColor: Colors.white), body: Center(child: Column(mainAxisAlignment: MainAxisAlignment.center, children: [Text(_error ?? 'Trip not found', style: TextStyle(color: Colors.red[700])), const SizedBox(height: 16), ElevatedButton(onPressed: () => Navigator.pop(context), child: const Text('Go Back'))])));

    final trip = _trip!;
    final canBook = trip.status == 'active' && trip.availableSeats > 0;

    return Scaffold(
      appBar: AppBar(title: const Text('Trip Details'), backgroundColor: theme.colorScheme.primary, foregroundColor: Colors.white),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Container(width: double.infinity, padding: const EdgeInsets.all(20), decoration: BoxDecoration(gradient: const LinearGradient(colors: [Color(0xFF667eea), Color(0xFF764ba2)], begin: Alignment.topLeft, end: Alignment.bottomRight), borderRadius: BorderRadius.circular(16)), child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text(trip.destination, style: const TextStyle(fontSize: 24, fontWeight: FontWeight.bold, color: Colors.white)),
            const SizedBox(height: 4),
            Text('From ${trip.origin}', style: const TextStyle(fontSize: 16, color: Colors.white70)),
          ])),
          const SizedBox(height: 20),
          _DetailRow(icon: Icons.calendar_today, label: 'Departure', value: '${trip.departureDate} at ${trip.departureTime}'),
          if (trip.arrivalTime.isNotEmpty) _DetailRow(icon: Icons.access_time, label: 'Arrival', value: trip.arrivalTime),
          _DetailRow(icon: Icons.attach_money, label: 'Fare', value: '${trip.farePrice.toStringAsFixed(0)} ETB per seat'),
          _DetailRow(icon: Icons.event_seat, label: 'Seats', value: '${trip.availableSeats} of ${trip.totalSeats} available'),
          _DetailRow(icon: Icons.directions_car, label: 'Vehicle', value: trip.vehicleInfo.isEmpty ? 'Minibus' : trip.vehicleInfo),
          _DetailRow(icon: Icons.person, label: 'Driver', value: '${trip.driverName} (${trip.driverPhone})'),
          if (trip.notes.isNotEmpty) ...[const SizedBox(height: 16), Text('Notes', style: theme.textTheme.titleSmall), const SizedBox(height: 4), Text(trip.notes, style: TextStyle(color: Colors.grey[700]))],
          const SizedBox(height: 24),
          SizedBox(width: double.infinity, child: ElevatedButton(
            onPressed: canBook ? () => _openBooking() : null,
            style: ElevatedButton(primary: theme.colorScheme.primary, onPrimary: Colors.white).style?.copyWith(
              backgroundColor: WidgetStatePropertyAll(canBook ? const Color(0xFF667eea) : Colors.grey),
              foregroundColor: WidgetStatePropertyAll(Colors.white),
              padding: WidgetStatePropertyAll(const EdgeInsets.symmetric(vertical: 16)),
            ),
            child: Text(canBook ? 'Book This Trip' : trip.availableSeats <= 0 ? 'No Seats Available' : 'Trip Closed', style: const TextStyle(fontSize: 16)),
          )),
        ]),
      ),
    );
  }

  void _openBooking() {
    if (_telegram.user == null) {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Please open via Telegram')));
      return;
    }
    Navigator.push(context, MaterialPageRoute(builder: (_) => BookingScreen(trip: _trip!, userId: _telegram.user!.telegramId!)));
  }
}

class _DetailRow extends StatelessWidget {
  final IconData icon; final String label; final String value;
  const _DetailRow({required this.icon, required this.label, required this.value});
  @override
  Widget build(BuildContext context) => Padding(padding: const EdgeInsets.symmetric(vertical: 10), child: Row(children: [
    Icon(icon, size: 20, color: Colors.grey[700]),
    const SizedBox(width: 12),
    SizedBox(width: 90, child: Text(label, style: TextStyle(color: Colors.grey[600], fontSize: 14))),
    Expanded(child: Text(value, style: const TextStyle(fontSize: 14, fontWeight: FontWeight.w500))),
  ]));
}
