package com.minadayo.roadways

import android.app.Application
import com.google.firebase.FirebaseApp
import com.google.firebase.database.FirebaseDatabase

class MinadayoApp : Application() {
    override fun onCreate() {
        super.onCreate()
        // Initialize Firebase SDK with offline persistence enabled
        try {
            FirebaseApp.initializeApp(this)
            FirebaseDatabase.getInstance("https://minadayo-roadways-default-rtdb.firebaseio.com")
                .setPersistenceEnabled(true)
        } catch (e: Exception) {
            // Handled if already initialized
        }
    }
}
