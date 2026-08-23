package com.minadayo.roadways.ui.screens.seat_picker

import android.app.Application
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import com.minadayo.roadways.data.local.MinadayoDatabase
import com.minadayo.roadways.data.model.Trip
import com.minadayo.roadways.data.remote.ApiClient
import com.minadayo.roadways.data.remote.FirebaseRealtimeManager
import com.minadayo.roadways.data.repository.TripRepository
import kotlinx.coroutines.flow.*
import kotlinx.coroutines.launch

data class SeatSelectionUiState(
    val trip: Trip? = null,
    val occupiedSeats: List<Int> = emptyList(),
    val selectedSeats: Set<Int> = emptySet(),
    val totalFare: Double = 0.0,
    val isLoading: Boolean = true,
    val errorMessage: String? = null
)

class SeatSelectionViewModel(application: Application) : AndroidViewModel(application) {

    private val db = MinadayoDatabase.getInstance(application)
    private val api = ApiClient.getApi(application)
    private val tripRepository = TripRepository(api, db.tripDao())

    private val _uiState = MutableStateFlow(SeatSelectionUiState())
    val uiState: StateFlow<SeatSelectionUiState> = _uiState.asStateFlow()

    fun loadTrip(tripId: String) {
        viewModelScope.launch {
            _uiState.update { it.copy(isLoading = true) }

            // 1. Fetch Trip from repository
            tripRepository.getTripById(tripId).collect { trip ->
                if (trip != null) {
                    _uiState.update {
                        it.copy(
                            trip = trip,
                            occupiedSeats = trip.occupiedSeats,
                            isLoading = false
                        )
                    }
                }
            }
        }

        // 2. Attach live Firebase Realtime Database listener for occupied seats
        viewModelScope.launch {
            FirebaseRealtimeManager.listenToOccupiedSeats(tripId).collect { occupied ->
                _uiState.update { state ->
                    // Deselect any seats that were just taken by another user
                    val updatedSelected = state.selectedSeats.filter { !occupied.contains(it) }.toSet()
                    val fare = (state.trip?.farePrice ?: 0.0) * updatedSelected.size
                    state.copy(
                        occupiedSeats = occupied,
                        selectedSeats = updatedSelected,
                        totalFare = fare
                    )
                }
            }
        }
    }

    fun toggleSeat(seatNumber: Int) {
        _uiState.update { state ->
            if (state.occupiedSeats.contains(seatNumber)) return@update state

            val currentSelected = state.selectedSeats.toMutableSet()
            if (currentSelected.contains(seatNumber)) {
                currentSelected.remove(seatNumber)
            } else {
                currentSelected.add(seatNumber)
            }

            val fare = (state.trip?.farePrice ?: 0.0) * currentSelected.size
            state.copy(selectedSeats = currentSelected, totalFare = fare)
        }
    }
}
