package com.minadayo.roadways.data.model

import kotlinx.serialization.Serializable

enum class SeatStatus {
    AVAILABLE,
    SELECTED,
    OCCUPIED,
    DRIVER,
    LOCKED
}

@Serializable
data class Seat(
    val seatNumber: Int,
    val row: Int,
    val column: Int,
    val status: SeatStatus = SeatStatus.AVAILABLE,
    val isDriver: Boolean = false,
    val isAisle: Boolean = false,
    val label: String = seatNumber.toString()
)
