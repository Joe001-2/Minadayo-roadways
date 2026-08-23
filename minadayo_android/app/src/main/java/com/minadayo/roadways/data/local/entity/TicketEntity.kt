package com.minadayo.roadways.data.local.entity

import androidx.room.Entity
import androidx.room.PrimaryKey
import com.minadayo.roadways.data.model.Ticket
import com.minadayo.roadways.data.model.User

@Entity(tableName = "tickets")
data class TicketEntity(
    @PrimaryKey
    val id: String,
    val bookingId: String,
    val tripId: String,
    val ticketCode: String,
    val qrCodeData: String,
    val passengerName: String,
    val passengerPhone: String,
    val origin: String,
    val destination: String,
    val departureDate: String,
    val departureTime: String,
    val seatNumbersJson: String,
    val totalFare: Double,
    val vehicleInfo: String,
    val driverName: String,
    val driverPhone: String,
    val status: String,
    val createdAt: String,
    val verifiedAt: String,
    val verifiedBy: String,
    val cachedAt: Long = System.currentTimeMillis()
) {
    fun toDomain(seatNumbers: List<Int>): Ticket = Ticket(
        id = id,
        bookingId = bookingId,
        tripId = tripId,
        ticketCode = ticketCode,
        qrCodeData = qrCodeData,
        passengerName = passengerName,
        passengerPhone = passengerPhone,
        origin = origin,
        destination = destination,
        departureDate = departureDate,
        departureTime = departureTime,
        seatNumbers = seatNumbers,
        totalFare = totalFare,
        vehicleInfo = vehicleInfo,
        driverName = driverName,
        driverPhone = driverPhone,
        status = status,
        createdAt = createdAt,
        verifiedAt = verifiedAt,
        verifiedBy = verifiedBy
    )
}

@Entity(tableName = "users")
data class UserEntity(
    @PrimaryKey
    val id: String,
    val phoneNumber: String,
    val firstName: String,
    val lastName: String,
    val fullName: String,
    val username: String,
    val role: String,
    val profilePictureUrl: String,
    val faydaIdNumber: String,
    val faydaIdFormatted: String,
    val faydaVerified: Boolean,
    val faydaVerifiedAt: String,
    val faydaIdUrl: String,
    val ridesCompleted: Int,
    val rating: Float,
    val isBanned: Boolean
) {
    fun toDomain(): User = User(
        id = id,
        phoneNumber = phoneNumber,
        firstName = firstName,
        lastName = lastName,
        fullName = fullName,
        username = username,
        role = role,
        profilePictureUrl = profilePictureUrl,
        faydaIdNumber = faydaIdNumber,
        faydaIdFormatted = faydaIdFormatted,
        faydaVerified = faydaVerified,
        faydaVerifiedAt = faydaVerifiedAt,
        faydaIdUrl = faydaIdUrl,
        ridesCompleted = ridesCompleted,
        rating = rating,
        isBanned = isBanned
    )
}
