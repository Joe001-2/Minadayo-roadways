package com.minadayo.roadways.data.local.dao

import androidx.room.Dao
import androidx.room.Insert
import androidx.room.OnConflictStrategy
import androidx.room.Query
import com.minadayo.roadways.data.local.entity.TicketEntity
import com.minadayo.roadways.data.local.entity.UserEntity
import kotlinx.coroutines.flow.Flow

@Dao
interface TicketDao {
    @Query("SELECT * FROM tickets ORDER BY departureDate DESC, departureTime DESC")
    fun getAllTickets(): Flow<List<TicketEntity>>

    @Query("SELECT * FROM tickets WHERE id = :ticketId LIMIT 1")
    fun getTicketById(ticketId: String): Flow<TicketEntity?>

    @Query("SELECT * FROM tickets WHERE ticketCode = :code LIMIT 1")
    suspend fun getTicketByCode(code: String): TicketEntity?

    @Query("SELECT * FROM tickets WHERE status = 'active' ORDER BY departureDate ASC LIMIT 1")
    fun getNextUpcomingTicket(): Flow<TicketEntity?>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insertTickets(tickets: List<TicketEntity>)

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insertTicket(ticket: TicketEntity)

    @Query("UPDATE tickets SET status = :status, verifiedAt = :verifiedAt, verifiedBy = :verifiedBy WHERE ticketCode = :code")
    suspend fun updateVerificationStatus(code: String, status: String, verifiedAt: String, verifiedBy: String)

    @Query("DELETE FROM tickets")
    suspend fun clearAll()
}

@Dao
interface UserDao {
    @Query("SELECT * FROM users WHERE id = :userId LIMIT 1")
    fun getUser(userId: String): Flow<UserEntity?>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insertUser(user: UserEntity)

    @Query("UPDATE users SET faydaVerified = :verified, faydaIdNumber = :idNumber, faydaVerifiedAt = :verifiedAt WHERE id = :userId")
    suspend fun updateFaydaVerification(userId: String, verified: Boolean, idNumber: String, verifiedAt: String)

    @Query("DELETE FROM users")
    suspend fun clearAll()
}
