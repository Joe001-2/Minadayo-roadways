package com.minadayo.roadways.data.remote.dto

import com.minadayo.roadways.data.model.Booking
import com.minadayo.roadways.data.model.Ticket
import com.minadayo.roadways.data.model.Trip
import com.minadayo.roadways.data.model.User
import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable

@Serializable
data class CreateBookingRequest(
    @SerialName("trip_id")
    val tripId: String,
    @SerialName("user_id")
    val userId: String,
    @SerialName("passenger_name")
    val passengerName: String,
    @SerialName("passenger_phone")
    val passengerPhone: String,
    @SerialName("fayda_id_number")
    val faydaIdNumber: String = "",
    @SerialName("seat_numbers")
    val seatNumbers: List<Int>,
    @SerialName("payment_method")
    val paymentMethod: String = "telebirr"
)

@Serializable
data class TelebirrInitRequest(
    @SerialName("outTradeNo")
    val outTradeNo: String,
    @SerialName("totalAmount")
    val totalAmount: String,
    @SerialName("subject")
    val subject: String
)

@Serializable
data class TelebirrInitResponse(
    @SerialName("success")
    val success: Boolean,
    @SerialName("payment_id")
    val paymentId: String? = null,
    @SerialName("payment_url")
    val paymentUrl: String? = null,
    @SerialName("qr_code")
    val qrCode: String? = null,
    @SerialName("error")
    val error: String? = null
)

@Serializable
data class SubmitReceiptRequest(
    @SerialName("booking_id")
    val bookingId: String,
    @SerialName("user_id")
    val userId: String,
    @SerialName("transaction_id")
    val transactionId: String,
    @SerialName("amount")
    val amount: Double,
    @SerialName("receipt_base64")
    val receiptBase64: String = ""
)

@Serializable
data class VerifyTicketRequest(
    @SerialName("ticket_code")
    val ticketCode: String,
    @SerialName("verified_by")
    val verifiedBy: String
)

@Serializable
data class ApiResponse<T>(
    @SerialName("success")
    val success: Boolean = true,
    @SerialName("data")
    val data: T? = null,
    @SerialName("message")
    val message: String? = null,
    @SerialName("error")
    val error: String? = null
)
