package com.minadayo.roadways.data.model

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable

@Serializable
data class Booking(
    @SerialName("booking_id")
    val id: String = "",
    @SerialName("trip_id")
    val tripId: String = "",
    @SerialName("user_id")
    val userId: String = "",
    @SerialName("passenger_name")
    val passengerName: String = "",
    @SerialName("passenger_phone")
    val passengerPhone: String = "",
    @SerialName("fayda_id_number")
    val faydaIdNumber: String = "",
    @SerialName("seat_numbers")
    val seatNumbers: List<Int> = emptyList(),
    @SerialName("seat_count")
    val seatCount: Int = 1,
    @SerialName("total_fare")
    val totalFare: Double = 0.0,
    @SerialName("status")
    val status: String = "pending_payment", // pending_payment, confirmed, cancelled, completed
    @SerialName("payment_method")
    val paymentMethod: String = "telebirr", // telebirr, cash, bank_transfer
    @SerialName("payment_status")
    val paymentStatus: String = "unpaid", // unpaid, pending_verification, paid, rejected
    @SerialName("telebirr_transaction_id")
    val telebirrTransactionId: String = "",
    @SerialName("receipt_url")
    val receiptUrl: String = "",
    @SerialName("created_at")
    val createdAt: String = "",
    @SerialName("confirmed_at")
    val confirmedAt: String = ""
)
