# Minadayo Roadways Proguard / R8 Optimization Rules

# Keep Kotlinx Serialization models
-keepclassmembers class * {
    @kotlinx.serialization.Serializable *;
}
-keepattributes *Annotation*,Signature,InnerClasses,EnclosingMethod

# Retrofit
-dontwarn retrofit2.**
-keep class retrofit2.** { *; }
-keepattributes Signature
-keepattributes Exceptions

# Room
-keep class * extends androidx.room.RoomDatabase
-dontwarn androidx.room.paging.**

# ML Kit Barcode
-keep class com.google.mlkit.vision.barcode.** { *; }

# Coil
-dontwarn coil.**

# Firebase
-dontwarn com.google.firebase.**
-keep class com.google.firebase.** { *; }
