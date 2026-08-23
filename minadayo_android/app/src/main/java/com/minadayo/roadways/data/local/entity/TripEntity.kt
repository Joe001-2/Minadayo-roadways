package com.minadayo.roadways.data.local.entity

import androidx.room.Entity
import androidx.room.PrimaryKey
import com.minadayo.roadways.data.model.Trip

@Entity(tableName = "trips")
data class TripEntity(
    @PrimaryKey
    val id: String,
    val origin: String,
    val destination: String,
    val departureDate: String,
    val departureTime: String,
    val arrivalTime: String,
    val farePrice: Double,
    val totalSeats: Int,
    val availableSeats: Int,
    val vehicleInfo: String,
    val driverName: String,
    val driverPhone: String,
    val driverTelegramId: String,
    val notes: String,
    val status: String,
    val createdAt: String,
    val tagsJson: String,
    val occupiedSeatsJson: String,
    val lastUpdated: Long = System.currentTimeMillis()
) {
    fun toDomain(tags: List<String>, occupied: List<Int>): Trip = Trip(
        id = id,
        origin = origin,
        destination = destination,
        departureDate = departureDate,
        departureTime = departureTime,
        arrivalTime = arrivalTime,
        farePrice = farePrice,
        totalSeats = totalSeats,
        availableSeats = availableSeats,
        vehicleInfo = vehicleInfo,
        driverName = driverName,
        driverPhone = driverPhone,
        driverTelegramId = driverTelegramId,
        notes = notes,
        status = status,
        createdAt = createdAt,
        tags = tags,
        occupiedSeats = occupied
    )

    companion object {
        fun fromDomain(trip: Trip, tagsJson: String, occupiedJson: String): TripEntity = TripEntity(
            id = trip.id,
            origin = trip.origin,
            destination = trip.destination,
            departureDate = trip.departureDate,
            departureTime = trip.departureTime,
            arrivalTime = trip.arrivalTime,
            farePrice = trip.farePrice,
            totalSeats = trip.totalSeats,
            availableSeats = trip.availableSeats,
            vehicleInfo = trip.vehicleInfo,
            driverName = trip.driverName,
            driverPhone = trip.driverPhone,
            driverTelegramId = trip.driverTelegramId,
            notes = trip.notes,
            status = trip.status,
            createdAt = trip.createdAt,
            tagsJson = tagsJson,
            occupiedSeatsJson = occupiedJson
        )
    }
}
