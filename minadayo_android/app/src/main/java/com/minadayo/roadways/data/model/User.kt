package com.minadayo.roadways.data.model

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable

@Serializable
data class User(
    @SerialName("telegram_id")
    val id: String = "",
    @SerialName("phone_number")
    val phoneNumber: String = "",
    @SerialName("first_name")
    val firstName: String = "",
    @SerialName("last_name")
    val lastName: String = "",
    @SerialName("full_name")
    val fullName: String = "",
    @SerialName("username")
    val username: String = "",
    @SerialName("role")
    val role: String = "user", // "user", "driver", "admin", "superadmin"
    @SerialName("profile_picture_url")
    val profilePictureUrl: String = "",
    @SerialName("fayda_id_number")
    val faydaIdNumber: String = "",
    @SerialName("fayda_id_formatted")
    val faydaIdFormatted: String = "",
    @SerialName("fayda_verified")
    val faydaVerified: Boolean = false,
    @SerialName("fayda_verified_at")
    val faydaVerifiedAt: String = "",
    @SerialName("fayda_id_url")
    val faydaIdUrl: String = "",
    @SerialName("rides_completed")
    val ridesCompleted: Int = 0,
    @SerialName("rating")
    val rating: Float = 5.0f,
    @SerialName("is_banned")
    val isBanned: Boolean = false
) {
    val displayName: String
        get() = fullName.ifBlank { "$firstName $lastName".trim().ifBlank { phoneNumber } }

    val isDriver: Boolean
        get() = role.equals("driver", ignoreCase = true)

    val isAdmin: Boolean
        get() = role.equals("admin", ignoreCase = true) || role.equals("superadmin", ignoreCase = true)
}
