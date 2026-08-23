package com.minadayo.roadways.data.repository

import com.minadayo.roadways.data.local.dao.TicketDao
import com.minadayo.roadways.data.local.entity.TicketEntity
import com.minadayo.roadways.data.model.Booking
import com.minadayo.roadways.data.model.Ticket
import com.minadayo.roadways.data.remote.MinadayoApi
import com.minadayo.roadways.data.remote.dto.CreateBookingRequest
import com.minadayo.roadways.data.remote.dto.VerifyTicketRequest
import com.minadayo.roadways.domain.model.Resource
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.*
import kotlinx.serialization.encodeToString
import kotlinx.serialization.json.Json

class BookingRepository(
    private val api: MinadayoApi
) {
    suspend fun createBooking(request: CreateBookingRequest): Resource<Booking> = try {
        val response = api.createBooking(request)
        if (response.isSuccessful && response.body() != null) {
            Resource.Success(response.body()!!)
        } else {
            Resource.Error("Booking failed: ${response.message()}")
        }
    } catch (e: Exception) {
        Resource.Error("Network error: ${e.localizedMessage}", e)
    }

    suspend fun getUserBookings(userId: String): Resource<List<Booking>> = try {
        val response = api.getUserBookings(userId)
        if (response.isSuccessful && response.body() != null) {
            Resource.Success(response.body()!!)
        } else {
            Resource.Error("Failed to fetch bookings: ${response.message()}")
        }
    } catch (e: Exception) {
        Resource.Error("Error: ${e.localizedMessage}", e)
    }
}

class TicketRepository(
    private val api: MinadayoApi,
    private val dao: TicketDao,
    private val json: Json = Json { ignoreUnknownKeys = true }
) {
    fun getUserTicketsStream(userId: String): Flow<Resource<List<Ticket>>> = flow {
        emit(Resource.Loading)

        // 1. Emit from local Room database immediately (Offline-First!)
        val localEntities = dao.getAllTickets().first()
        if (localEntities.isNotEmpty()) {
            val domainTickets = localEntities.map { entity ->
                val seats: List<Int> = try { json.decodeFromString(entity.seatNumbersJson) } catch (e: Exception) { emptyList() }
                entity.toDomain(seats)
            }
            emit(Resource.Success(domainTickets))
        }

        // 2. Refresh from remote API
        try {
            val response = api.getUserTickets(userId)
            if (response.isSuccessful && response.body() != null) {
                val remoteTickets = response.body()!!
                val entities = remoteTickets.map { ticket ->
                    TicketEntity(
                        id = ticket.id,
                        bookingId = ticket.bookingId,
                        tripId = ticket.tripId,
                        ticketCode = ticket.ticketCode,
                        qrCodeData = ticket.qrCodeData,
                        passengerName = ticket.passengerName,
                        passengerPhone = ticket.passengerPhone,
                        origin = ticket.origin,
                        destination = ticket.destination,
                        departureDate = ticket.departureDate,
                        departureTime = ticket.departureTime,
                        seatNumbersJson = json.encodeToString(ticket.seatNumbers),
                        totalFare = ticket.totalFare,
                        vehicleInfo = ticket.vehicleInfo,
                        driverName = ticket.driverName,
                        driverPhone = ticket.driverPhone,
                        status = ticket.status,
                        createdAt = ticket.createdAt,
                        verifiedAt = ticket.verifiedAt,
                        verifiedBy = ticket.verifiedBy
                    )
                }
                dao.insertTickets(entities)
                emit(Resource.Success(remoteTickets))
            }
        } catch (e: Exception) {
            if (localEntities.isEmpty()) {
                emit(Resource.Error("Network error: ${e.localizedMessage}", e))
            }
        }
    }.flowOn(Dispatchers.IO)

    fun getUpcomingTicket(): Flow<Ticket?> = dao.getNextUpcomingTicket().map { entity ->
        entity?.let {
            val seats: List<Int> = try { json.decodeFromString(it.seatNumbersJson) } catch (e: Exception) { emptyList() }
            it.toDomain(seats)
        }
    }.flowOn(Dispatchers.IO)

    suspend fun verifyTicket(code: String, driverId: String): Resource<Ticket> = try {
        val response = api.verifyTicket(VerifyTicketRequest(ticketCode = code, verifiedBy = driverId))
        if (response.isSuccessful && response.body() != null) {
            val ticket = response.body()!!
            dao.updateVerificationStatus(
                code = code,
                status = "used",
                verifiedAt = System.currentTimeMillis().toString(),
                verifiedBy = driverId
            )
            Resource.Success(ticket)
        } else {
            Resource.Error("Ticket verification failed: ${response.message()}")
        }
    } catch (e: Exception) {
        Resource.Error("Error verifying ticket: ${e.localizedMessage}", e)
    }
}
