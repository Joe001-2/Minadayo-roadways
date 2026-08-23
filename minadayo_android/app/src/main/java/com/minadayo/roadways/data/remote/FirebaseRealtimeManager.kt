package com.minadayo.roadways.data.remote

import com.google.firebase.database.DataSnapshot
import com.google.firebase.database.DatabaseError
import com.google.firebase.database.FirebaseDatabase
import com.google.firebase.database.ValueEventListener
import kotlinx.coroutines.channels.awaitClose
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.callbackFlow

object FirebaseRealtimeManager {

    private val database: FirebaseDatabase by lazy {
        FirebaseDatabase.getInstance("https://minadayo-roadways-default-rtdb.firebaseio.com").apply {
            setPersistenceEnabled(true) // Native offline persistence!
        }
    }

    /**
     * Flow listening for live occupied seats on a specific trip
     */
    fun listenToOccupiedSeats(tripId: String): Flow<List<Int>> = callbackFlow {
        val tripRef = database.getReference("trips").child(tripId).child("occupied_seats")
        val listener = object : ValueEventListener {
            override fun onDataChange(snapshot: DataSnapshot) {
                val list = mutableListOf<Int>()
                snapshot.children.forEach { child ->
                    val seatNum = child.getValue(Long::class.java)?.toInt()
                        ?: child.getValue(Int::class.java)
                    if (seatNum != null) {
                        list.add(seatNum)
                    }
                }
                trySend(list)
            }

            override fun onCancelled(error: DatabaseError) {
                close(error.toException())
            }
        }
        tripRef.addValueEventListener(listener)
        awaitClose { tripRef.removeEventListener(listener) }
    }

    /**
     * Flow listening for live seat reservation count
     */
    fun listenToTripAvailableSeats(tripId: String): Flow<Int> = callbackFlow {
        val ref = database.getReference("trips").child(tripId).child("available_seats")
        val listener = object : ValueEventListener {
            override fun onDataChange(snapshot: DataSnapshot) {
                val count = snapshot.getValue(Int::class.java) ?: 0
                trySend(count)
            }

            override fun onCancelled(error: DatabaseError) {
                close(error.toException())
            }
        }
        ref.addValueEventListener(listener)
        awaitClose { ref.removeEventListener(listener) }
    }
}
