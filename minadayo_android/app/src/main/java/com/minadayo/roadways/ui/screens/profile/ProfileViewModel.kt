package com.minadayo.roadways.ui.screens.profile

import android.app.Application
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import com.minadayo.roadways.data.local.MinadayoDatabase
import com.minadayo.roadways.data.local.datastore.UserPreferences
import com.minadayo.roadways.data.model.User
import com.minadayo.roadways.data.remote.ApiClient
import com.minadayo.roadways.data.repository.UserRepository
import com.minadayo.roadways.domain.model.Resource
import kotlinx.coroutines.flow.*
import kotlinx.coroutines.launch

data class ProfileUiState(
    val user: User? = null,
    val isFaydaVerified: Boolean = false,
    val userRole: String = "user",
    val isDriverOrAdmin: Boolean = false,
    val isVerifyingFayda: Boolean = false,
    val faydaResult: Resource<User> = Resource.Idle,
    val appLanguage: String = "en",
    val isDarkMode: Boolean = false
)

class ProfileViewModel(application: Application) : AndroidViewModel(application) {

    private val db = MinadayoDatabase.getInstance(application)
    private val api = ApiClient.getApi(application)
    private val preferences = UserPreferences(application)
    private val userRepository = UserRepository(api, db.userDao(), preferences)

    private val _uiState = MutableStateFlow(ProfileUiState())
    val uiState: StateFlow<ProfileUiState> = _uiState.asStateFlow()

    init {
        loadProfile()
    }

    fun loadProfile() {
        viewModelScope.launch {
            combine(
                preferences.userId,
                preferences.fullName,
                preferences.phoneNumber,
                preferences.userRole,
                preferences.isFaydaVerified
            ) { userId, name, phone, role, verified ->
                User(
                    id = userId ?: "user_default",
                    fullName = name ?: "Passenger",
                    phoneNumber = phone ?: "+251911234567",
                    role = role,
                    faydaVerified = verified
                )
            }.collect { user ->
                _uiState.update {
                    it.copy(
                        user = user,
                        isFaydaVerified = user.faydaVerified,
                        userRole = user.role,
                        isDriverOrAdmin = user.isDriver || user.isAdmin
                    )
                }
            }
        }
    }

    fun verifyFayda(faydaNumber: String, fullName: String) {
        val user = _uiState.value.user ?: return
        viewModelScope.launch {
            _uiState.update { it.copy(isVerifyingFayda = true) }
            val result = userRepository.verifyFaydaId(user.id, faydaNumber, fullName)
            _uiState.update {
                it.copy(
                    isVerifyingFayda = false,
                    faydaResult = result,
                    isFaydaVerified = result is Resource.Success
                )
            }
        }
    }

    fun toggleRoleForDemo(newRole: String) {
        viewModelScope.launch {
            val user = _uiState.value.user ?: return@launch
            preferences.saveSession(user.id, user.phoneNumber, user.fullName, newRole)
        }
    }
}
