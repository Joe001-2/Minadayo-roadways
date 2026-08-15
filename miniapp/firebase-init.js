// ═══════════════════════════════════════════════════════════
//  FIREBASE SDK INITIALIZATION FOR MINADAYO ROADWAYS
// ═══════════════════════════════════════════════════════════
import { initializeApp } from "https://www.gstatic.com/firebasejs/10.12.0/firebase-app.js";
import { getAnalytics, logEvent } from "https://www.gstatic.com/firebasejs/10.12.0/firebase-analytics.js";
import { getDatabase, ref, onValue, set, push } from "https://www.gstatic.com/firebasejs/10.12.0/firebase-database.js";

export const firebaseConfig = {
  apiKey: "AIzaSyCc9rLe4QLNZK6EdxPC3iHxtqs2gGQzKrQ",
  authDomain: "minadayo-roadways.firebaseapp.com",
  databaseURL: "https://minadayo-roadways-default-rtdb.firebaseio.com",
  projectId: "minadayo-roadways",
  storageBucket: "minadayo-roadways.firebasestorage.app",
  messagingSenderId: "283613838457",
  appId: "1:283613838457:web:4e752a5568cd5fe78728a8",
  measurementId: "G-EN5MB3ZJ86"
};

// Initialize Firebase App
export const app = initializeApp(firebaseConfig);

// Initialize Analytics safely
export let analytics = null;
try {
  analytics = getAnalytics(app);
  logEvent(analytics, 'miniapp_initialized', { app_name: 'Minadayo Roadways MiniApp' });
} catch (e) {
  console.warn('Firebase Analytics initialized in non-browser or restricted context', e);
}

// Initialize Realtime Database
export let db = null;
try {
  db = getDatabase(app);
} catch (e) {
  console.warn('Firebase Realtime Database init warning', e);
}

// Firebase Live Sync Helper for MiniApp
export const FirebaseSync = {
  db: db,
  analytics: analytics,

  logUserAction(userId, action, details) {
    if (analytics) {
      try {
        logEvent(analytics, action, { user_id: userId, details: String(details) });
      } catch (e) {}
    }
    if (db && userId) {
      try {
        const logRef = push(ref(db, `activity_logs/${userId}`));
        set(logRef, {
          action: action,
          details: details,
          timestamp: new Date().toISOString()
        });
      } catch (e) {}
    }
  },

  listenToTrips(callback) {
    if (!db) return;
    try {
      const tripsRef = ref(db, 'trips');
      onValue(tripsRef, (snapshot) => {
        const data = snapshot.val();
        if (data && typeof callback === 'function') {
          const tripArray = Object.values(data);
          callback(tripArray);
        }
      });
    } catch (e) {
      console.warn('Trips listener error:', e);
    }
  },

  listenToTripSeats(tripId, callback) {
    if (!db || !tripId) return;
    try {
      const tripRef = ref(db, `trips/${tripId}`);
      onValue(tripRef, (snapshot) => {
        const data = snapshot.val();
        if (data && typeof callback === 'function') {
          callback(data);
        }
      });
    } catch (e) {
      console.warn('Trip seats listener error:', e);
    }
  }
};

// Expose globally on window for SPA access
window.firebaseApp = app;
window.firebaseConfig = firebaseConfig;
window.firebaseAnalytics = analytics;
window.firebaseDb = db;
window.FirebaseSync = FirebaseSync;

console.log("🔥 Firebase Web SDK & Realtime Database connected for minadayo-roadways");
