package com.minadayo.roadways.data.local.datastore

import android.content.Context
import androidx.datastore.core.DataStore
import androidx.datastore.preferences.core.Preferences
import androidx.datastore.preferences.core.booleanPreferencesKey
import androidx.datastore.preferences.core.edit
import androidx.datastore.preferences.core.stringPreferencesKey
import androidx.datastore.preferences.preferencesDataStore
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.map

val Context.dataStore: DataStore<Preferences> by preferencesDataStore(name = "user_preferences")

class UserPreferences(private val context: Context) {

    companion object {
        val KEY_USER_ID = stringPreferencesKey("user_id")
        val KEY_AUTH_TOKEN = stringPreferencesKey("auth_token")
        val KEY_PHONE_NUMBER = stringPreferencesKey("phone_number")
        val KEY_FULL_NAME = stringPreferencesKey("full_name")
        val KEY_USER_ROLE = stringPreferencesKey("user_role")
        val KEY_FAYDA_ID = stringPreferencesKey("fayda_id")
        val KEY_IS_FAYDA_VERIFIED = booleanPreferencesKey("is_fayda_verified")
        val KEY_DARK_MODE = booleanPreferencesKey("dark_mode")
        val KEY_LANGUAGE = stringPreferencesKey("app_language")
    }

    val userId: Flow<String?> = context.dataStore.data.map { it[KEY_USER_ID] }
    val authToken: Flow<String?> = context.dataStore.data.map { it[KEY_AUTH_TOKEN] }
    val phoneNumber: Flow<String?> = context.dataStore.data.map { it[KEY_PHONE_NUMBER] }
    val fullName: Flow<String?> = context.dataStore.data.map { it[KEY_FULL_NAME] }
    val userRole: Flow<String> = context.dataStore.data.map { it[KEY_USER_ROLE] ?: "user" }
    val isFaydaVerified: Flow<Boolean> = context.dataStore.data.map { it[KEY_IS_FAYDA_VERIFIED] ?: false }
    val darkMode: Flow<Boolean?> = context.dataStore.data.map { it[KEY_DARK_MODE] }
    val appLanguage: Flow<String> = context.dataStore.data.map { it[KEY_LANGUAGE] ?: "en" }

    suspend fun saveSession(
        userId: String,
        phone: String,
        name: String,
        role: String,
        token: String = ""
    ) {
        context.dataStore.edit { prefs ->
            prefs[KEY_USER_ID] = userId
            prefs[KEY_PHONE_NUMBER] = phone
            prefs[KEY_FULL_NAME] = name
            prefs[KEY_USER_ROLE] = role
            if (token.isNotBlank()) prefs[KEY_AUTH_TOKEN] = token
        }
    }

    suspend fun setFaydaVerified(faydaId: String, verified: Boolean) {
        context.dataStore.edit { prefs ->
            prefs[KEY_FAYDA_ID] = faydaId
            prefs[KEY_IS_FAYDA_VERIFIED] = verified
        }
    }

    suspend fun setDarkMode(enabled: Boolean) {
        context.dataStore.edit { prefs ->
            prefs[KEY_DARK_MODE] = enabled
        }
    }

    suspend fun setLanguage(lang: String) {
        context.dataStore.edit { prefs ->
            prefs[KEY_LANGUAGE] = lang
        }
    }

    suspend fun clearSession() {
        context.dataStore.edit { prefs ->
            prefs.remove(KEY_USER_ID)
            prefs.remove(KEY_AUTH_TOKEN)
            prefs.remove(KEY_PHONE_NUMBER)
            prefs.remove(KEY_FULL_NAME)
            prefs.remove(KEY_USER_ROLE)
        }
    }
}
