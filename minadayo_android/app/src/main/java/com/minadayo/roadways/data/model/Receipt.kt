package com.minadayo.roadways.data.model

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable

@Serializable
data class Receipt(
    @SerialName("receipt_id")
    val id: String = "",
    @SerialName("booking_id")
    val bookingId: String = "",
    @SerialName("user_id")
    val userId: String = "",
    @SerialName("amount")
    val amount: Double = 0.0,
    @SerialName("payment_method")
    val paymentMethod: String = "telebirr",
    @SerialName("transaction_id")
    val transactionId: String = "",
    @SerialName("image_url")
    val imageUrl: String = "",
    @SerialName("status")
    val status: String = "pending", // pending, approved, rejected
    @SerialName("submitted_at")
    val submittedAt: String = "",
    @SerialName("reviewed_at")
    val reviewedAt: String = "",
    @SerialName("reviewed_by")
    val reviewedBy: String = "",
    @SerialName("rejection_reason")
    val rejectionReason: String = ""
)

@Serializable
data class FaydaVerification(
    @SerialName("fayda_id_number")
    val faydaIdNumber: String = "",
    @SerialName("full_name")
    val fullName: String = "",
    @SerialName("fayda_id_url")
    val faydaIdUrl: String = "",
    @SerialName("qr_data")
    val qrData: String = "",
    @SerialName("verified")
    val verified: Boolean = false,
    @SerialName("verified_at")
    val verifiedAt: String = ""
)
