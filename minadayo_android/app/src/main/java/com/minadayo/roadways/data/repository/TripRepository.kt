package com.minadayo.roadways.data.repository

import com.minadayo.roadways.data.local.dao.TripDao
import com.minadayo.roadways.data.local.entity.TripEntity
import com.minadayo.roadways.data.model.Trip
import com.minadayo.roadways.data.remote.MinadayoApi
import com.minadayo.roadways.domain.model.Resource
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.*
import kotlinx.serialization.encodeToString
import kotlinx.serialization.json.Json

class TripRepository(
    private val api: MinadayoApi,
    private val dao: TripDao,
    private val json: Json = Json { ignoreUnknownKeys = true }
) {
    /**
     * Offline-first stream of trips. Emits Room cache first, then refreshes from remote.
     */
    fun getTripsStream(): Flow<Resource<List<Trip>>> = flow {
        emit(Resource.Loading)

        // 1. Emit from local Room database
        val localEntities = dao.getAllActiveTrips().first()
        if (localEntities.isNotEmpty()) {
            val domainTrips = localEntities.map { entity ->
                val tags: List<String> = try { json.decodeFromString(entity.tagsJson) } catch (e: Exception) { emptyList() }
                val occupied: List<Int> = try { json.decodeFromString(entity.occupiedSeatsJson) } catch (e: Exception) { emptyList() }
                entity.toDomain(tags, occupied)
            }
            emit(Resource.Success(domainTrips))
        }

        // 2. Fetch from remote API & cache locally
        try {
            val response = api.getTrips()
            if (response.isSuccessful && response.body() != null) {
                val remoteTrips = response.body()!!
                val entities = remoteTrips.map { trip ->
                    TripEntity.fromDomain(
                        trip = trip,
                        tagsJson = json.encodeToString(trip.tags),
                        occupiedJson = json.encodeToString(trip.occupiedSeats)
                    )
                }
                dao.insertTrips(entities)
                emit(Resource.Success(remoteTrips))
            } else if (localEntities.isEmpty()) {
                emit(Resource.Error("Failed to fetch trips: ${response.message()}"))
            }
        } catch (e: Exception) {
            if (localEntities.isEmpty()) {
                emit(Resource.Error("Network error: ${e.localizedMessage ?: "Unable to connect"}", e))
            }
        }
    }.flowOn(Dispatchers.IO)

    fun getTripById(tripId: String): Flow<Trip?> = dao.getTripById(tripId).map { entity ->
        entity?.let {
            val tags: List<String> = try { json.decodeFromString(it.tagsJson) } catch (e: Exception) { emptyList() }
            val occupied: List<Int> = try { json.decodeFromString(it.occupiedSeatsJson) } catch (e: Exception) { emptyList() }
            it.toDomain(tags, occupied)
        }
    }.flowOn(Dispatchers.IO)

    suspend fun createTrip(trip: Trip): Resource<Trip> = try {
        val response = api.createTrip(trip)
        if (response.isSuccessful && response.body() != null) {
            val created = response.body()!!
            dao.insertTrip(
                TripEntity.fromDomain(
                    trip = created,
                    tagsJson = json.encodeToString(created.tags),
                    occupiedJson = json.encodeToString(created.occupiedSeats)
                )
            )
            Resource.Success(created)
        } else {
            Resource.Error("Failed to create trip: ${response.message()}")
        }
    } catch (e: Exception) {
        Resource.Error("Error: ${e.localizedMessage}", e)
    }
}
