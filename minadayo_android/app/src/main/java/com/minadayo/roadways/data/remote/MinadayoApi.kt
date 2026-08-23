package com.minadayo.roadways.data.remote

import com.minadayo.roadways.data.model.Booking
import com.minadayo.roadways.data.model.Receipt
import com.minadayo.roadways.data.model.Ticket
import com.minadayo.roadways.data.model.Trip
import com.minadayo.roadways.data.model.User
import com.minadayo.roadways.data.remote.dto.*
import retrofit2.Response
import retrofit2.http.*

interface MinadayoApi {

    // Trips
    @GET("api/v1/trips")
    suspend fun getTrips(): Response<List<Trip>>

    @GET("api/v1/trips/{id}")
    suspend fun getTripById(@Path("id") tripId: String): Response<Trip>

    @POST("api/v1/trips")
    suspend fun createTrip(@Body trip: Trip): Response<Trip>

    // Bookings
    @POST("api/v1/bookings")
    suspend fun createBooking(@Body request: CreateBookingRequest): Response<Booking>

    @GET("api/v1/bookings/user/{userId}")
    suspend fun getUserBookings(@Path("userId") userId: String): Response<List<Booking>>

    // Tickets
    @GET("api/v1/tickets/booking/{bookingId}")
    suspend fun getTicketByBookingId(@Path("bookingId") bookingId: String): Response<Ticket>

    @GET("api/v1/tickets/user/{userId}")
    suspend fun getUserTickets(@Path("userId") userId: String): Response<List<Ticket>>

    @POST("api/v1/tickets/verify")
    suspend fun verifyTicket(@Body request: VerifyTicketRequest): Response<Ticket>

    // Telebirr & Payments
    @POST("api/v1/payments/telebirr/pay")
    suspend fun initTelebirrPayment(@Body request: TelebirrInitRequest): Response<TelebirrInitResponse>

    @POST("api/v1/receipts")
    suspend fun submitReceipt(@Body request: SubmitReceiptRequest): Response<Receipt>

    // Users & Fayda ID
    @GET("api/v1/users/{userId}")
    suspend fun getUserProfile(@Path("userId") userId: String): Response<User>

    @POST("api/v1/users/fayda/verify")
    suspend fun verifyFaydaId(@Body request: Map<String, String>): Response<User>
}
