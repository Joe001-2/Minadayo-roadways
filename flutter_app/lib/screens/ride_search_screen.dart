import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:minadayo_roadways/models/ride.dart';
import 'package:minadayo_roadways/services/api_client.dart';
import 'package:minadayo_roadways/services/telegram_web_app.dart';
import 'package:minadayo_roadways/widgets/ride_card.dart';

class RideSearchScreen extends ConsumerStatefulWidget {
  const RideSearchScreen({super.key});

  @override
  ConsumerState<RideSearchScreen> createState() => _RideSearchScreenState();
}

class _RideSearchScreenState extends ConsumerState<RideSearchScreen> {
  final ApiClient _api = ApiClient();
  final TelegramWebApp _telegram = TelegramWebApp();

  final _destinationController = TextEditingController();
  final _dateController = TextEditingController();
  final _timeController = TextEditingController();

  List<Ride> _rides = [];
  bool _isLoading = false;
  String? _error;

  @override
  void dispose() {
    _destinationController.dispose();
    _dateController.dispose();
    _timeController.dispose();
    super.dispose();
  }

  Future<void> _searchRides() async {
    final destination = _destinationController.text.trim();
    if (destination.isEmpty) return;

    final dateStr = _dateController.text.trim();
    final timeStr = _timeController.text.trim();
    if (dateStr.isEmpty) {
      setState(() => _error = 'Please select a departure date');
      return;
    }

    String? isoTime;
    if (timeStr.isNotEmpty) {
      final now = DateTime.now();
      final parsedTime = DateTime(
        now.year,
        now.month,
        now.day,
        int.tryParse(timeStr.split(':')[0]) ?? 0,
        int.tryParse(timeStr.split(':').length > 1 ? timeStr.split(':')[1] : '0') ?? 0,
      );
      isoTime = DateTime(
        int.tryParse(dateStr.split('-')[0]) ?? now.year,
        int.tryParse(dateStr.split('-')[1]) ?? now.month,
        int.tryParse(dateStr.split('-')[2]) ?? now.day,
        parsedTime.hour,
        parsedTime.minute,
      ).toIso8601String();
    } else {
      isoTime = DateTime(
        int.tryParse(dateStr.split('-')[0]) ?? DateTime.now().year,
        int.tryParse(dateStr.split('-')[1]) ?? DateTime.now().month,
        int.tryParse(dateStr.split('-')[2]) ?? DateTime.now().day,
      ).toIso8601String();
    }

    setState(() {
      _isLoading = true;
      _error = null;
      _rides = [];
    });

    try {
      final rides = await _api.searchRides(destination, DateTime.parse(isoTime));
      setState(() => _rides = rides);
    } catch (e) {
      setState(() => _error = e.toString().replaceAll('Exception: ', ''));
    } finally {
      setState(() => _isLoading = false);
    }
  }

  Future<void> _pickDate() async {
    final now = DateTime.now();
    final picked = await showDatePicker(
      context: context,
      initialDate: now,
      firstDate: now,
      lastDate: now.add(const Duration(days: 30)),
    );
    if (picked != null) {
      setState(() => _dateController.text = picked.toIso8601String().split('T').first);
    }
  }

  Future<void> _pickTime() async {
    final now = TimeOfDay.now();
    final picked = await showTimePicker(
      context: context,
      initialTime: now,
    );
    if (picked != null) {
      setState(() => _timeController.text = '${picked.hour.toString().padLeft(2, '0')}:${picked.minute.toString().padLeft(2, '0')}');
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);

    return Scaffold(
      appBar: AppBar(
        title: const Text('Search Rides'),
        backgroundColor: theme.colorScheme.primary,
        foregroundColor: Colors.white,
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            TextField(
              controller: _destinationController,
              decoration: const InputDecoration(
                labelText: 'Destination',
                hintText: 'Where are you going?',
                prefixIcon: Icon(Icons.location_on),
              ),
            ),
            const SizedBox(height: 12),
            TextField(
              controller: _dateController,
              readOnly: true,
              onTap: _pickDate,
              decoration: const InputDecoration(
                labelText: 'Departure Date',
                hintText: 'Select date',
                prefixIcon: Icon(Icons.calendar_today),
              ),
            ),
            const SizedBox(height: 12),
            TextField(
              controller: _timeController,
              readOnly: true,
              onTap: _pickTime,
              decoration: const InputDecoration(
                labelText: 'Departure Time (optional)',
                hintText: 'Select time',
                prefixIcon: Icon(Icons.access_time),
              ),
            ),
            const SizedBox(height: 20),
            SizedBox(
              width: double.infinity,
              child: ElevatedButton(
                onPressed: _isLoading ? null : _searchRides,
                style: ElevatedButton(
                  primary: theme.colorScheme.primary,
                  onPrimary: Colors.white,
                ).style?.copyWith(
                  backgroundColor: WidgetStatePropertyAll(theme.colorScheme.primary),
                  foregroundColor: const WidgetStatePropertyAll(Colors.white),
                  padding: const WidgetStatePropertyAll(
                    EdgeInsets.symmetric(vertical: 16),
                  ),
                ),
                child: _isLoading
                    ? const SizedBox(
                        height: 20,
                        width: 20,
                        child: CircularProgressIndicator(
                          strokeWidth: 2,
                          color: Colors.white,
                        ),
                      )
                    : const Text('Search Rides', style: TextStyle(fontSize: 16)),
              ),
            ),
            if (_error != null) ...[
              const SizedBox(height: 16),
              Container(
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: Colors.red[50],
                  borderRadius: BorderRadius.circular(8),
                ),
                child: Text(
                  _error!,
                  style: TextStyle(color: Colors.red[700]),
                ),
              ),
            ],
            const SizedBox(height: 24),
            if (_rides.isNotEmpty)
              Text(
                'Found ${_rides.length} ride(s)',
                style: theme.textTheme.titleMedium,
              ),
            const SizedBox(height: 12),
            ..._rides.map((ride) => RideCard(
              ride: ride,
              onTap: () {
                // Navigate to join ride screen (simplified)
                ScaffoldMessenger.of(context).showSnackBar(
                  SnackBar(content: Text('Ride: ${ride.destination}')),
                );
              },
            )),
          ],
        ),
      ),
    );
  }
}
