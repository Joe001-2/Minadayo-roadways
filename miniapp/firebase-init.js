// ═══════════════════════════════════════════════════════════
//  FIREBASE SDK & AUTHENTICATION FOR MINADAYO ROADWAYS
// ═══════════════════════════════════════════════════════════
import { initializeApp } from "https://www.gstatic.com/firebasejs/10.12.0/firebase-app.js";
import { getAnalytics, logEvent } from "https://www.gstatic.com/firebasejs/10.12.0/firebase-analytics.js";
import { getDatabase, ref, onValue, set, push, get, child } from "https://www.gstatic.com/firebasejs/10.12.0/firebase-database.js";
import {
  getAuth,
  GoogleAuthProvider,
  signInWithPopup,
  signInWithPhoneNumber,
  RecaptchaVerifier,
  onAuthStateChanged,
  signOut
} from "https://www.gstatic.com/firebasejs/10.12.0/firebase-auth.js";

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

// 1. Initialize App
let app = null;
try {
  app = initializeApp(firebaseConfig);
} catch (e) {
  console.warn('Firebase App init error:', e);
}
export { app };

// 2. Initialize Auth
let auth = null;
let googleProvider = null;
try {
  if (app) {
    auth = getAuth(app);
    googleProvider = new GoogleAuthProvider();
  }
} catch (e) {
  console.warn('Firebase Auth init error:', e);
}
export { auth, googleProvider };

// 3. Initialize Analytics
let analytics = null;
try {
  if (app && typeof window !== 'undefined') {
    analytics = getAnalytics(app);
    logEvent(analytics, 'miniapp_initialized', { app_name: 'Minadayo Roadways MiniApp' });
  }
} catch (e) {
  console.warn('Firebase Analytics disabled in this context:', e);
}
export { analytics };

// 4. Initialize Realtime Database
let db = null;
try {
  if (app) {
    db = getDatabase(app);
  }
} catch (e) {
  console.warn('Firebase Realtime Database init warning:', e);
}
export { db };

// 5. Firebase Authentication Helper Object
export const FirebaseAuth = {
  auth: auth,
  currentUser: null,
  idToken: null,

  init(onUserChange) {
    if (!auth) {
      console.warn('Auth not initialized');
      return;
    }
    try {
      onAuthStateChanged(auth, async (user) => {
        this.currentUser = user;
        if (user) {
          try {
            this.idToken = await user.getIdToken();
            localStorage.setItem('md_firebase_id_token', this.idToken);
            localStorage.setItem('md_auth_user', JSON.stringify({
              uid: user.uid,
              email: user.email,
              phoneNumber: user.phoneNumber,
              displayName: user.displayName,
              photoURL: user.photoURL
            }));
          } catch (e) {
            console.warn('Failed to get ID token:', e);
          }
        } else {
          this.idToken = null;
          localStorage.removeItem('md_firebase_id_token');
          localStorage.removeItem('md_auth_user');
        }
        if (typeof onUserChange === 'function') {
          onUserChange(user, this.idToken);
        }
      });
    } catch (e) {
      console.warn('onAuthStateChanged error:', e);
    }
  },

  async getIdToken(forceRefresh = false) {
    if (this.currentUser) {
      try {
        this.idToken = await this.currentUser.getIdToken(forceRefresh);
        localStorage.setItem('md_firebase_id_token', this.idToken);
        return this.idToken;
      } catch (e) {
        console.warn('Get token error:', e);
      }
    }
    return localStorage.getItem('md_firebase_id_token') || null;
  },

  async signInWithGoogle() {
    if (!auth || !googleProvider) {
      return { success: false, error: 'Firebase Auth is not available in this environment.' };
    }
    try {
      const result = await signInWithPopup(auth, googleProvider);
      this.currentUser = result.user;
      this.idToken = await result.user.getIdToken();
      localStorage.setItem('md_firebase_id_token', this.idToken);
      return { success: true, user: result.user, token: this.idToken };
    } catch (error) {
      console.error('Google Sign-In Error:', error);
      let errMsg = error.message || error.code || 'Failed to sign in with Google';
      if (error.code === 'auth/unauthorized-domain') {
        errMsg = `Domain (${window.location.hostname}) is not authorized in Firebase Console. Please add ${window.location.hostname} to Authorized Domains in Firebase Console.`;
      } else if (error.code === 'auth/popup-blocked') {
        errMsg = 'Popup blocked by your browser/app. Please allow popups or use Telegram SSO.';
      } else if (error.code === 'auth/popup-closed-by-user') {
        errMsg = 'Sign-in popup was closed before completing.';
      }
      return { success: false, error: errMsg, code: error.code };
    }
  },

  setupRecaptcha(containerId = 'login-recaptcha-box') {
    if (!auth) return null;
    try {
      const container = document.getElementById(containerId);
      if (!container) {
        console.warn('reCAPTCHA container element not found:', containerId);
        return null;
      }
      if (window.recaptchaVerifier) {
        try {
          window.recaptchaVerifier.clear();
        } catch (err) {}
        window.recaptchaVerifier = null;
      }
      window.recaptchaVerifier = new RecaptchaVerifier(auth, containerId, {
        size: 'invisible',
        callback: () => {
          console.log('reCAPTCHA solved');
        },
        'expired-callback': () => {
          console.warn('reCAPTCHA expired, please try again');
        }
      });
      return window.recaptchaVerifier;
    } catch (e) {
      console.warn('Recaptcha setup error:', e);
      return null;
    }
  },

  async sendPhoneOtp(phoneNumber, appVerifier) {
    if (!auth) {
      return { success: false, error: 'Firebase Auth is not ready.' };
    }
    try {
      if (!appVerifier) {
        appVerifier = this.setupRecaptcha('login-recaptcha-box');
      }
      if (!appVerifier) {
        return {
          success: false,
          error: 'Security reCAPTCHA verification could not initialize. Please reload or use Telegram SSO.'
        };
      }
      const confirmationResult = await signInWithPhoneNumber(auth, phoneNumber, appVerifier);
      window.confirmationResult = confirmationResult;
      return { success: true, confirmationResult };
    } catch (error) {
      console.error('Phone OTP Send Error:', error);
      let errMsg = error.message || error.code || 'Failed to send SMS code';
      if (error.code === 'auth/invalid-phone-number') {
        errMsg = 'Invalid phone number format. Please enter a valid Ethiopian phone number (e.g. 911223344).';
      } else if (error.code === 'auth/unauthorized-domain') {
        errMsg = `Domain (${window.location.hostname}) is not authorized in Firebase Console. Please add ${window.location.hostname} to Authorized Domains in Firebase Console -> Authentication -> Settings -> Authorized Domains.`;
      } else if (error.code === 'auth/operation-not-allowed') {
        errMsg = 'Phone Authentication is not enabled in Firebase Console. Please enable "Phone" in Firebase Console -> Authentication -> Sign-in method.';
      } else if (error.code === 'auth/quota-exceeded') {
        errMsg = 'SMS quota exceeded for today. Please use Telegram SSO or Google Sign-In.';
      } else if (error.code === 'auth/captcha-check-failed') {
        errMsg = 'Security reCAPTCHA check failed. Please try again.';
      }
      return { success: false, error: errMsg, code: error.code };
    }
  },

  async verifyPhoneOtp(confirmationResult, code) {
    try {
      if (!confirmationResult || typeof confirmationResult.confirm !== 'function') {
        return { success: false, error: 'No SMS verification session active. Please request a new code.' };
      }
      const result = await confirmationResult.confirm(code);
      this.currentUser = result.user;
      this.idToken = await result.user.getIdToken();
      localStorage.setItem('md_firebase_id_token', this.idToken);
      return { success: true, user: result.user, token: this.idToken };
    } catch (error) {
      console.error('Phone OTP Verification Error:', error);
      let errMsg = error.message || error.code || 'Invalid verification code';
      if (error.code === 'auth/invalid-verification-code') {
        errMsg = 'Invalid 6-digit SMS code. Please check and re-enter.';
      } else if (error.code === 'auth/code-expired') {
        errMsg = 'SMS code expired. Please request a new code.';
      }
      return { success: false, error: errMsg, code: error.code };
    }
  },

  async signOut() {
    if (!auth) return { success: true };
    try {
      await signOut(auth);
      this.currentUser = null;
      this.idToken = null;
      localStorage.removeItem('md_firebase_id_token');
      localStorage.removeItem('md_auth_user');
      return { success: true };
    } catch (error) {
      console.error('Sign Out Error:', error);
      return { success: false, error: error.message };
    }
  }
};

// 6. Firebase Live Sync Helper for MiniApp
export const FirebaseSync = {
  db: db,
  analytics: analytics,

  syncUserProfile(userId, profileData) {
    if (!db || !userId) return;
    try {
      const userRef = ref(db, `users/${userId}`);
      set(userRef, {
        ...profileData,
        user_id: String(userId),
        last_active: new Date().toISOString()
      });
    } catch (e) {
      console.warn('FirebaseSync user profile error:', e);
    }
  },

  logUserAction(userId, action, details) {
    if (analytics) {
      try {
        logEvent(analytics, action, { user_id: String(userId), details: String(details) });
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
  },

  recordSeatBooking(tripId, seatNumber, bookingData) {
    if (!db || !tripId) return;
    try {
      const seatNumInt = parseInt(seatNumber, 10);
      const tripRef = ref(db, `trips/${tripId}`);

      get(tripRef).then((snapshot) => {
        const trip = snapshot.val() || {};
        const currentSeats = Array.isArray(trip.booked_seats_list) ? [...trip.booked_seats_list] : [];
        if (seatNumInt && !currentSeats.includes(seatNumInt)) {
          currentSeats.push(seatNumInt);
          const currentAvail = trip.available_seats !== undefined ? trip.available_seats : 14;
          const newAvail = Math.max(0, currentAvail - 1);
          set(tripRef, {
            ...trip,
            trip_id: tripId,
            booked_seats_list: currentSeats,
            available_seats: newAvail,
            status: newAvail <= 0 ? 'fully_booked' : (trip.status || 'active')
          });
        }
      }).catch(e => console.warn('Fetch trip for booking sync error:', e));

      if (bookingData && bookingData.booking_id) {
        const bookingRef = ref(db, `bookings/${bookingData.booking_id}`);
        set(bookingRef, {
          ...bookingData,
          trip_id: tripId,
          seat_number: String(seatNumber),
          created_at: new Date().toISOString()
        });
      }
    } catch (e) {
      console.warn('Record seat booking error in FirebaseSync:', e);
    }
  }
};

// 7. Expose globally on window for SPA access IMMEDIATELY
if (typeof window !== 'undefined') {
  window.firebaseApp = app;
  window.firebaseConfig = firebaseConfig;
  window.firebaseAuth = auth;
  window.FirebaseAuth = FirebaseAuth;
  window.firebaseAnalytics = analytics;
  window.firebaseDb = db;
  window.FirebaseSync = FirebaseSync;
  console.log("🔥 Firebase Web SDK & Auth initialized for Minadayo MiniApp");
}
