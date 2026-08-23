package com.minadayo.roadways.ui.screens.home

import android.app.Application
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import com.minadayo.roadways.data.local.MinadayoDatabase
import com.minadayo.roadways.data.local.datastore.UserPreferences
import com.minadayo.roadways.data.model.Ticket
import com.minadayo.roadways.data.model.Trip
import com.minadayo.roadways.data.remote.ApiClient
import com.minadayo.roadways.data.repository.TicketRepository
import com.minadayo.roadways.data.repository.TripRepository
import com.minadayo.roadways.domain.model.Resource
import kotlinx.coroutines.flow.*
import kotlinx.coroutines.launch

data class HomeUiState(
    val featuredTrips: List<Trip> = emptyList(),
    val upcomingTicket: Ticket? = null,
    val isLoading: Boolean = false,
    val errorMessage: String? = null,
    val selectedOrigin: String = "Addis Ababa",
    val selectedDestination: String = "Hawassa"
)

class HomeViewModel(application: Application) : AndroidViewModel(application) {

    private val db = MinadayoDatabase.getInstance(application)
    private val api = ApiClient.getApi(application)
    private val tripRepository = TripRepository(api, db.tripDao())
    private val ticketRepository = TicketRepository(api, db.ticketDao())
    private val preferences = UserPreferences(application)

    private val _uiState = MutableStateFlow(HomeUiState())
    val uiState: StateFlow<HomeUiState> = _uiState.asStateFlow()

    init {
        loadHomeData()
    }

    fun loadHomeData() {
        viewModelScope.launch {
            // Stream trips
            tripRepository.getTripsStream().collect { resource ->
                when (resource) {
                    is Resource.Loading -> _uiState.update { it.copy(isLoading = true) }
                    is Resource.Success -> _uiState.update {
                        it.copy(isLoading = false, featuredTrips = resource.data, errorMessage = null)
                    }
                    is Resource.Error -> _uiState.update {
                        it.copy(isLoading = false, errorMessage = resource.message)
                    }
                    else -> {}
                }
            }
        }

        viewModelScope.launch {
            ticketRepository.getUpcomingTicket().collect { ticket ->
                _uiState.update { it.copy(upcomingTicket = ticket) }
            }
        }
    }

    fun updateSearchRoute(origin: String, destination: String) {
        _uiState.update { it.copy(selectedOrigin = origin, selectedDestination = destination) }
    }
}
