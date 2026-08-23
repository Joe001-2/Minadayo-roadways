package com.minadayo.roadways.ui.screens.ticket

import android.app.Application
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import com.minadayo.roadways.data.local.MinadayoDatabase
import com.minadayo.roadways.data.local.datastore.UserPreferences
import com.minadayo.roadways.data.model.Ticket
import com.minadayo.roadways.data.remote.ApiClient
import com.minadayo.roadways.data.repository.TicketRepository
import com.minadayo.roadways.domain.model.Resource
import kotlinx.coroutines.flow.*
import kotlinx.coroutines.launch

data class TicketUiState(
    val tickets: List<Ticket> = emptyList(),
    val selectedTicket: Ticket? = null,
    val isLoading: Boolean = false,
    val errorMessage: String? = null
)

class TicketViewModel(application: Application) : AndroidViewModel(application) {

    private val db = MinadayoDatabase.getInstance(application)
    private val api = ApiClient.getApi(application)
    private val ticketRepository = TicketRepository(api, db.ticketDao())
    private val preferences = UserPreferences(application)

    private val _uiState = MutableStateFlow(TicketUiState())
    val uiState: StateFlow<TicketUiState> = _uiState.asStateFlow()

    init {
        loadUserTickets()
    }

    fun loadUserTickets() {
        viewModelScope.launch {
            val userId = preferences.userId.first() ?: "user_default"
            ticketRepository.getUserTicketsStream(userId).collect { resource ->
                when (resource) {
                    is Resource.Loading -> _uiState.update { it.copy(isLoading = true) }
                    is Resource.Success -> _uiState.update {
                        it.copy(isLoading = false, tickets = resource.data, errorMessage = null)
                    }
                    is Resource.Error -> _uiState.update {
                        it.copy(isLoading = false, errorMessage = resource.message)
                    }
                    else -> {}
                }
            }
        }
    }

    fun loadSingleTicket(ticketId: String) {
        viewModelScope.launch {
            val found = _uiState.value.tickets.find { it.id == ticketId || it.bookingId == ticketId }
            _uiState.update { it.copy(selectedTicket = found) }
        }
    }
}
