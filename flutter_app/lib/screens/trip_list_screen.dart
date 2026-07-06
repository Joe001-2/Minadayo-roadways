import 'package:flutter/material.dart';
import 'package:minadayo_roadways/models/trip.dart';
import 'package:minadayo_roadways/services/api_client.dart';
import 'package:intl/intl.dart';
import 'trip_detail_screen.dart';

class TripListScreen extends StatefulWidget {
  const TripListScreen({super.key});

  @override
  State<TripListScreen> createState() => _TripListScreenState();
}

class _TripListScreenState extends State<TripListScreen> {
  final ApiClient _api = ApiClient();
  List<Trip> _allTrips = [];
  List<Trip> _filteredTrips = [];
  bool _isLoading = true;
  String? _error;
  final TextEditingController _searchController = TextEditingController();
  String? _selectedDate;

  @override
  void initState() {
    super.initState();
    _loadTrips();
    _searchController.addListener(_onSearchChanged);
  }

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  Future<void> _loadTrips() async {
    setState(() { _isLoading = true; _error = null; });
    try {
      final trips = await _api.getActiveTrips();
      setState(() { _allTrips = trips; _filteredTrips = trips; });
    } catch (e) {
      setState(() => _error = e.toString());
    } finally {
      setState(() => _isLoading = false);
    }
  }

  void _onSearchChanged() {
    final query = _searchController.text.toLowerCase();
    setState(() {
      _filteredTrips = _allTrips.where((t) {
        final matchesQuery = _searchController.text.isEmpty || t.destination.toLowerCase().contains(query);
        final matchesDate = _selectedDate == null || t.departureDate == _selectedDate;
        return matchesQuery && matchesDate;
      }).toList();
    });
  }

  Future<void> _pickDate() async {
    final now = DateTime.now();
    final picked = await showDatePicker(context: context, initialDate: now, firstDate: now, lastDate: now.add(const Duration(days: 30)));
    if (picked != null) {
      setState(() => _selectedDate = DateFormat('yyyy-MM-dd').format(picked));
      _onSearchChanged();
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Scaffold(
      appBar: AppBar(title: const Text('Browse Trips'), backgroundColor: theme.colorScheme.primary, foregroundColor: Colors.white),
      body: Column(children: [
        Padding(padding: const EdgeInsets.all(12), child: Column(children: [
          TextField(controller: _searchController, decoration: const InputDecoration(prefixIcon: Icon(Icons.search), hintText: 'Search destination...', border: OutlineInputBorder(), isDense: true)),
          const SizedBox(height: 8),
          InkWell(onTap: _pickDate, child: InputDecorator(decoration: const InputDecoration(prefixIcon: Icon(Icons.calendar_today), labelText: 'Filter by date', border: OutlineInputBorder(), isDense: true), child: Text(_selectedDate ?? 'No date filter'))),
        ])),
        Expanded(child: _isLoading && _filteredTrips.isEmpty
            ? const Center(child: CircularProgressIndicator())
            : _filteredTrips.isEmpty
                ? Center(child: Padding(padding: const EdgeInsets.all(24), child: Text(_allTrips.isEmpty ? 'No trips available right now. Check back soon!' : 'No trips match your search.', textAlign: TextAlign.center, style: TextStyle(color: Colors.grey[600]))))
                : ListView.builder(padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 4), itemCount: _filteredTrips.length, itemBuilder: (context, i) => _TripRow(trip: _filteredTrips[i], onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => TripDetailScreen(tripId: _filteredTrips[i].tripId))))),
        ),
      ]),
    );
  }
}

class _TripRow extends StatelessWidget {
  final Trip trip; final VoidCallback onTap;
  const _TripRow({required this.trip, required this.onTap});
  @override
  Widget build(BuildContext context) => InkWell(onTap: onTap, borderRadius: BorderRadius.circular(12), child: Container(margin: const EdgeInsets.symmetric(vertical: 5), child: Card(elevation: 1, shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)), child: Padding(padding: const EdgeInsets.all(14), child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
    Row(children: [Expanded(child: Text('${trip.origin} → ${trip.destination}', style: const TextStyle(fontWeight: FontWeight.w600), maxLines: 1, overflow: TextOverflow.ellipsis)), Text('${trip.farePrice.toStringAsFixed(0)} ETB', style: const TextStyle(fontWeight: FontWeight.w700, color: Color(0xFF667eea), fontSize: 15))]),
    const SizedBox(height: 6),
    Row(children: [const Icon(Icons.calendar_today, size: 14, color: Colors.grey), const SizedBox(width: 4), Text('${trip.departureDate}  ${trip.departureTime}', style: const TextStyle(fontSize: 13)), const SizedBox(width: 16), Icon(Icons.directions_car, size: 14, color: Colors.grey[700]), Flexible(child: Text(trip.vehicleInfo.isEmpty ? 'Minibus' : trip.vehicleInfo, style: TextStyle(fontSize: 13, color: Colors.grey[700]), overflow: TextOverflow.ellipsis))]),
    const SizedBox(height: 6),
    Row(children: [Icon(Icons.person, size: 14, color: Colors.grey[700]), const SizedBox(width: 4), Flexible(child: Text('Driver: ${trip.driverName}', style: TextStyle(fontSize: 13, color: Colors.grey[700]), overflow: TextOverflow.ellipsis)), const SizedBox(width: 8), Container(padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5), decoration: BoxDecoration(color: trip.availableSeats > 0 ? Colors.green : Colors.red, borderRadius: BorderRadius.circular(10)), child: Text(trip.availableSeats > 0 ? '${trip.availableSeats} seats left' : 'Full', style: const TextStyle(color: Colors.white, fontSize: 12, fontWeight: FontWeight.w500)))]),
  ])))));
}
