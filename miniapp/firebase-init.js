// Enable Firebase App Check Debug Token (must be set before calling initializeAppCheck / activate)
self.FIREBASE_APPCHECK_DEBUG_TOKEN = true;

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
      if (typeof firebase.appCheck === 'function' && window.RECAPTCHA_V3_SITE_KEY) {
        try {
          appCheck = firebase.appCheck();
          if (typeof firebase.appCheck.ReCaptchaV3Provider === 'function') {
            appCheck.activate(new firebase.appCheck.ReCaptchaV3Provider(window.RECAPTCHA_V3_SITE_KEY), true);
          } else {
            appCheck.activate(window.RECAPTCHA_V3_SITE_KEY, true);
          }
          console.log('[Firebase AppCheck] Initialized');
        } catch (e) {
          console.warn('[Firebase AppCheck] Init warning:', e);
        }
      }
    }
  } catch (e) {
    console.warn("Firebase core init warning:", e);
  }

  // --- FirebaseUI Web Compatible Country Codes Data ---
  const FIREBASEUI_COUNTRY_DATA = [
    { name: "Ethiopia", dialCode: "+251", code: "ET", emoji: "🇪🇹", popular: true },
    { name: "Kenya", dialCode: "+254", code: "KE", emoji: "🇰🇪", popular: true },
    { name: "Djibouti", dialCode: "+253", code: "DJ", emoji: "🇩🇯", popular: true },
    { name: "Somalia", dialCode: "+252", code: "SO", emoji: "🇸🇴", popular: true },
    { name: "Sudan", dialCode: "+249", code: "SD", emoji: "🇸🇩", popular: true },
    { name: "Eritrea", dialCode: "+291", code: "ER", emoji: "🇪🇷", popular: true },
    { name: "United States", dialCode: "+1", code: "US", emoji: "🇺🇸", popular: true },
    { name: "United Kingdom", dialCode: "+44", code: "GB", emoji: "🇬🇧", popular: true },
    { name: "United Arab Emirates", dialCode: "+971", code: "AE", emoji: "🇦🇪", popular: true },
    { name: "Saudi Arabia", dialCode: "+966", code: "SA", emoji: "🇸🇦", popular: true },
    { name: "Uganda", dialCode: "+256", code: "UG", emoji: "🇺🇬" },
    { name: "Tanzania", dialCode: "+255", code: "TZ", emoji: "🇹🇿" },
    { name: "Rwanda", dialCode: "+250", code: "RW", emoji: "🇷🇼" },
    { name: "Egypt", dialCode: "+20", code: "EG", emoji: "🇪🇬" },
    { name: "South Africa", dialCode: "+27", code: "ZA", emoji: "🇿🇦" },
    { name: "Nigeria", dialCode: "+234", code: "NG", emoji: "🇳🇬" },
    { name: "Ghana", dialCode: "+233", code: "GH", emoji: "🇬🇭" },
    { name: "Canada", dialCode: "+1", code: "CA", emoji: "🇨🇦" },
    { name: "Germany", dialCode: "+49", code: "DE", emoji: "🇩🇪" },
    { name: "France", dialCode: "+33", code: "FR", emoji: "🇫🇷" },
    { name: "Italy", dialCode: "+39", code: "IT", emoji: "🇮🇹" },
    { name: "Netherlands", dialCode: "+31", code: "NL", emoji: "🇳🇱" },
    { name: "Sweden", dialCode: "+46", code: "SE", emoji: "🇸🇪" },
    { name: "Norway", dialCode: "+47", code: "NO", emoji: "🇳🇴" },
    { name: "Switzerland", dialCode: "+41", code: "CH", emoji: "🇨🇭" },
    { name: "Australia", dialCode: "+61", code: "AU", emoji: "🇦🇺" },
    { name: "China", dialCode: "+86", code: "CN", emoji: "🇨🇳" },
    { name: "India", dialCode: "+91", code: "IN", emoji: "🇮🇳" },
    { name: "Israel", dialCode: "+972", code: "IL", emoji: "🇮🇱" },
    { name: "Qatar", dialCode: "+974", code: "QA", emoji: "🇶🇦" },
    { name: "Kuwait", dialCode: "+965", code: "KW", emoji: "🇰🇼" },
    { name: "Bahrain", dialCode: "+973", code: "BH", emoji: "🇧🇭" },
    { name: "Oman", dialCode: "+968", code: "OM", emoji: "🇴🇲" },
    { name: "Turkey", dialCode: "+90", code: "TR", emoji: "🇹🇷" }
  ];

  // --- FirebaseUI Web Error Translation Map ---
  const FIREBASEUI_ERROR_MAP = {
    "auth/invalid-phone-number": "The phone number is invalid. Please check the digits and country code.",
    "auth/missing-phone-number": "Please provide a phone number.",
    "auth/quota-exceeded": "SMS quota has been exceeded for this project. Please try again later or use alternative sign-in.",
    "auth/code-expired": "The SMS verification code has expired. Please request a new code.",
    "auth/captcha-check-failed": "reCAPTCHA verification failed. Please try again.",
    "auth/missing-verification-id": "Please complete the verification process first.",
    "auth/missing-verification-code": "Please enter the 6-digit verification code.",
    "auth/invalid-verification-code": "Invalid verification code. Please check and try again.",
    "auth/too-many-requests": "Too many failed attempts. We have blocked all requests from this device due to unusual activity. Please try again later.",
    "auth/operation-not-allowed": "Phone Authentication is not enabled in Firebase Console. Please enable Phone sign-in method in Firebase Console -> Authentication.",
    "auth/unauthorized-domain": "This domain is not authorized in Firebase Console. Please add it in Firebase Console -> Authentication -> Settings -> Authorized Domains.",
    "auth/network-request-failed": "Unable to connect to Firebase. Please check your internet connection.",
    "auth/user-disabled": "This user account has been disabled.",
    "auth/popup-closed-by-user": "Sign-in popup was closed before completing.",
    "auth/popup-blocked": "Popup was blocked by the browser. Please allow popups for this site.",
    "auth/provider-already-linked": "This phone number is already linked to another account."
  };

  function mapFirebaseUIError(error) {
    if (!error) return "An unexpected error occurred. Please try again.";
    const code = typeof error === 'string' ? error : (error.code || error.message || '');
    if (FIREBASEUI_ERROR_MAP[code]) {
      return FIREBASEUI_ERROR_MAP[code];
    }
    if (error.message && typeof error.message === 'string') {
      // Check for code inside message string
      for (const [k, v] of Object.entries(FIREBASEUI_ERROR_MAP)) {
        if (error.message.includes(k)) return v;
      }
      return error.message;
    }
    return "Authentication failed. Please verify your phone number and try again.";
  }

  const FirebaseAuth = {
    auth: auth,
    appCheck: appCheck,
    currentUser: null,
    idToken: null,
    countryData: FIREBASEUI_COUNTRY_DATA,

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

    getCountryList() {
      return FIREBASEUI_COUNTRY_DATA;
    },

    formatPhoneNumber(raw, dialCode = '+251') {
      if (!raw) return '';
      let cleaned = String(raw).trim().replace(/[\s\-\(\)]/g, '');
      if (cleaned.startsWith('+')) {
        return cleaned;
      }
      if (cleaned.startsWith('0')) {
        cleaned = cleaned.substring(1);
      }
      const prefix = dialCode.startsWith('+') ? dialCode : ('+' + dialCode);
      // Avoid double dialing prefix
      const numPrefix = prefix.replace('+', '');
      if (cleaned.startsWith(numPrefix)) {
        return '+' + cleaned;
      }
      return prefix + cleaned;
    },

    mapAuthError(err) {
      return mapFirebaseUIError(err);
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
        return { success: false, error: mapFirebaseUIError(error), code: error.code };
      }
    },

    /**
     * Set up reCAPTCHA verifier for phone verification.
     * Uses invisible or normal reCAPTCHA container.
     */
    setupRecaptcha(containerId = 'login-recaptcha-box', invisible = true) {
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
        container.innerHTML = '';
        window.recaptchaVerifier = new firebase.auth.RecaptchaVerifier(containerId, {
          size: invisible ? 'invisible' : 'normal',
          callback: (response) => {
            console.log('[FirebaseUI Phone] reCAPTCHA verified successfully');
          },
          'expired-callback': () => {
            console.warn('[FirebaseUI Phone] reCAPTCHA expired. Resetting verifier.');
          }
        }, auth);
        return window.recaptchaVerifier;
      } catch (e) {
        console.warn('reCAPTCHA setup error:', e);
        return null;
      }
    },

    /**
     * FirebaseUI-compliant phone OTP sender
     */
    async sendPhoneOtp(phoneNumber, appVerifier) {
      if (!auth && typeof firebase !== 'undefined' && typeof firebase.auth === 'function') {
        auth = firebase.auth();
        this.auth = auth;
      }
      if (!auth) return { success: false, error: 'Firebase Auth is not ready.' };
      try {
        if (!appVerifier) {
          appVerifier = this.setupRecaptcha('login-recaptcha-box') || this.setupRecaptcha('webappRecaptchaBox') || this.setupRecaptcha('recaptcha-container');
        }
        if (!appVerifier) {
          return { success: false, error: 'reCAPTCHA verification container could not be initialized.' };
        }

        const confirmationResult = await auth.signInWithPhoneNumber(phoneNumber, appVerifier);
        window.confirmationResult = confirmationResult;
        return { success: true, confirmationResult, verificationId: confirmationResult.verificationId };
      } catch (error) {
        console.error('Phone OTP Error:', error);
        return { success: false, error: mapFirebaseUIError(error), code: error.code };
      }
    },

    /**
     * FirebaseUI-compliant phone OTP verification
     */
    async verifyPhoneOtp(confirmationResult, code) {
      try {
        if (!confirmationResult || typeof confirmationResult.confirm !== 'function') {
          // If we have verificationId without confirmationResult, use PhoneAuthProvider.credential
          if (typeof confirmationResult === 'string' && auth) {
            const credential = firebase.auth.PhoneAuthProvider.credential(confirmationResult, code);
            const userCred = await auth.signInWithCredential(credential);
            this.currentUser = userCred.user;
            this.idToken = await userCred.user.getIdToken();
            localStorage.setItem('md_firebase_id_token', this.idToken);
            return { success: true, user: userCred.user, token: this.idToken };
          }
          return { success: false, error: 'No SMS verification session active. Please request a new code.' };
        }
        const result = await confirmationResult.confirm(code);
        this.currentUser = result.user;
        this.idToken = await result.user.getIdToken();
        localStorage.setItem('md_firebase_id_token', this.idToken);
        return { success: true, user: result.user, token: this.idToken };
      } catch (error) {
        console.error('Phone OTP verify error:', error);
        return { success: false, error: mapFirebaseUIError(error), code: error.code };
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
        const seatNums = String(seatNumber).split(',').map(s => parseInt(s.trim(), 10)).filter(n => !isNaN(n));
        const tripRef = db.ref(`trips/${tripId}`);
        tripRef.once('value').then((snapshot) => {
          const trip = snapshot.val() || {};
          const currentSeats = Array.isArray(trip.booked_seats_list) ? [...trip.booked_seats_list] : [];
          seatNums.forEach(num => {
            if (num && !currentSeats.includes(num)) {
              currentSeats.push(num);
            }
          });
          const totalSeats = trip.total_seats || trip.seats_total || 14;
          const newAvail = Math.max(0, totalSeats - currentSeats.length);
          const updatePayload = {
            trip_id: tripId,
            booked_seats_list: currentSeats,
            available_seats: newAvail,
            total_seats: totalSeats,
            status: newAvail <= 0 ? 'fully_booked' : (trip.status || 'active')
          };
          if (!trip.origin && bookingData && bookingData.origin) {
            updatePayload.origin = bookingData.origin;
            updatePayload.destination = bookingData.destination || '';
            updatePayload.departure_date = bookingData.departure_date || '';
            updatePayload.departure_time = bookingData.departure_time || '';
            updatePayload.fare_price = bookingData.fare_price || 35;
          }
          tripRef.update(updatePayload);
        }).catch(() => {});

        if (bookingData && bookingData.booking_id) {
          db.ref(`bookings/${bookingData.booking_id}`).set({
            ...bookingData,
            trip_id: tripId,
            seat_number: String(seatNumber),
            seats_booked: seatNums.length || 1,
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
  window.FIREBASEUI_COUNTRY_DATA = FIREBASEUI_COUNTRY_DATA;
  window.FIREBASEUI_ERROR_MAP = FIREBASEUI_ERROR_MAP;

  console.log("🔥 FirebaseUI-Enhanced Authentication & Sync Initialized on window");
})();
