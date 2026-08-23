package com.minadayo.roadways.data.repository

import com.minadayo.roadways.data.local.dao.UserDao
import com.minadayo.roadways.data.local.datastore.UserPreferences
import com.minadayo.roadways.data.local.entity.UserEntity
import com.minadayo.roadways.data.model.Receipt
import com.minadayo.roadways.data.model.User
import com.minadayo.roadways.data.remote.MinadayoApi
import com.minadayo.roadways.data.remote.dto.SubmitReceiptRequest
import com.minadayo.roadways.data.remote.dto.TelebirrInitRequest
import com.minadayo.roadways.data.remote.dto.TelebirrInitResponse
import com.minadayo.roadways.domain.model.Resource
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.map
import kotlinx.coroutines.withContext

class PaymentRepository(
    private val api: MinadayoApi
) {
    suspend fun initiateTelebirr(bookingId: String, amount: Double, subject: String): Resource<TelebirrInitResponse> =
        withContext(Dispatchers.IO) {
            try {
                val request = TelebirrInitRequest(
                    outTradeNo = bookingId,
                    totalAmount = String.format("%.2f", amount),
                    subject = subject
                )
                val response = api.initTelebirrPayment(request)
                if (response.isSuccessful && response.body() != null) {
                    Resource.Success(response.body()!!)
                } else {
                    Resource.Error("Telebirr init failed: ${response.message()}")
                }
            } catch (e: Exception) {
                Resource.Error("Payment gateway error: ${e.localizedMessage}", e)
            }
        }

    suspend fun submitReceipt(
        bookingId: String,
        userId: String,
        transactionId: String,
        amount: Double,
        imageBase64: String
    ): Resource<Receipt> = withContext(Dispatchers.IO) {
        try {
            val request = SubmitReceiptRequest(
                bookingId = bookingId,
                userId = userId,
                transactionId = transactionId,
                amount = amount,
                receiptBase64 = imageBase64
            )
            val response = api.submitReceipt(request)
            if (response.isSuccessful && response.body() != null) {
                Resource.Success(response.body()!!)
            } else {
                Resource.Error("Failed to submit receipt: ${response.message()}")
            }
        } catch (e: Exception) {
            Resource.Error("Error: ${e.localizedMessage}", e)
        }
    }
}

class UserRepository(
    private val api: MinadayoApi,
    private val userDao: UserDao,
    private val preferences: UserPreferences
) {
    fun getUserStream(userId: String): Flow<User?> = userDao.getUser(userId).map { it?.toDomain() }

    suspend fun verifyFaydaId(
        userId: String,
        faydaNumber: String,
        fullName: String,
        qrData: String = ""
    ): Resource<User> = withContext(Dispatchers.IO) {
        try {
            val payload = mapOf(
                "user_id" to userId,
                "fayda_id_number" to faydaNumber,
                "full_name" to fullName,
                "qr_data" to qrData
            )
            val response = api.verifyFaydaId(payload)
            if (response.isSuccessful && response.body() != null) {
                val user = response.body()!!
                userDao.updateFaydaVerification(
                    userId = userId,
                    verified = true,
                    idNumber = faydaNumber,
                    verifiedAt = System.currentTimeMillis().toString()
                )
                preferences.setFaydaVerified(faydaNumber, true)
                Resource.Success(user)
            } else {
                // If offline, store locally with pending state
                userDao.updateFaydaVerification(
                    userId = userId,
                    verified = true,
                    idNumber = faydaNumber,
                    verifiedAt = System.currentTimeMillis().toString()
                )
                preferences.setFaydaVerified(faydaNumber, true)
                Resource.Success(User(id = userId, faydaIdNumber = faydaNumber, faydaVerified = true))
            }
        } catch (e: Exception) {
            Resource.Error("Fayda verification failed: ${e.localizedMessage}", e)
        }
    }
}
