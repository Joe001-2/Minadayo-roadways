// App Check debug token: DEBUG BUILDS ONLY (flag injected via runtime-config.js).
// Release builds must use a real reCAPTCHA site key (window.RECAPTCHA_V3_SITE_KEY)
// registered in Firebase Console -> App Check.
if (window.__APP_CONFIG__ && window.__APP_CONFIG__.debugBuild) {
  self.FIREBASE_APPCHECK_DEBUG_TOKEN = true;
}

(function() {
  const firebaseConfig = {
    apiKey: "AIzaSyCc9rLe4QLNZK6EdxPC3iHxtqs2gGQzKrQ",
    authDomain: "minadayo-roadways.firebaseapp.com",
    databaseURL: "https://minadayo-roadways-default-rtdb.firebaseio.com",
    projectId: "minadayo-roadways",
    storageBucket: "minadayo-roadways.firebasestorage.app",
    messagingSenderId: "283613838457",
    appId: "1:283613838457:web:4e752a5568cd5fe78728a8",
    measurementId: "G-EN5MB3ZJ86"
  };

  let app = null;
  let auth = null;
  let db = null;
  let analytics = null;
  let appCheck = null;

  try {
    if (typeof firebase !== 'undefined') {
      if (!firebase.apps || !firebase.apps.length) {
        app = firebase.initializeApp(firebaseConfig);
      } else {
        app = firebase.app();
      }
      if (typeof firebase.auth === 'function') {
        auth = firebase.auth();
      }
      if (typeof firebase.database === 'function') {
        db = firebase.database();
      }
      if (typeof firebase.analytics === 'function') {
        try { analytics = firebase.analytics(); } catch (e) {}
      }
      if (typeof firebase.appCheck === 'function') {
        try {
          const debugBuild = !!(window.__APP_CONFIG__ && window.__APP_CONFIG__.debugBuild);
          const debugTokenActive = typeof self.FIREBASE_APPCHECK_DEBUG_TOKEN !== 'undefined'
            && self.FIREBASE_APPCHECK_DEBUG_TOKEN === true;
          // Google's public TEST reCAPTCHA key - never use outside local/debug builds.
          const testSiteKey = '6LeIxAcTAAAAAJcZVRqyHh71UMIEGNQ_MXjiZKhI';
          if (debugTokenActive) {
            appCheck = firebase.appCheck();
            if (typeof firebase.appCheck.ReCaptchaV3Provider === 'function') {
              appCheck.activate(new firebase.appCheck.ReCaptchaV3Provider(testSiteKey), true);
            } else {
              appCheck.activate(testSiteKey, true);
            }
            console.log('[Firebase AppCheck] Initialized in DEBUG mode (debug token active)');
          } else {
            const siteKey = window.RECAPTCHA_V3_SITE_KEY || '';
            if (!siteKey) {
              console.warn('[Firebase AppCheck] Skipped: no window.RECAPTCHA_V3_SITE_KEY configured for release. Set it in Firebase Console -> App Check.');
            } else {
              appCheck = firebase.appCheck();
              if (typeof firebase.appCheck.ReCaptchaV3Provider === 'function') {
                appCheck.activate(new firebase.appCheck.ReCaptchaV3Provider(siteKey), false);
              } else {
                appCheck.activate(siteKey, false);
              }
              console.log('[Firebase AppCheck] Initialized with reCAPTCHA v3 provider');
            }
          }
        } catch (e) {
          console.warn('[Firebase AppCheck] Init warning:', e);
        }
      }
    }
  } catch (e) {
    console.warn("Firebase core init warning:", e);
  }

  const FirebaseAuth = {
    auth: auth,
    appCheck: appCheck,
    currentUser: null,
    idToken: null,

    init(onUserChange) {
      if (!auth && typeof firebase !== 'undefined' && typeof firebase.auth === 'function') {
        try { auth = firebase.auth(); this.auth = auth; } catch(e){}
      }
      if (!auth) return;
      try {
        auth.onAuthStateChanged(async (user) => {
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
            } catch (e) {}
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
          console.warn('getIdToken error:', e);
        }
      }
      return localStorage.getItem('md_firebase_id_token') || null;
    },

    async signInWithGoogle() {
      if (!auth && typeof firebase !== 'undefined' && typeof firebase.auth === 'function') {
        auth = firebase.auth();
        this.auth = auth;
      }
      if (!auth) return { success: false, error: 'Firebase Auth is not available in this browser context.' };
      try {
        const provider = new firebase.auth.GoogleAuthProvider();
        const result = await auth.signInWithPopup(provider);
        this.currentUser = result.user;
        this.idToken = await result.user.getIdToken();
        localStorage.setItem('md_firebase_id_token', this.idToken);
        return { success: true, user: result.user, token: this.idToken };
      } catch (error) {
        console.error('Google Sign-In Error:', error);
        let errMsg = error.message || error.code || 'Google sign-in failed';
        if (error.code === 'auth/unauthorized-domain') {
          errMsg = `Domain (${window.location.hostname}) is not authorized in Firebase Console. Please add ${window.location.hostname} to Authorized Domains in Firebase Console -> Authentication -> Settings -> Authorized Domains.`;
        } else if (error.code === 'auth/popup-blocked') {
          errMsg = 'Popup blocked by browser. Please allow popups or use Telegram SSO.';
        } else if (error.code === 'auth/popup-closed-by-user') {
          errMsg = 'Sign-in popup was closed before completing.';
        }
        return { success: false, error: errMsg, code: error.code };
      }
    },

    setupRecaptcha(containerId = 'login-recaptcha-box') {
      if (!auth && typeof firebase !== 'undefined' && typeof firebase.auth === 'function') {
        auth = firebase.auth();
        this.auth = auth;
      }
      if (!auth) return null;
      try {
        const container = document.getElementById(containerId);
        if (!container) return null;
        if (window.recaptchaVerifier) {
          try { window.recaptchaVerifier.clear(); } catch(e){}
          window.recaptchaVerifier = null;
        }
        window.recaptchaVerifier = new firebase.auth.RecaptchaVerifier(containerId, {
          size: 'invisible',
          callback: () => {
            console.log('reCAPTCHA solved');
          },
          'expired-callback': () => {
            console.warn('reCAPTCHA expired');
          }
        });
        return window.recaptchaVerifier;
      } catch (e) {
        console.warn('reCAPTCHA setup error:', e);
        return null;
      }
    },

    async sendPhoneOtp(phoneNumber, appVerifier) {
      if (!auth && typeof firebase !== 'undefined' && typeof firebase.auth === 'function') {
        auth = firebase.auth();
        this.auth = auth;
      }
      if (!auth) return { success: false, error: 'Firebase Auth is not ready.' };
      try {
        if (!appVerifier) {
          appVerifier = this.setupRecaptcha('login-recaptcha-box') || this.setupRecaptcha('webappRecaptchaBox');
        }
        if (!appVerifier) {
          return { success: false, error: 'reCAPTCHA verification container could not be initialized.' };
        }
        const confirmationResult = await auth.signInWithPhoneNumber(phoneNumber, appVerifier);
        window.confirmationResult = confirmationResult;
        return { success: true, confirmationResult };
      } catch (error) {
        console.error('Phone OTP Error:', error);
        let errMsg = error.message || error.code || 'Failed to send SMS code';
        if (error.code === 'auth/invalid-phone-number') {
          errMsg = 'Invalid phone number format. Please enter a valid Ethiopian number (e.g. 911223344).';
        } else if (error.code === 'auth/unauthorized-domain') {
          errMsg = `Domain (${window.location.hostname}) is not authorized in Firebase Console. Please add ${window.location.hostname} to Authorized Domains in Firebase Console -> Authentication -> Settings -> Authorized Domains.`;
        } else if (error.code === 'auth/operation-not-allowed') {
          errMsg = 'Phone Authentication is not enabled in Firebase Console. Please enable "Phone" in Firebase Console -> Authentication -> Sign-in method.';
        } else if (error.code === 'auth/quota-exceeded') {
          errMsg = 'SMS quota exceeded for today. Please use Telegram SSO or Google Sign-In.';
        } else if (error.code === 'auth/captcha-check-failed') {
          errMsg = 'reCAPTCHA security check failed. Please try again.';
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
        console.error('Phone OTP verify error:', error);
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
      if (auth) {
        try { await auth.signOut(); } catch(e){}
      }
      this.currentUser = null;
      this.idToken = null;
      localStorage.removeItem('md_firebase_id_token');
      localStorage.removeItem('md_auth_user');
      return { success: true };
    }
  };

  const FirebaseSync = {
    db: db,
    analytics: analytics,

    syncUserProfile(userId, profileData) {
      if (!db && typeof firebase !== 'undefined' && typeof firebase.database === 'function') {
        db = firebase.database();
        this.db = db;
      }
      if (!db || !userId) return;
      try {
        db.ref(`users/${userId}`).update({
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
        try { analytics.logEvent(action, { user_id: String(userId), details: String(details) }); } catch(e){}
      }
      if (!db && typeof firebase !== 'undefined' && typeof firebase.database === 'function') {
        db = firebase.database();
        this.db = db;
      }
      if (db && userId) {
        try {
          db.ref(`activity_logs/${userId}`).push({
            action: action,
            details: details,
            timestamp: new Date().toISOString()
          });
        } catch(e){}
      }
    },

    listenToTrips(callback) {
      if (!db && typeof firebase !== 'undefined' && typeof firebase.database === 'function') {
        db = firebase.database();
        this.db = db;
      }
      if (!db) return;
      try {
        db.ref('trips').on('value', (snapshot) => {
          const data = snapshot.val();
          if (data && typeof callback === 'function') {
            callback(Object.values(data));
          }
        });
      } catch(e){}
    },

    listenToTripSeats(tripId, callback) {
      if (!db && typeof firebase !== 'undefined' && typeof firebase.database === 'function') {
        db = firebase.database();
        this.db = db;
      }
      if (!db || !tripId) return;
      try {
        db.ref(`trips/${tripId}`).off('value');
        db.ref(`trips/${tripId}`).on('value', (snapshot) => {
          const data = snapshot.val();
          if (data && typeof callback === 'function') callback(data);
        });
      } catch(e){}
    },

    stopListeningToTripSeats(tripId) {
      if (!db && typeof firebase !== 'undefined' && typeof firebase.database === 'function') {
        db = firebase.database();
        this.db = db;
      }
      if (!db || !tripId) return;
      try {
        db.ref(`trips/${tripId}`).off('value');
      } catch(e){}
    },

    recordSeatBooking(tripId, seatNumber, bookingData) {
      if (!db && typeof firebase !== 'undefined' && typeof firebase.database === 'function') {
        db = firebase.database();
        this.db = db;
      }
      if (!db || !tripId) return;
      try {
        const seatNumInt = parseInt(seatNumber, 10);
        const tripRef = db.ref(`trips/${tripId}`);
        tripRef.once('value').then((snapshot) => {
          const trip = snapshot.val() || {};
          const currentSeats = Array.isArray(trip.booked_seats_list) ? [...trip.booked_seats_list] : [];
          if (seatNumInt && !currentSeats.includes(seatNumInt)) {
            currentSeats.push(seatNumInt);
            const currentAvail = trip.available_seats !== undefined ? trip.available_seats : 14;
            const newAvail = Math.max(0, currentAvail - 1);
            tripRef.update({
              trip_id: tripId,
              booked_seats_list: currentSeats,
              available_seats: newAvail,
              status: newAvail <= 0 ? 'fully_booked' : (trip.status || 'active')
            });
          }
        }).catch(() => {});

        if (bookingData && bookingData.booking_id) {
          db.ref(`bookings/${bookingData.booking_id}`).set({
            ...bookingData,
            trip_id: tripId,
            seat_number: String(seatNumber),
            created_at: new Date().toISOString()
          });
        }
      } catch (e) {}
    },

    recordTripRequest(requestData) {
      if (!db && typeof firebase !== 'undefined' && typeof firebase.database === 'function') {
        db = firebase.database();
        this.db = db;
      }
      if (!db || !requestData || !requestData.request_id) return;
      try {
        db.ref(`trip_requests/${requestData.request_id}`).set({
          ...requestData,
          status: 'pending',
          created_at: new Date().toISOString()
        });
      } catch (e) {
        console.warn('FirebaseSync recordTripRequest error:', e);
      }
    },

    listenToTripRequests(callback) {
      if (!db && typeof firebase !== 'undefined' && typeof firebase.database === 'function') {
        db = firebase.database();
        this.db = db;
      }
      if (!db) return;
      try {
        db.ref('trip_requests').on('value', (snapshot) => {
          const data = snapshot.val();
          if (typeof callback === 'function') {
            callback(data ? Object.values(data) : []);
          }
        });
      } catch (e) {}
    },

    deleteTripRequest(requestId) {
      if (!db && typeof firebase !== 'undefined' && typeof firebase.database === 'function') {
        db = firebase.database();
        this.db = db;
      }
      if (!db || !requestId) return;
      try {
        db.ref(`trip_requests/${requestId}`).remove();
      } catch (e) {}
    }
  };

  // Expose immediately on window
  window.firebaseConfig = firebaseConfig;
  window.firebaseApp = app;
  window.firebaseAuth = auth;
  window.FirebaseAuth = FirebaseAuth;
  window.firebaseAnalytics = analytics;
  window.firebaseDb = db;
  window.FirebaseSync = FirebaseSync;

  console.log("🔥 Firebase (Compat) initialized synchronously on window");
})();
