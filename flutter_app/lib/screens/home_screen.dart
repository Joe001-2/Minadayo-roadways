import 'package:flutter/material.dart';
import 'package:minadayo_roadways/models/user.dart';
import 'package:minadayo_roadways/services/api_client.dart';
import 'package:minadayo_roadways/services/telegram_web_app.dart';
import 'package:minadayo_roadways/models/trip.dart';
import 'trip_list_screen.dart';

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});
  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  final ApiClient _api = ApiClient();
  final TelegramWebApp _telegram = TelegramWebApp();

  bool _isLoading = true;
  String? _error;
  List<Trip> _featuredTrips = [];

  @override
  void initState() {
    super.initState();
    _init();
  }

  Future<void> _init() async {
    final user = TelegramWebApp().user;
    if (user != null) await _registerUser();
    await _loadTrips();
    setState(() => _isLoading = false);
  }

  Future<void> _registerUser() async {
    final user = TelegramWebApp().user;
    if (user == null) return;
    try {
      await _api.registerUser(User(
        telegramId: user.telegramId!,
        firstName: user.firstName ?? '',
        lastName: user.lastName ?? '',
        username: user.username ?? '',
      ));
    } catch (_) {}
  }

  Future<void> _loadTrips() async {
    setState(() { _error = null; });
    try {
      final trips = await _api.getActiveTrips();
      setState(() => _featuredTrips = trips.take(4).toList());
    } catch (e) {
      setState(() => _error = e.toString());
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Scaffold(
      appBar: AppBar(title: const Text('Minadayo Roadways'), backgroundColor: theme.colorScheme.primary, foregroundColor: Colors.white),
      body: _isLoading
          ? const Center(child: CircularProgressIndicator())
          : RefreshIndicator(
              onRefresh: _loadTrips,
              child: SingleChildScrollView(
                padding: const EdgeInsets.all(16),
                child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  if (_error != null) ...[
                    Container(padding: const EdgeInsets.all(12), decoration: BoxDecoration(color: Colors.red[50], borderRadius: BorderRadius.circular(8)), child: Text(_error!, style: TextStyle(color: Colors.red[700]))),
                    const SizedBox(height: 16),
                  ],
                  Text('Hello! 👋', style: theme.textTheme.headlineSmall),
                  const SizedBox(height: 4),
                  Text('Book your seat, pay via TeleBirr, show your ticket to the driver.', style: TextStyle(color: Colors.grey[600])),
                  const SizedBox(height: 24),
                  _ActionCard(icon: Icons.search, title: 'Browse Trips', subtitle: 'Find available trips', color: Colors.blue, onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const TripListScreen()))),
                  const SizedBox(height: 12),
                  _ActionCard(icon: Icons.confirmation_number, title: 'My Tickets', subtitle: 'View your bookings', color: Colors.green, onTap: _openMyTickets),
                  const SizedBox(height: 24),
                  if (_featuredTrips.isNotEmpty) ...[
                    Row(mainAxisAlignment: MainAxisAlignment.spaceBetween, children: [Text('Available Trips', style: theme.textTheme.titleLarge), TextButton(onPressed: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const TripListScreen())), child: const Text('See all'))]),
                    const SizedBox(height: 8),
                    ..._featuredTrips.map((t) => _TripTile(trip: t, onTap: () => _openTripDetail(t.tripId))),
                  ],
                ]),
              ),
            ),
    );
  }

  void _openTripDetail(String tripId) => Navigator.push(context, MaterialPageRoute(builder: (_) => TripDetailScreen(tripId: tripId)));
  void _openMyTickets() {
    final user = _telegram.user;
    if (user?.telegramId != null) Navigator.push(context, MaterialPageRoute(builder: (_) => MyTicketsScreen(userId: user!.telegramId!)));
  }
}

class _ActionCard extends StatelessWidget {
  final IconData icon; final String title; final String subtitle; final Color color; final VoidCallback onTap;
  const _ActionCard({required this.icon, required this.title, required this.subtitle, required this.color, required this.onTap});
  @override
  Widget build(BuildContext context) => InkWell(onTap: onTap, borderRadius: BorderRadius.circular(16), child: Container(padding: const EdgeInsets.all(20), decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(16), boxShadow: [BoxShadow(color: Colors.grey.withValues(alpha: 0.1), blurRadius: 8, offset: const Offset(0, 4))]), child: Row(children: [
    Container(padding: const EdgeInsets.all(12), decoration: BoxDecoration(color: color.withValues(alpha: 0.1), borderRadius: BorderRadius.circular(12)), child: Icon(icon, color: color, size: 28)),
    const SizedBox(width: 16),
    Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [Text(title, style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w600)), const SizedBox(height: 4), Text(subtitle, style: TextStyle(fontSize: 13, color: Colors.grey[600]))])),
    Icon(Icons.arrow_forward_ios, color: Colors.grey[400], size: 16)
  ])));
}

class _TripTile extends StatelessWidget {
  final Trip trip; final VoidCallback onTap;
  const _TripTile({required this.trip, required this.onTap});
  @override
  Widget build(BuildContext context) => InkWell(onTap: onTap, borderRadius: BorderRadius.circular(12), child: Card(elevation: 1, margin: const EdgeInsets.symmetric(vertical: 6), shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)), child: Padding(padding: const EdgeInsets.all(14), child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
    Row(children: [Expanded(child: Text(trip.destination, style: const TextStyle(fontWeight: FontWeight.w600), maxLines: 1, overflow: TextOverflow.ellipsis)), Container(padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4), decoration: BoxDecoration(color: trip.availableSeats > 0 ? Colors.green : Colors.red, borderRadius: BorderRadius.circular(8)), child: Text(trip.availableSeats > 0 ? '${trip.availableSeats} seats' : 'Full', style: const TextStyle(color: Colors.white, fontSize: 11)))]),
    const SizedBox(height: 8),
    Row(children: [const Icon(Icons.calendar_today, size: 14, color: Colors.grey), const SizedBox(width: 4), Text('${trip.departureDate}  ${trip.departureTime}', style: const TextStyle(fontSize: 13)), const Spacer(), Text('${trip.farePrice.toStringAsFixed(0)} ETB', style: const TextStyle(fontWeight: FontWeight.w600, color: Color(0xFF667eea)))])
  ]))));
}
