package com.minadayo.roadways.ui.screens.payment

import android.app.Application
import android.net.Uri
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import com.minadayo.roadways.data.local.datastore.UserPreferences
import com.minadayo.roadways.data.remote.ApiClient
import com.minadayo.roadways.data.remote.dto.TelebirrInitResponse
import com.minadayo.roadways.data.repository.PaymentRepository
import com.minadayo.roadways.domain.model.Resource
import com.minadayo.roadways.utils.ImageCompressor
import kotlinx.coroutines.flow.*
import kotlinx.coroutines.launch

data class PaymentUiState(
    val bookingId: String = "",
    val amount: Double = 0.0,
    val transactionId: String = "",
    val selectedImageUri: Uri? = null,
    val isUploadingReceipt: Boolean = false,
    val isTelebirrLoading: Boolean = false,
    val telebirrResponse: TelebirrInitResponse? = null,
    val paymentSuccess: Boolean = false,
    val errorMessage: String? = null
)

class PaymentViewModel(application: Application) : AndroidViewModel(application) {

    private val api = ApiClient.getApi(application)
    private val paymentRepository = PaymentRepository(api)
    private val preferences = UserPreferences(application)

    private val _uiState = MutableStateFlow(PaymentUiState())
    val uiState: StateFlow<PaymentUiState> = _uiState.asStateFlow()

    fun initPayment(bookingId: String, amount: Double) {
        _uiState.update { it.copy(bookingId = bookingId, amount = amount) }
    }

    fun updateTransactionId(txnId: String) = _uiState.update { it.copy(transactionId = txnId) }
    fun updateReceiptImage(uri: Uri?) = _uiState.update { it.copy(selectedImageUri = uri) }

    fun launchTelebirrPayment() {
        val state = _uiState.value
        viewModelScope.launch {
            _uiState.update { it.copy(isTelebirrLoading = true) }
            val result = paymentRepository.initiateTelebirr(
                bookingId = state.bookingId,
                amount = state.amount,
                subject = "Minadayo Roadways Bus Ticket #${state.bookingId}"
            )
            when (result) {
                is Resource.Success -> {
                    _uiState.update { it.copy(isTelebirrLoading = false, telebirrResponse = result.data) }
                }
                is Resource.Error -> {
                    _uiState.update { it.copy(isTelebirrLoading = false, errorMessage = result.message) }
                }
                else -> {}
            }
        }
    }

    fun submitReceiptPayment(onSuccess: () -> Unit) {
        val state = _uiState.value
        if (state.transactionId.isBlank() && state.selectedImageUri == null) return

        viewModelScope.launch {
            _uiState.update { it.copy(isUploadingReceipt = true) }
            val userId = preferences.userId.first() ?: "user_anon"

            var base64Image = ""
            state.selectedImageUri?.let { uri ->
                base64Image = ImageCompressor.compressToBase64(getApplication(), uri) ?: ""
            }

            val result = paymentRepository.submitReceipt(
                bookingId = state.bookingId,
                userId = userId,
                transactionId = state.transactionId,
                amount = state.amount,
                imageBase64 = base64Image
            )

            when (result) {
                is Resource.Success -> {
                    _uiState.update { it.copy(isUploadingReceipt = false, paymentSuccess = true) }
                    onSuccess()
                }
                is Resource.Error -> {
                    _uiState.update { it.copy(isUploadingReceipt = false, errorMessage = result.message) }
                }
                else -> {}
            }
        }
    }
}
