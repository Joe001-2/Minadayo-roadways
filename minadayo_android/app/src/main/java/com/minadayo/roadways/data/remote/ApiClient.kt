package com.minadayo.roadways.data.remote

import android.content.Context
import com.minadayo.roadways.BuildConfig
import kotlinx.serialization.json.Json
import okhttp3.Cache
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.logging.HttpLoggingInterceptor
import retrofit2.Retrofit
import retrofit2.converter.scalars.ScalarsConverterFactory
import java.io.File
import java.util.concurrent.TimeUnit

object ApiClient {

    // Deployed FastAPI backend (release) / emulator loopback (debug) via BuildConfig
    private const val BASE_URL = BuildConfig.API_BASE_URL

    private val json = Json {
        ignoreUnknownKeys = true
        coerceInputValues = true
        isLenient = true
        encodeDefaults = true
    }

    private var apiInstance: MinadayoApi? = null

    fun getApi(context: Context): MinadayoApi {
        return apiInstance ?: synchronized(this) {
            val cacheDir = File(context.cacheDir, "http_cache")
            val cache = Cache(cacheDir, 20L * 1024 * 1024) // 20 MB Cache

            val loggingInterceptor = HttpLoggingInterceptor().apply {
                level = HttpLoggingInterceptor.Level.BODY
            }

            val okHttpClient = OkHttpClient.Builder()
                .cache(cache)
                .connectTimeout(15, TimeUnit.SECONDS)
                .readTimeout(20, TimeUnit.SECONDS)
                .writeTimeout(20, TimeUnit.SECONDS)
                .addInterceptor(loggingInterceptor)
                .addInterceptor { chain ->
                    val request = chain.request().newBuilder()
                        .header("Accept", "application/json")
                        .header("User-Agent", "MinadayoRoadways-Android/1.0")
                        .build()
                    chain.proceed(request)
                }
                .build()

            // Custom JSON Converter via Scalars + Kotlinx Serialization
            val retrofit = Retrofit.Builder()
                .baseUrl(BASE_URL)
                .client(okHttpClient)
                .addConverterFactory(ScalarsConverterFactory.create())
                .build()

            val instance = retrofit.create(MinadayoApi::class.java)
            apiInstance = instance
            instance
        }
    }
}
