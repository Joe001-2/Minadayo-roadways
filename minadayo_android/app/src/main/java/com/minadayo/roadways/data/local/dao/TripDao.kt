package com.minadayo.roadways.data.local.dao

import androidx.room.Dao
import androidx.room.Insert
import androidx.room.OnConflictStrategy
import androidx.room.Query
import com.minadayo.roadways.data.local.entity.TripEntity
import kotlinx.coroutines.flow.Flow

@Dao
interface TripDao {
    @Query("SELECT * FROM trips WHERE status = 'active' ORDER BY departureDate ASC, departureTime ASC")
    fun getAllActiveTrips(): Flow<List<TripEntity>>

    @Query("SELECT * FROM trips WHERE id = :tripId LIMIT 1")
    fun getTripById(tripId: String): Flow<TripEntity?>

    @Query("SELECT * FROM trips WHERE origin LIKE '%' || :origin || '%' AND destination LIKE '%' || :dest || '%' AND status = 'active'")
    fun searchTrips(origin: String, dest: String): Flow<List<TripEntity>>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insertTrips(trips: List<TripEntity>)

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insertTrip(trip: TripEntity)

    @Query("DELETE FROM trips WHERE departureDate < :cutoffDate")
    suspend fun purgeExpiredTrips(cutoffDate: String)

    @Query("DELETE FROM trips")
    suspend fun clearAll()
}
