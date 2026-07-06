import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:minadayo_roadways/models/ride.dart';
import 'package:minadayo_roadways/services/api_client.dart';
import 'package:minadayo_roadways/services/telegram_web_app.dart';

class RideCreateScreen extends ConsumerStatefulWidget {
  const RideCreateScreen({super.key});

  @override
  ConsumerState<RideCreateScreen> createState() => _RideCreateScreenState();
}

class _RideCreateScreenState extends ConsumerState<RideCreateScreen> {
  final ApiClient _api = ApiClient();
  final TelegramWebApp _telegram = TelegramWebApp();

  final _originController = TextEditingController();
  final _destinationController = TextEditingController();
  final _notesController = TextEditingController();
  DateTime? _selectedDate;
  TimeOfDay? _selectedTime;
  int _passengers = 1;

  bool _isLoading = false;
  String? _error;

  @override
  void dispose() {
    _originController.dispose();
    _destinationController.dispose();
    _notesController.dispose();
    super.dispose();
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
      setState(() => _selectedDate = picked);
    }
  }

  Future<void> _pickTime() async {
    final now = TimeOfDay.now();
    final picked = await showTimePicker(
      context: context,
      initialTime: now,
    );
    if (picked != null) {
      setState(() => _selectedTime = picked);
    }
  }

  String? _validateForm() {
    if (_originController.text.trim().isEmpty) return 'Origin is required';
    if (_destinationController.text.trim().isEmpty) return 'Destination is required';
    if (_selectedDate == null) return 'Departure date is required';
    if (_selectedTime == null) return 'Departure time is required';

    final now = DateTime.now();
    final departure = DateTime(
      _selectedDate!.year,
      _selectedDate!.month,
      _selectedDate!.day,
      _selectedTime!.hour,
      _selectedTime!.minute,
    );
    if (departure.isBefore(now)) return 'Departure must be in the future';

    return null;
  }

  Future<void> _createRide() async {
    final validationError = _validateForm();
    if (validationError != null) {
      setState(() => _error = validationError);
      return;
    }

    final user = _telegram.user;
    if (user?.telegramId == null) {
      setState(() => _error = 'User not authenticated');
      return;
    }

    final departure = DateTime(
      _selectedDate!.year,
      _selectedDate!.month,
      _selectedDate!.day,
      _selectedTime!.hour,
      _selectedTime!.minute,
    );

    setState(() {
      _isLoading = true;
      _error = null;
    });

    try {
      final ride = await _api.createRide(user!.telegramId!, {
        'origin': _originController.text.trim(),
        'destination': _destinationController.text.trim(),
        'departure_time': departure.toIso8601String(),
        'passenger_count': _passengers,
        'notes': _notesController.text.trim() ?? '',
      });

      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('Ride created! ID: ${ride.rideId.substring(0, 8)}'),
            backgroundColor: Colors.green,
          ),
        );
        Navigator.pop(context, ride);
      }
    } catch (e) {
      setState(() =>
          _error = e.toString().replaceAll('Exception: ', ''));
    } finally {
      setState(() => _isLoading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);

    return Scaffold(
      appBar: AppBar(
        title: const Text('Create Ride'),
        backgroundColor: theme.colorScheme.primary,
        foregroundColor: Colors.white,
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            TextField(
              controller: _originController,
              decoration: const InputDecoration(
                labelText: 'Origin',
                hintText: 'Where are you leaving from?',
                prefixIcon: Icon(Icons.radio_button_checked),
              ),
            ),
            const SizedBox(height: 12),
            TextField(
              controller: _destinationController,
              decoration: const InputDecoration(
                labelText: 'Destination',
                hintText: 'Where are you going?',
                prefixIcon: Icon(Icons.location_on),
              ),
            ),
            const SizedBox(height: 12),
            InkWell(
              onTap: _pickDate,
              child: InputDecorator(
                decoration: const InputDecoration(
                  labelText: 'Departure Date',
                  prefixIcon: Icon(Icons.calendar_today),
                ),
                child: Text(
                  _selectedDate == null
                      ? 'Tap to select date'
                      : '${_selectedDate!.year}-${_selectedDate!.month.toString().padLeft(2, '0')}-${_selectedDate!.day.toString().padLeft(2, '0')}',
                ),
              ),
            ),
            const SizedBox(height: 12),
            InkWell(
              onTap: _pickTime,
              child: InputDecorator(
                decoration: const InputDecoration(
                  labelText: 'Departure Time',
                  prefixIcon: Icon(Icons.access_time),
                ),
                child: Text(
                  _selectedTime == null
                      ? 'Tap to select time'
                      : '${_selectedTime!.hour.toString().padLeft(2, '0')}:${_selectedTime!.minute.toString().padLeft(2, '0')}',
                ),
              ),
            ),
            const SizedBox(height: 12),
            Text('Max Passengers: $_passengers'),
            Slider(
              value: _passengers.toDouble(),
              min: 1,
              max: 4,
              divisions: 3,
              label: '$_passengers',
              onChanged: (v) => setState(() => _passengers = v.toInt()),
            ),
            const SizedBox(height: 12),
            TextField(
              controller: _notesController,
              maxLines: 3,
              decoration: const InputDecoration(
                labelText: 'Notes (optional)',
                hintText: 'e.g. Leaving from main gate, bring ID...',
              ),
            ),
            const SizedBox(height: 24),
            SizedBox(
              width: double.infinity,
              child: ElevatedButton(
                onPressed: _isLoading ? null : _createRide,
                style: ElevatedButton(
                  primary: theme.colorScheme.primary,
                  onPrimary: Colors.white,
                ).style?.copyWith(
                  backgroundColor: const WidgetStatePropertyAll(Color(0xFF667eea)),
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
                    : const Text('Create Ride', style: TextStyle(fontSize: 16)),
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
          ],
        ),
      ),
    );
  }
}
