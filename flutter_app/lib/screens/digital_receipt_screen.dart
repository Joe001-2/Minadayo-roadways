import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:minadayo_roadways/models/receipt.dart' as models;
import 'package:minadayo_roadways/services/api_client.dart';
import 'package:minadayo_roadways/services/telegram_web_app.dart';

class DigitalReceiptScreen extends ConsumerStatefulWidget {
  final models.DigitalReceipt receipt;

  const DigitalReceiptScreen({super.key, required this.receipt});

  @override
  ConsumerState<DigitalReceiptScreen> createState() =>
      _DigitalReceiptScreenState();
}

class _DigitalReceiptScreenState extends ConsumerState<DigitalReceiptScreen> {
  bool _isCopied = false;

  void _copyCode() {
    // TODO: Implement clipboard copy when flutter clipboard package added
    setState(() => _isCopied = true);
    Future.delayed(const Duration(seconds: 2), () {
      if (mounted) setState(() => _isCopied = false);
    });
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final receipt = widget.receipt;

    return Scaffold(
      appBar: AppBar(
        title: const Text('Digital Receipt'),
        backgroundColor: theme.colorScheme.primary,
        foregroundColor: Colors.white,
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          children: [
            Container(
              width: double.infinity,
              padding: const EdgeInsets.all(24),
              decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: BorderRadius.circular(16),
                boxShadow: [
                  BoxShadow(
                    color: Colors.grey.withValues(alpha: 0.15),
                    blurRadius: 12,
                    offset: const Offset(0, 4),
                  ),
                ],
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.center,
                children: [
                  Icon(
                    receipt.verified
                        ? Icons.verified_user
                        : Icons.pending,
                    size: 64,
                    color: receipt.verified ? Colors.green : Colors.orange,
                  ),
                  const SizedBox(height: 16),
                  Text(
                    receipt.verified ? 'Verified' : 'Pending Verification',
                    style: TextStyle(
                      fontSize: 24,
                      fontWeight: FontWeight.bold,
                      color: receipt.verified ? Colors.green : Colors.orange,
                    ),
                  ),
                  const SizedBox(height: 8),
                  Text(
                    receipt.message,
                    style: TextStyle(color: Colors.grey[600]),
                  ),
                  const SizedBox(height: 24),
                  Container(
                    padding: const EdgeInsets.all(16),
                    decoration: BoxDecoration(
                      color: const Color(0xFFf5f5f5),
                      borderRadius: BorderRadius.circular(8),
                      border: Border.all(color: Colors.grey[300]!),
                    ),
                    child: Column(
                      children: [
                        Text(
                          'Receipt Code',
                          style: TextStyle(
                            fontSize: 12,
                            color: Colors.grey[600],
                          ),
                        ),
                        const SizedBox(height: 8),
                        Row(
                          mainAxisAlignment: MainAxisAlignment.center,
                          children: [
                            Text(
                              receipt.receiptCode,
                              style: const TextStyle(
                                fontSize: 32,
                                fontWeight: FontWeight.bold,
                                letterSpacing: 4,
                              ),
                            ),
                            const SizedBox(width: 12),
                            IconButton(
                              onPressed: _copyCode,
                              icon: Icon(
                                _isCopied
                                    ? Icons.check_circle
                                    : Icons.copy,
                                color: _isCopied ? Colors.green : Colors.grey[600],
                              ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 4),
                        Text(
                          'Show this code to your driver',
                          style: TextStyle(
                            fontSize: 12,
                            color: Colors.grey[500],
                          ),
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(height: 24),
                  _buildInfoRow('Amount', '${receipt.amount.toStringAsFixed(2)} USD'),
                  _buildInfoRow('Payment', receipt.paymentMethod),
                  _buildInfoRow('Ride ID', receipt.rideId.substring(0, 8).toUpperCase()),
                  _buildInfoRow('Date', receipt.createdAt.split('T').first),
                ],
              ),
            ),
            const SizedBox(height: 20),
            if (receipt.qrData != null)
              Container(
                width: 200,
                height: 200,
                decoration: BoxDecoration(
                  color: Colors.white,
                  borderRadius: BorderRadius.circular(12),
                  border: Border.all(color: Colors.grey[300]!),
                ),
                child: const Center(
                  child: Icon(Icons.qr_code, size: 160, color: Colors.grey),
                ),
              ),
            const SizedBox(height: 8),
            Text(
              'QR Code',
              style: TextStyle(color: Colors.grey[600]),
            ),
            const SizedBox(height: 24),
            if (!receipt.verified)
              SizedBox(
                width: double.infinity,
                child: OutlinedButton.icon(
                  onPressed: () => Navigator.pop(context),
                  icon: const Icon(Icons.refresh),
                  label: const Text('Check Status'),
                ),
              ),
          ],
        ),
      ),
    );
  }

  Widget _buildInfoRow(String label, String value) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 8),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Expanded(
            flex: 1,
            child: Text(
              label,
              style: TextStyle(
                fontSize: 14,
                color: Colors.grey[600],
              ),
            ),
          ),
          Expanded(
            flex: 2,
            child: Text(
              value,
              style: const TextStyle(
                fontSize: 14,
                fontWeight: FontWeight.w500,
              ),
              textAlign: TextAlign.end,
            ),
          ),
        ],
      ),
    );
  }
}
