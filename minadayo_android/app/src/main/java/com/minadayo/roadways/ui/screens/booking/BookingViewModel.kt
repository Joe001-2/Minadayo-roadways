package com.minadayo.roadways.ui.screens.booking

import android.app.Application
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import com.minadayo.roadways.data.local.datastore.UserPreferences
import com.minadayo.roadways.data.model.Booking
import com.minadayo.roadways.data.remote.ApiClient
import com.minadayo.roadways.data.remote.dto.CreateBookingRequest
import com.minadayo.roadways.data.repository.BookingRepository
import com.minadayo.roadways.domain.model.Resource
import kotlinx.coroutines.flow.*
import kotlinx.coroutines.launch

data class BookingUiState(
    val passengerName: String = "",
    val passengerPhone: String = "",
    val faydaIdNumber: String = "",
    val selectedSeats: List<Int> = emptyList(),
    val totalFare: Double = 0.0,
    val isLoading: Boolean = false,
    val bookingResult: Resource<Booking> = Resource.Idle
)

class BookingViewModel(application: Application) : AndroidViewModel(application) {

    private val api = ApiClient.getApi(application)
    private val bookingRepository = BookingRepository(api)
    private val preferences = UserPreferences(application)

    private val _uiState = MutableStateFlow(BookingUiState())
    val uiState: StateFlow<BookingUiState> = _uiState.asStateFlow()

    init {
        viewModelScope.launch {
            combine(
                preferences.fullName,
                preferences.phoneNumber,
                preferences.isFaydaVerified
            ) { name, phone, verified ->
                Triple(name ?: "", phone ?: "", verified)
            }.collect { (name, phone, _) ->
                _uiState.update {
                    it.copy(
                        passengerName = if (it.passengerName.isBlank()) name else it.passengerName,
                        passengerPhone = if (it.passengerPhone.isBlank()) phone else it.passengerPhone
                    )
                }
            }
        }
    }

    fun initBookingData(seats: List<Int>, fare: Double) {
        _uiState.update { it.copy(selectedSeats = seats, totalFare = fare) }
    }

    fun updateName(name: String) = _uiState.update { it.copy(passengerName = name) }
    fun updatePhone(phone: String) = _uiState.update { it.copy(passengerPhone = phone) }
    fun updateFaydaId(id: String) = _uiState.update { it.copy(faydaIdNumber = id) }

    fun submitBooking(tripId: String, onBookingCreated: (String) -> Unit) {
        val state = _uiState.value
        if (state.passengerName.isBlank() || state.passengerPhone.isBlank()) return

        viewModelScope.launch {
            _uiState.update { it.copy(isLoading = true) }
            val userId = preferences.userId.first() ?: "user_${System.currentTimeMillis()}"

            val request = CreateBookingRequest(
                tripId = tripId,
                userId = userId,
                passengerName = state.passengerName,
                passengerPhone = state.passengerPhone,
                faydaIdNumber = state.faydaIdNumber,
                seatNumbers = state.selectedSeats,
                paymentMethod = "telebirr"
            )

            val result = bookingRepository.createBooking(request)
            _uiState.update { it.copy(isLoading = false, bookingResult = result) }

            if (result is Resource.Success) {
                onBookingCreated(result.data.id)
            }
        }
    }
}
