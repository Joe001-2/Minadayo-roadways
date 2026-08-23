package com.minadayo.roadways.ui.screens.payment

import android.net.Uri
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import coil.compose.AsyncImage
import com.minadayo.roadways.ui.theme.Emerald500
import com.minadayo.roadways.ui.theme.TelebirrBlue
import com.minadayo.roadways.utils.Formatters
import com.minadayo.roadways.utils.TelebirrHelper

@Composable
fun PaymentScreen(
    bookingId: String,
    amount: Double,
    viewModel: PaymentViewModel,
    onPaymentCompleted: (bookingId: String) -> Unit,
    modifier: Modifier = Modifier
) {
    val context = LocalContext.current
    val state by viewModel.uiState.collectAsStateWithLifecycle()

    val imagePickerLauncher = rememberLauncherForActivityResult(
        contract = ActivityResultContracts.GetContent()
    ) { uri: Uri? ->
        viewModel.updateReceiptImage(uri)
    }

    LaunchedEffect(bookingId, amount) {
        viewModel.initPayment(bookingId, amount)
    }

    Scaffold(
        bottomBar = {
            Surface(
                color = MaterialTheme.colorScheme.surface,
                tonalElevation = 8.dp
            ) {
                Button(
                    onClick = {
                        viewModel.submitReceiptPayment {
                            onPaymentCompleted(bookingId)
                        }
                    },
                    enabled = !state.isUploadingReceipt && (state.transactionId.isNotBlank() || state.selectedImageUri != null),
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(16.dp),
                    shape = RoundedCornerShape(12.dp),
                    colors = ButtonDefaults.buttonColors(containerColor = Emerald500)
                ) {
                    if (state.isUploadingReceipt) {
                        CircularProgressIndicator(modifier = Modifier.size(18.dp), color = Color.White)
                    } else {
                        Text("Complete & View Ticket", fontWeight = FontWeight.Bold)
                    }
                }
            }
        }
    ) { padding ->
        Column(
            modifier = modifier
                .fillMaxSize()
                .background(MaterialTheme.colorScheme.background)
                .padding(padding)
                .verticalScroll(rememberScrollState())
                .padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(16.dp)
        ) {
            // Amount Due Header Card
            Card(
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(20.dp),
                colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface)
            ) {
                Column(
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(20.dp),
                    horizontalAlignment = Alignment.CenterHorizontally
                ) {
                    Text(
                        text = "Booking #${bookingId.takeLast(8)}",
                        style = MaterialTheme.typography.labelMedium,
                        color = MaterialTheme.colorScheme.onSurfaceVariant
                    )
                    Spacer(modifier = Modifier.height(4.dp))
                    Text(
                        text = Formatters.formatPrice(amount),
                        style = MaterialTheme.typography.headlineLarge,
                        fontWeight = FontWeight.ExtraBold,
                        color = Emerald500
                    )
                }
            }

            Text(
                text = "Fast Payment Options",
                style = MaterialTheme.typography.titleMedium,
                fontWeight = FontWeight.Bold
            )

            // Telebirr 1-Tap App Launch Button
            Button(
                onClick = {
                    TelebirrHelper.openTelebirrApp(context, state.telebirrResponse?.paymentUrl ?: "")
                },
                modifier = Modifier
                    .fillMaxWidth()
                    .height(54.dp),
                shape = RoundedCornerShape(14.dp),
                colors = ButtonDefaults.buttonColors(containerColor = TelebirrBlue)
            ) {
                Icon(Icons.Filled.AccountBalanceWallet, "Telebirr", tint = Color.White)
                Spacer(modifier = Modifier.width(10.dp))
                Text("Open TeleBirr App to Pay", fontWeight = FontWeight.Bold, color = Color.White)
            }

            // Telebirr USSD Option (*127#)
            OutlinedButton(
                onClick = { TelebirrHelper.dialTelebirrUssd(context) },
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(14.dp)
            ) {
                Icon(Icons.Filled.Dialpad, "USSD", tint = MaterialTheme.colorScheme.primary)
                Spacer(modifier = Modifier.width(10.dp))
                Text("Dial *127# USSD Payment")
            }

            HorizontalDivider(color = MaterialTheme.colorScheme.surfaceVariant)

            Text(
                text = "Verify Payment",
                style = MaterialTheme.typography.titleMedium,
                fontWeight = FontWeight.Bold
            )

            // Transaction ID Input
            OutlinedTextField(
                value = state.transactionId,
                onValueChange = { viewModel.updateTransactionId(it) },
                label = { Text("TeleBirr Transaction / Reference ID") },
                leadingIcon = { Icon(Icons.Filled.Receipt, "Txn ID") },
                modifier = Modifier.fillMaxWidth(),
                singleLine = true,
                shape = RoundedCornerShape(12.dp)
            )

            // Receipt Photo Upload
            Card(
                modifier = Modifier
                    .fillMaxWidth()
                    .clip(RoundedCornerShape(14.dp))
                    .clickable { imagePickerLauncher.launch("image/*") },
                colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surfaceVariant.copy(alpha = 0.5f))
            ) {
                Column(
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(16.dp),
                    horizontalAlignment = Alignment.CenterHorizontally
                ) {
                    if (state.selectedImageUri != null) {
                        AsyncImage(
                            model = state.selectedImageUri,
                            contentDescription = "Receipt",
                            modifier = Modifier
                                .height(160.dp)
                                .fillMaxWidth()
                                .clip(RoundedCornerShape(10.dp))
                        )
                        Spacer(modifier = Modifier.height(8.dp))
                        Text("Tap to change receipt screenshot", style = MaterialTheme.typography.labelSmall)
                    } else {
                        Icon(Icons.Filled.AddPhotoAlternate, "Upload", modifier = Modifier.size(36.dp), tint = MaterialTheme.colorScheme.primary)
                        Spacer(modifier = Modifier.height(6.dp))
                        Text("Attach TeleBirr SMS / Screenshot", fontWeight = FontWeight.SemiBold)
                        Text("Instant verification by system", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                }
            }
        }
    }
}
