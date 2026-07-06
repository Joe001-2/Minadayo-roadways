import 'package:flutter/material.dart';
import 'package:minadayo_roadways/constants/app_constants.dart';
import 'package:minadayo_roadways/models/ride.dart';
import 'package:minadayo_roadways/services/api_client.dart';
import 'package:minadayo_roadways/services/telegram_web_app.dart';

class ReceiptSubmissionScreen extends StatefulWidget {
  final Ride? ride;

  const ReceiptSubmissionScreen({super.key, this.ride});

  @override
  State<ReceiptSubmissionScreen> createState() => _ReceiptSubmissionScreenState();
}

class _ReceiptSubmissionScreenState extends State<ReceiptSubmissionScreen> {
  final ApiClient _api = ApiClient();
  final TelegramWebApp _telegram = TelegramWebApp();

  final _amountController = TextEditingController();
  String? _selectedPaymentMethod;
  String? _receiptImageUrl;
  bool _isLoading = false;
  String? _error;

  @override
  void dispose() {
    _amountController.dispose();
    super.dispose();
  }

  Future<void> _pickImage() async {
    // Placeholder for image picker
    // In production, use image_picker package + upload to Firebase Storage
    setState(() => _receiptImageUrl = 'https://via.placeholder.com/150');
  }

  Future<void> _submitReceipt() async {
    final amount = double.tryParse(_amountController.text.trim());
    if (amount == null || amount <= 0) {
      setState(() => _error = 'Please enter a valid amount');
      return;
    }
    if (_selectedPaymentMethod == null) {
      setState(() => _error = 'Please select a payment method');
      return;
    }
    if (_receiptImageUrl == null) {
      setState(() => _error = 'Please upload a receipt image');
      return;
    }

    final user = _telegram.user;
    if (user?.telegramId == null || widget.ride == null) {
      setState(() => _error = 'Missing user or ride info');
      return;
    }

    setState(() {
      _isLoading = true;
      _error = null;
    });

    try {
      final result = await _api.submitReceipt(
        rideId: widget.ride!.rideId,
        telegramId: user!.telegramId!,
        amount: amount,
        paymentMethod: _selectedPaymentMethod!,
        receiptImageUrl: _receiptImageUrl!,
      );

      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('Receipt submitted! Code: ${result['receipt_id']?.substring(0, 8).toUpperCase()}'),
            backgroundColor: Colors.green,
          ),
        );
        Navigator.pop(context);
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
        title: const Text('Submit Receipt'),
        backgroundColor: theme.colorScheme.primary,
        foregroundColor: Colors.white,
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            if (widget.ride != null) ...[
              Container(
                padding: const EdgeInsets.all(16),
                decoration: BoxDecoration(
                  color: theme.colorScheme.primaryContainer,
                  borderRadius: BorderRadius.circular(12),
                ),
                child: Row(
                  children: [
                    const Icon(Icons.directions_car, size: 32),
                    const SizedBox(width: 12),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            widget.ride!.origin,
                            style: const TextStyle(fontWeight: FontWeight.w600),
                          ),
                          const Icon(Icons.arrow_downward, size: 16),
                          Text(
                            widget.ride!.destination,
                            style: const TextStyle(fontWeight: FontWeight.w600),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
              ),
              const SizedBox(height: 20),
            ],
            TextField(
              controller: _amountController,
              keyboardType: const TextInputType.numberWithOptions(decimal: true),
              decoration: const InputDecoration(
                labelText: 'Amount',
                hintText: 'Enter amount paid',
                prefixIcon: Icon(Icons.attach_money),
              ),
            ),
            const SizedBox(height: 20),
            const Text(
              'Payment Method',
              style: TextStyle(fontSize: 16, fontWeight: FontWeight.w600),
            ),
            const SizedBox(height: 12),
            ...AppConstants.paymentMethods.entries.map((entry) {
              return RadioListTile<String>(
                title: Text(entry.value),
                value: entry.key,
                groupValue: _selectedPaymentMethod,
                onChanged: (value) =>
                    setState(() => _selectedPaymentMethod = value),
                dense: true,
              );
            }),
            const SizedBox(height: 20),
            const Text(
              'Receipt Image',
              style: TextStyle(fontSize: 16, fontWeight: FontWeight.w600),
            ),
            const SizedBox(height: 12),
            InkWell(
              onTap: _pickImage,
              child: Container(
                width: double.infinity,
                height: 150,
                decoration: BoxDecoration(
                  color: Colors.grey[100],
                  borderRadius: BorderRadius.circular(12),
                  border: Border.all(color: Colors.grey[300]!),
                ),
                child: _receiptImageUrl != null
                    ? ClipRRect(
                        borderRadius: BorderRadius.circular(12),
                        child: Image.network(
                          _receiptImageUrl!,
                          fit: BoxFit.cover,
                          width: double.infinity,
                        ),
                      )
                    : Column(
                        mainAxisAlignment: MainAxisAlignment.center,
                        children: [
                          Icon(Icons.image, size: 48, color: Colors.grey[400]),
                          const SizedBox(height: 8),
                          Text(
                            'Tap to upload receipt image',
                            style: TextStyle(color: Colors.grey[600]),
                          ),
                        ],
                      ),
              ),
            ),
            const SizedBox(height: 24),
            SizedBox(
              width: double.infinity,
              child: ElevatedButton(
                onPressed: _isLoading ? null : _submitReceipt,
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
                    : const Text('Submit Receipt', style: TextStyle(fontSize: 16)),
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
