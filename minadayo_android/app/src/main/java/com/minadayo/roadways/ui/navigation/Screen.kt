package com.minadayo.roadways.ui.navigation

sealed class Screen(val route: String) {
    object Home : Screen("home")
    object MyTickets : Screen("my_tickets")
    object Scanner : Screen("scanner")
    object Profile : Screen("profile")

    object SeatSelection : Screen("seat_selection/{tripId}") {
        fun createRoute(tripId: String) = "seat_selection/$tripId"
    }

    object PassengerDetails : Screen("passenger_details/{tripId}/{seats}/{fare}") {
        fun createRoute(tripId: String, seats: List<Int>, fare: Double) =
            "passenger_details/$tripId/${seats.joinToString(",")}/$fare"
    }

    object Payment : Screen("payment/{bookingId}/{amount}") {
        fun createRoute(bookingId: String, amount: Double) = "payment/$bookingId/$amount"
    }

    object DigitalTicket : Screen("ticket_view/{ticketId}") {
        fun createRoute(ticketId: String) = "ticket_view/$ticketId"
    }
}
