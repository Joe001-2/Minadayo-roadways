package com.minadayo.roadways.data.model

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable

@Serializable
data class Trip(
    @SerialName("trip_id")
    val id: String = "",
    @SerialName("origin")
    val origin: String = "",
    @SerialName("destination")
    val destination: String = "",
    @SerialName("departure_date")
    val departureDate: String = "",
    @SerialName("departure_time")
    val departureTime: String = "",
    @SerialName("arrival_time")
    val arrivalTime: String = "",
    @SerialName("fare_price")
    val farePrice: Double = 0.0,
    @SerialName("total_seats")
    val totalSeats: Int = 14,
    @SerialName("available_seats")
    val availableSeats: Int = 14,
    @SerialName("vehicle_info")
    val vehicleInfo: String = "Toyota HiAce Minibus",
    @SerialName("driver_name")
    val driverName: String = "",
    @SerialName("driver_phone")
    val driverPhone: String = "",
    @SerialName("driver_telegram_id")
    val driverTelegramId: String = "",
    @SerialName("notes")
    val notes: String = "",
    @SerialName("status")
    val status: String = "active", // active, completed, cancelled, departed
    @SerialName("created_at")
    val createdAt: String = "",
    @SerialName("tags")
    val tags: List<String> = emptyList(),
    @SerialName("occupied_seats")
    val occupiedSeats: List<Int> = emptyList()
) {
    val isAvailable: Boolean
        get() = status.equals("active", ignoreCase = true) && availableSeats > 0

    val routeTitle: String
        get() = "$origin → $destination"
}
