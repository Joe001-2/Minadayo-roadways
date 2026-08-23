## Minadayo Roadways - Standalone Android Application

## 🚀 Overview
A high-performance native Android application for **Minadayo Roadways**, designed for instant cold-starts (<300ms), 120Hz smooth animations, offline-first ticket caching, CameraX/ML Kit QR code scanning for drivers, and seamless Telebirr payments.

---

## 🏗️ Architecture & Technology Stack

- **UI & Design:** Jetpack Compose + Material 3 design system with dynamic light/dark theming.
- **Offline-First Persistence:** Room Database + Jetpack DataStore Preferences.
- **Real-Time Synchronization:** Firebase Realtime Database for live occupied seat updates and instant seat-locking.
- **Hardware Integration:**
  - **CameraX + Google ML Kit:** High-speed barcode/QR ticket validation for drivers and conductors.
  - **ZXing:** On-device offline QR code generation.
  - **Coil:** Hardware-accelerated image pipeline.
  - **ImageCompressor:** On-device WebP/JPEG compression for Fayda ID & receipt uploads (<200KB).
- **Payment & Telebirr:**
  - 1-Tap native Telebirr app launch intent (`cn.tydic.ethiopay`).
  - USSD (*127#) auto-dialer fallback.
  - Transaction ID & payment receipt upload verification.
- **Networking:** Retrofit 2 + OkHttp 4 with disk response caching and Gzip compression.

---

## 📁 Project Structure

```
minadayo_android/
├── app/
│   ├── src/main/
│   │   ├── AndroidManifest.xml
│   │   ├── res/                  # Colors, themes, strings, XML security configs
│   │   └── java/com/minadayo/roadways/
│   │       ├── MinadayoApp.kt    # Firebase & offline persistence init
│   │       ├── MainActivity.kt   # Edge-to-edge Compose host
│   │       ├── data/
│   │       │   ├── model/        # User, Trip, Seat, Booking, Ticket, Receipt
│   │       │   ├── local/        # Room Database, TripDao, TicketDao, UserDao, DataStore
│   │       │   ├── remote/       # Retrofit MinadayoApi, ApiClient, FirebaseRealtimeManager
│   │       │   └── repository/   # Offline-first repositories
│   │       ├── ui/
│   │       │   ├── theme/        # Material 3 colors, typography, shapes
│   │       │   ├── components/   # TripCard, InteractiveSeatGrid, DigitalTicketCard, AppBars
│   │       │   ├── screens/      # HomeScreen, SeatSelection, PassengerDetails, Payment, Tickets, Scanner, Profile
│   │       │   └── navigation/   # Jetpack Navigation Graph
│   │       └── utils/            # QrCodeGenerator, TelebirrHelper, ImageCompressor, Formatters
│   ├── build.gradle.kts
│   └── proguard-rules.pro
├── gradle/
│   ├── libs.versions.toml        # Gradle Version Catalog
│   └── wrapper/
├── build.gradle.kts
├── settings.gradle.kts
└── gradle.properties
```

---

## 🛠️ How to Open & Build

### 1. In Android Studio:
1. Open Android Studio.
2. Select **Open** and choose the folder:
   `c:\Users\Josem\Documents\Minadayo roadways\minadayo_android`
3. Android Studio will automatically sync Gradle and download required SDKs.
4. Click **Run** (Shift + F10) to deploy on an emulator or connected physical Android device.

### 2. Using Android CLI / Terminal:
```bash
cd "c:\Users\Josem\Documents\Minadayo roadways\minadayo_android"

# Build debug APK
./gradlew assembleDebug

# Deploy to connected device or emulator
android run --activity=com.minadayo.roadways.MainActivity
```
