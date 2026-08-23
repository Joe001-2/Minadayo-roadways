package com.minadayo.roadways.ui.navigation

import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Scaffold
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.lifecycle.viewmodel.compose.viewModel
import androidx.navigation.NavHostController
import androidx.navigation.NavType
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.currentBackStackEntryAsState
import androidx.navigation.navArgument
import com.minadayo.roadways.ui.components.MinadayoBottomBar
import com.minadayo.roadways.ui.components.MinadayoTopBar
import com.minadayo.roadways.ui.screens.booking.BookingViewModel
import com.minadayo.roadways.ui.screens.booking.PassengerDetailsScreen
import com.minadayo.roadways.ui.screens.home.HomeScreen
import com.minadayo.roadways.ui.screens.home.HomeViewModel
import com.minadayo.roadways.ui.screens.payment.PaymentScreen
import com.minadayo.roadways.ui.screens.payment.PaymentViewModel
import com.minadayo.roadways.ui.screens.profile.ProfileScreen
import com.minadayo.roadways.ui.screens.profile.ProfileViewModel
import com.minadayo.roadways.ui.screens.scanner.TicketScannerScreen
import com.minadayo.roadways.ui.screens.seat_picker.SeatSelectionScreen
import com.minadayo.roadways.ui.screens.seat_picker.SeatSelectionViewModel
import com.minadayo.roadways.ui.screens.ticket.DigitalTicketScreen
import com.minadayo.roadways.ui.screens.ticket.MyTicketsScreen
import com.minadayo.roadways.ui.screens.ticket.TicketViewModel

@Composable
fun MinadayoNavGraph(
    navController: NavHostController,
    modifier: Modifier = Modifier
) {
    val navBackStackEntry by navController.currentBackStackEntryAsState()
    val currentRoute = navBackStackEntry?.destination?.route ?: Screen.Home.route

    val isTopLevelDestination = currentRoute in listOf(
        Screen.Home.route,
        Screen.MyTickets.route,
        Screen.Scanner.route,
        Screen.Profile.route
    )

    Scaffold(
        topBar = {
            if (!isTopLevelDestination) {
                MinadayoTopBar(
                    title = "Minadayo Roadways",
                    canNavigateBack = true,
                    onNavigateBack = { navController.popBackStack() }
                )
            }
        },
        bottomBar = {
            if (isTopLevelDestination) {
                MinadayoBottomBar(
                    currentRoute = currentRoute,
                    isDriverOrAdmin = true,
                    onNavigateToRoute = { route ->
                        navController.navigate(route) {
                            popUpTo(Screen.Home.route) { saveState = true }
                            launchSingleTop = true
                            restoreState = true
                        }
                    }
                )
            }
        }
    ) { padding ->
        NavHost(
            navController = navController,
            startDestination = Screen.Home.route,
            modifier = modifier
                .fillMaxSize()
                .padding(padding)
        ) {
            composable(Screen.Home.route) {
                val homeViewModel: HomeViewModel = viewModel()
                HomeScreen(
                    viewModel = homeViewModel,
                    onTripSelected = { tripId ->
                        navController.navigate(Screen.SeatSelection.createRoute(tripId))
                    },
                    onSearchAllTrips = { _, _ -> },
                    onViewTicket = { ticketId ->
                        navController.navigate(Screen.DigitalTicket.createRoute(ticketId))
                    }
                )
            }

            composable(
                route = Screen.SeatSelection.route,
                arguments = listOf(navArgument("tripId") { type = NavType.StringType })
            ) { backStackEntry ->
                val tripId = backStackEntry.arguments?.getString("tripId") ?: ""
                val seatViewModel: SeatSelectionViewModel = viewModel()
                SeatSelectionScreen(
                    tripId = tripId,
                    viewModel = seatViewModel,
                    onProceedToPassengerDetails = { tId, seats, fare ->
                        navController.navigate(Screen.PassengerDetails.createRoute(tId, seats, fare))
                    }
                )
            }

            composable(
                route = Screen.PassengerDetails.route,
                arguments = listOf(
                    navArgument("tripId") { type = NavType.StringType },
                    navArgument("seats") { type = NavType.StringType },
                    navArgument("fare") { type = NavType.FloatType }
                )
            ) { backStackEntry ->
                val tripId = backStackEntry.arguments?.getString("tripId") ?: ""
                val seatsStr = backStackEntry.arguments?.getString("seats") ?: ""
                val fare = backStackEntry.arguments?.getFloat("fare")?.toDouble() ?: 0.0
                val seats = seatsStr.split(",").mapNotNull { it.toIntOrNull() }

                val bookingViewModel: BookingViewModel = viewModel()
                PassengerDetailsScreen(
                    tripId = tripId,
                    selectedSeats = seats,
                    totalFare = fare,
                    viewModel = bookingViewModel,
                    onProceedToPayment = { bookingId, amount ->
                        navController.navigate(Screen.Payment.createRoute(bookingId, amount))
                    }
                )
            }

            composable(
                route = Screen.Payment.route,
                arguments = listOf(
                    navArgument("bookingId") { type = NavType.StringType },
                    navArgument("amount") { type = NavType.FloatType }
                )
            ) { backStackEntry ->
                val bookingId = backStackEntry.arguments?.getString("bookingId") ?: ""
                val amount = backStackEntry.arguments?.getFloat("amount")?.toDouble() ?: 0.0

                val paymentViewModel: PaymentViewModel = viewModel()
                PaymentScreen(
                    bookingId = bookingId,
                    amount = amount,
                    viewModel = paymentViewModel,
                    onPaymentCompleted = { bId ->
                        navController.navigate(Screen.DigitalTicket.createRoute(bId)) {
                            popUpTo(Screen.Home.route)
                        }
                    }
                )
            }

            composable(Screen.MyTickets.route) {
                val ticketViewModel: TicketViewModel = viewModel()
                MyTicketsScreen(
                    viewModel = ticketViewModel,
                    onTicketClicked = { ticketId ->
                        navController.navigate(Screen.DigitalTicket.createRoute(ticketId))
                    }
                )
            }

            composable(
                route = Screen.DigitalTicket.route,
                arguments = listOf(navArgument("ticketId") { type = NavType.StringType })
            ) { backStackEntry ->
                val ticketId = backStackEntry.arguments?.getString("ticketId") ?: ""
                val ticketViewModel: TicketViewModel = viewModel()
                DigitalTicketScreen(
                    ticketId = ticketId,
                    viewModel = ticketViewModel
                )
            }

            composable(Screen.Scanner.route) {
                TicketScannerScreen(
                    onTicketScanned = { _ -> }
                )
            }

            composable(Screen.Profile.route) {
                val profileViewModel: ProfileViewModel = viewModel()
                ProfileScreen(viewModel = profileViewModel)
            }
        }
    }
}
