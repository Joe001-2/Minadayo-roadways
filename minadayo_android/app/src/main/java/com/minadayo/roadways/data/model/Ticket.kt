package com.minadayo.roadways.data.model

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable

@Serializable
data class Ticket(
    @SerialName("ticket_id")
    val id: String = "",
    @SerialName("booking_id")
    val bookingId: String = "",
    @SerialName("trip_id")
    val tripId: String = "",
    @SerialName("ticket_code")
    val ticketCode: String = "",
    @SerialName("qr_code_data")
    val qrCodeData: String = "",
    @SerialName("passenger_name")
    val passengerName: String = "",
    @SerialName("passenger_phone")
    val passengerPhone: String = "",
    @SerialName("origin")
    val origin: String = "",
    @SerialName("destination")
    val destination: String = "",
    @SerialName("departure_date")
    val departureDate: String = "",
    @SerialName("departure_time")
    val departureTime: String = "",
    @SerialName("seat_numbers")
    val seatNumbers: List<Int> = emptyList(),
    @SerialName("total_fare")
    val totalFare: Double = 0.0,
    @SerialName("vehicle_info")
    val vehicleInfo: String = "",
    @SerialName("driver_name")
    val driverName: String = "",
    @SerialName("driver_phone")
    val driverPhone: String = "",
    @SerialName("status")
    val status: String = "active", // active, used, expired, cancelled
    @SerialName("created_at")
    val createdAt: String = "",
    @SerialName("verified_at")
    val verifiedAt: String = "",
    @SerialName("verified_by")
    val verifiedBy: String = ""
) {
    val seatNumbersFormatted: String
        get() = seatNumbers.joinToString(", ") { "Seat $it" }

    val isValid: Boolean
        get() = status.equals("active", ignoreCase = true)
}
