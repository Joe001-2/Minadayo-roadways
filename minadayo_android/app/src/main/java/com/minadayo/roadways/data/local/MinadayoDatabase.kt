package com.minadayo.roadways.data.local

import android.content.Context
import androidx.room.Database
import androidx.room.Room
import androidx.room.RoomDatabase
import com.minadayo.roadways.data.local.dao.TicketDao
import com.minadayo.roadways.data.local.dao.TripDao
import com.minadayo.roadways.data.local.dao.UserDao
import com.minadayo.roadways.data.local.entity.TicketEntity
import com.minadayo.roadways.data.local.entity.TripEntity
import com.minadayo.roadways.data.local.entity.UserEntity

@Database(
    entities = [
        TripEntity::class,
        TicketEntity::class,
        UserEntity::class
    ],
    version = 1,
    exportSchema = false
)
abstract class MinadayoDatabase : RoomDatabase() {
    abstract fun tripDao(): TripDao
    abstract fun ticketDao(): TicketDao
    abstract fun userDao(): UserDao

    companion object {
        @Volatile
        private var INSTANCE: MinadayoDatabase? = null

        fun getInstance(context: Context): MinadayoDatabase {
            return INSTANCE ?: synchronized(this) {
                val instance = Room.databaseBuilder(
                    context.applicationContext,
                    MinadayoDatabase::class.java,
                    "minadayo_roadways.db"
                )
                    .fallbackToDestructiveMigration()
                    .build()
                INSTANCE = instance
                instance
            }
        }
    }
}
