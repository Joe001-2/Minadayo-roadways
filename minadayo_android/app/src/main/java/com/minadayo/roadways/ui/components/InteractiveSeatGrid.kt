package com.minadayo.roadways.ui.components

import androidx.compose.animation.animateColorAsState
import androidx.compose.animation.core.spring
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.AirlineSeatReclineNormal
import androidx.compose.material.icons.filled.DirectionsBus
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.minadayo.roadways.ui.theme.*

@Composable
fun InteractiveSeatGrid(
    totalSeats: Int = 14,
    occupiedSeats: List<Int>,
    selectedSeats: Set<Int>,
    onSeatToggled: (Int) -> Unit,
    modifier: Modifier = Modifier
) {
    Surface(
        modifier = modifier.fillMaxWidth(),
        shape = RoundedCornerShape(20.dp),
        color = MaterialTheme.colorScheme.surface,
        tonalElevation = 2.dp
    ) {
        Column(
            modifier = Modifier.padding(20.dp),
            horizontalAlignment = Alignment.CenterHorizontally
        ) {
            // Bus Front Indicator (Windshield & Driver)
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(bottom = 16.dp),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Row(
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    Icon(
                        imageVector = Icons.Filled.DirectionsBus,
                        contentDescription = "Bus Front",
                        tint = Emerald500
                    )
                    Text(
                        text = "FRONT OF VEHICLE",
                        style = MaterialTheme.typography.labelSmall,
                        fontWeight = FontWeight.Bold,
                        color = MaterialTheme.colorScheme.onSurfaceVariant
                    )
                }

                // Driver Seat Indicator
                Surface(
                    shape = RoundedCornerShape(10.dp),
                    color = Indigo500.copy(alpha = 0.15f),
                    border = androidx.compose.foundation.BorderStroke(1.dp, Indigo500)
                ) {
                    Row(
                        modifier = Modifier.padding(horizontal = 10.dp, vertical = 6.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(4.dp)
                    ) {
                        Text(
                            text = "Driver",
                            style = MaterialTheme.typography.labelSmall,
                            fontWeight = FontWeight.Bold,
                            color = Indigo500
                        )
                    }
                }
            }

            HorizontalDivider(color = MaterialTheme.colorScheme.surfaceVariant)
            Spacer(modifier = Modifier.height(16.dp))

            // Standard Minibus 14-Seat Grid (Rows of 1-2, 2-2, 2-2, 2-2, 4 in back)
            // Render seats in paired columns with aisle in middle
            val rows = (1..totalSeats).chunked(3)

            rows.forEachIndexed { rowIndex, rowSeats ->
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(vertical = 6.dp),
                    horizontalArrangement = Arrangement.SpaceEvenly,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    // Left seat(s)
                    if (rowSeats.isNotEmpty()) {
                        SeatItem(
                            seatNumber = rowSeats[0],
                            isOccupied = occupiedSeats.contains(rowSeats[0]),
                            isSelected = selectedSeats.contains(rowSeats[0]),
                            onToggle = { onSeatToggled(rowSeats[0]) }
                        )
                    }

                    // Aisle spacer
                    Spacer(modifier = Modifier.width(32.dp))

                    // Right seat 1
                    if (rowSeats.size > 1) {
                        SeatItem(
                            seatNumber = rowSeats[1],
                            isOccupied = occupiedSeats.contains(rowSeats[1]),
                            isSelected = selectedSeats.contains(rowSeats[1]),
                            onToggle = { onSeatToggled(rowSeats[1]) }
                        )
                    }

                    // Right seat 2
                    if (rowSeats.size > 2) {
                        SeatItem(
                            seatNumber = rowSeats[2],
                            isOccupied = occupiedSeats.contains(rowSeats[2]),
                            isSelected = selectedSeats.contains(rowSeats[2]),
                            onToggle = { onSeatToggled(rowSeats[2]) }
                        )
                    }
                }
            }

            Spacer(modifier = Modifier.height(20.dp))
            HorizontalDivider(color = MaterialTheme.colorScheme.surfaceVariant)
            Spacer(modifier = Modifier.height(12.dp))

            // Seat Legend
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceEvenly,
                verticalAlignment = Alignment.CenterVertically
            ) {
                LegendItem(color = MaterialTheme.colorScheme.surfaceVariant, label = "Available")
                LegendItem(color = Emerald500, label = "Selected")
                LegendItem(color = Color(0xFF94A3B8), label = "Occupied")
            }
        }
    }
}

@Composable
private fun SeatItem(
    seatNumber: Int,
    isOccupied: Boolean,
    isSelected: Boolean,
    onToggle: () -> Unit
) {
    val targetBackgroundColor = when {
        isSelected -> Emerald500
        isOccupied -> Color(0xFF94A3B8).copy(alpha = 0.4f)
        else -> MaterialTheme.colorScheme.surfaceVariant
    }

    val animatedBg by animateColorAsState(
        targetValue = targetBackgroundColor,
        animationSpec = spring(),
        label = "seatBg"
    )

    val contentColor = when {
        isSelected -> Color.White
        isOccupied -> Color(0xFF64748B)
        else -> MaterialTheme.colorScheme.onSurface
    }

    Box(
        modifier = Modifier
            .size(52.dp)
            .clip(RoundedCornerShape(12.dp))
            .background(animatedBg)
            .border(
                width = if (isSelected) 2.dp else 1.dp,
                color = if (isSelected) Emerald600 else Color.Transparent,
                shape = RoundedCornerShape(12.dp)
            )
            .clickable(enabled = !isOccupied, onClick = onToggle),
        contentAlignment = Alignment.Center
    ) {
        Column(
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.Center
        ) {
            Icon(
                imageVector = Icons.Filled.AirlineSeatReclineNormal,
                contentDescription = "Seat $seatNumber",
                tint = contentColor,
                modifier = Modifier.size(20.dp)
            )
            Text(
                text = seatNumber.toString(),
                style = MaterialTheme.typography.labelSmall,
                fontWeight = FontWeight.Bold,
                color = contentColor
            )
        }
    }
}

@Composable
private fun LegendItem(color: Color, label: String) {
    Row(
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(6.dp)
    ) {
        Box(
            modifier = Modifier
                .size(14.dp)
                .clip(RoundedCornerShape(4.dp))
                .background(color)
        )
        Text(
            text = label,
            style = MaterialTheme.typography.bodySmall,
            color = MaterialTheme.colorScheme.onSurfaceVariant
        )
    }
}
