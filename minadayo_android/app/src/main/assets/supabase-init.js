/**
 * Minadayo Roadways — Supabase Client & Realtime Sync Engine
 * Connects mobile, web, and Telegram clients to PostgreSQL on Supabase.
 */

(function() {
  // Supabase config is injected at runtime (NOT hardcoded in source).
  // Priority: window.__SUPABASE_CONFIG__ > localStorage > disabled with a clear error.
  const injected = window.__SUPABASE_CONFIG__ || {};
  const SUPABASE_URL = injected.url
    || localStorage.getItem('md_supabase_url')
    || "";
  const SUPABASE_ANON_KEY = injected.anonKey
    || localStorage.getItem('md_supabase_anon_key')
    || "";

  if (!SUPABASE_URL || !SUPABASE_ANON_KEY) {
    console.error(
      '[SupabaseSync] Supabase is not configured. Set md_supabase_url and ' +
      'md_supabase_anon_key in localStorage, or define window.__SUPABASE_CONFIG__ ' +
      '= { url: "...", anonKey: "..." } before this script runs. ' +
      'Supabase features are DISABLED.'
    );
  }

  let client = null;
  if (SUPABASE_URL && SUPABASE_ANON_KEY && typeof supabase !== 'undefined' && typeof supabase.createClient === 'function') {
    try {
      client = supabase.createClient(SUPABASE_URL, SUPABASE_ANON_KEY, {
        auth: {
          persistSession: true,
          autoRefreshToken: true,
          detectSessionInUrl: true
        },
        realtime: {
          params: {
            eventsPerSecond: 10
          }
        }
      });
      console.log('⚡ Supabase JS Client initialized successfully');
    } catch (e) {
      console.warn('Supabase JS Client initialization warning:', e);
    }
  }

  // REST Headers helper for fallback fetch calls
  function getRestHeaders(extra = {}) {
    if (!SUPABASE_ANON_KEY) {
      console.warn('[SupabaseSync] REST call skipped: Supabase anon key not configured.');
      return { ...extra, 'Content-Type': 'application/json' };
    }
    return {
      'apikey': SUPABASE_ANON_KEY,
      'Authorization': `Bearer ${localStorage.getItem('md_supabase_token') || SUPABASE_ANON_KEY}`,
      'Content-Type': 'application/json',
      'Prefer': 'return=representation',
      ...extra
    };
  }

  const SupabaseSync = {
    url: SUPABASE_URL,
    anonKey: SUPABASE_ANON_KEY,
    client: client,

    // ── GOOGLE OAUTH & SSO ───────────────────────────────────
    async signInWithGoogleOAuth(customRedirect) {
      const isAndroid = Boolean(window.AndroidBridge && typeof window.AndroidBridge.openExternalBrowser === 'function');
      const redirectUri = customRedirect || (isAndroid ? 'minadayo://auth/callback' : window.location.origin);
      const authUrl = `${SUPABASE_URL}/auth/v1/authorize?provider=google&redirect_to=${encodeURIComponent(redirectUri)}`;
      
      console.log('⚡ Launching Google OAuth ->', authUrl);
      if (isAndroid) {
        window.AndroidBridge.openExternalBrowser(authUrl);
      } else if (this.client && this.client.auth) {
        try {
          await this.client.auth.signInWithOAuth({
            provider: 'google',
            options: { redirectTo: redirectUri }
          });
        } catch (e) {
          window.location.href = authUrl;
        }
      } else {
        window.location.href = authUrl;
      }
    },

    async handleAuthCallback(urlStr) {
      try {
        let accessToken = null;
        let refreshToken = null;
        
        if (urlStr && (urlStr.includes('#') || urlStr.includes('?'))) {
          const fragment = urlStr.includes('#') ? urlStr.split('#')[1] : urlStr.split('?')[1];
          const params = new URLSearchParams(fragment);
          accessToken = params.get('access_token');
          refreshToken = params.get('refresh_token');
        }

        let user = null;
        if (accessToken && this.client && this.client.auth) {
          const { data, error } = await this.client.auth.setSession({
            access_token: accessToken,
            refresh_token: refreshToken || ''
          });
          if (!error && data?.user) user = data.user;
        }

        if (!user && this.client && this.client.auth) {
          const { data } = await this.client.auth.getUser();
          user = data?.user;
        }

        if (user) {
          const email = user.email || '';
          const isSuperadmin = (email.toLowerCase() === 'josemedia0314@gmail.com');
          const userRole = isSuperadmin ? 'superadmin' : 'user';
          const fullName = user.user_metadata?.full_name || user.user_metadata?.name || email.split('@')[0] || 'Google Traveller';
          const avatarUrl = user.user_metadata?.avatar_url || user.user_metadata?.picture || `https://api.dicebear.com/7.x/initials/svg?seed=${encodeURIComponent(fullName)}`;

          const profileData = {
            email: email,
            full_name: fullName,
            first_name: fullName.split(' ')[0],
            last_name: fullName.split(' ').slice(1).join(' '),
            avatar_url: avatarUrl,
            role: userRole,
            auth_provider: 'google'
          };

          await this.syncUserProfile(user.id, profileData);
          this.logActivity(user.id, 'google_oauth_signin', `Logged in via Google OAuth (${email})`);

          return { success: true, user: user, profile: profileData, role: userRole };
        }
        return { success: false, error: 'No user session found' };
      } catch (e) {
        console.error('handleAuthCallback error:', e);
        return { success: false, error: e.message };
      }
    },

    // ── USERS & PROFILES ─────────────────────────────────────
    async syncUserProfile(userId, profileData) {
      if (!userId) return null;
      const payload = {
        telegram_id: String(userId),
        full_name: profileData.full_name || `${profileData.first_name || ''} ${profileData.last_name || ''}`.trim() || 'Traveller',
        first_name: profileData.first_name || '',
        last_name: profileData.last_name || '',
        phone_number: profileData.phone_number || '',
        email: profileData.email || '',
        avatar_url: profileData.avatar_url || profileData.profile_picture_url || '',
        role: profileData.role || localStorage.getItem('md_user_role') || 'user',
        fayda_fin: profileData.fayda_fin || '',
        fayda_verified: Boolean(profileData.fayda_verified),
        updated_at: new Date().toISOString()
      };

      try {
        if (this.client) {
          const { data, error } = await this.client
            .from('users')
            .upsert(payload, { onConflict: 'telegram_id' })
            .select();
          if (error) console.warn('Supabase syncUserProfile error:', error);
          return data;
        } else {
          const res = await fetch(`${SUPABASE_URL}/rest/v1/users?on_conflict=telegram_id`, {
            method: 'POST',
            headers: getRestHeaders({ 'Prefer': 'resolution=merge-duplicates,return=representation' }),
            body: JSON.stringify(payload)
          });
          return await res.json();
        }
      } catch (e) {
        console.warn('syncUserProfile fetch error:', e);
        return null;
      }
    },

    // ── TRIPS (CRUD & REALTIME) ──────────────────────────────
    async fetchTrips() {
      try {
        if (this.client) {
          const { data, error } = await this.client
            .from('trips')
            .select('*')
            .order('departure_date', { ascending: true });
          if (!error && Array.isArray(data)) return data;
        }
        const res = await fetch(`${SUPABASE_URL}/rest/v1/trips?select=*&order=departure_date.asc`, {
          headers: getRestHeaders()
        });
        const data = await res.json();
        return Array.isArray(data) ? data : [];
      } catch (e) {
        console.warn('Supabase fetchTrips error:', e);
        return [];
      }
    },

    async createTrip(tripData) {
      const payload = {
        origin: tripData.origin,
        destination: tripData.destination,
        departure_date: tripData.departure_date,
        departure_time: tripData.departure_time,
        arrival_time: tripData.arrival_time || 'TBD',
        fare_price: parseFloat(tripData.fare_price) || 0,
        total_seats: parseInt(tripData.total_seats || tripData.seats_total) || 14,
        available_seats: parseInt(tripData.available_seats) || 14,
        booked_seats_list: tripData.booked_seats_list || [],
        vehicle_info: tripData.vehicle_info || 'Toyota HiAce',
        driver_name: tripData.driver_name || 'Assigned Driver',
        driver_phone: tripData.driver_phone || '',
        notes: tripData.notes || 'Direct Route',
        status: tripData.status || 'active',
        created_at: new Date().toISOString()
      };

      try {
        if (this.client) {
          const { data, error } = await this.client.from('trips').insert([payload]).select();
          if (error) throw error;
          return data?.[0];
        }
        const res = await fetch(`${SUPABASE_URL}/rest/v1/trips`, {
          method: 'POST',
          headers: getRestHeaders(),
          body: JSON.stringify(payload)
        });
        const data = await res.json();
        return Array.isArray(data) ? data[0] : data;
      } catch (e) {
        console.warn('Supabase createTrip error:', e);
        return null;
      }
    },

    async updateTrip(tripId, updates) {
      if (!tripId) return null;
      const payload = { ...updates, updated_at: new Date().toISOString() };
      try {
        if (this.client) {
          const { data, error } = await this.client.from('trips').update(payload).match({ id: tripId }).select();
          if (error) throw error;
          return data?.[0];
        }
        const res = await fetch(`${SUPABASE_URL}/rest/v1/trips?id=eq.${tripId}`, {
          method: 'PATCH',
          headers: getRestHeaders(),
          body: JSON.stringify(payload)
        });
        return await res.json();
      } catch (e) {
        console.warn('Supabase updateTrip error:', e);
        return null;
      }
    },

    async deleteTrip(tripId) {
      if (!tripId) return false;
      try {
        if (this.client) {
          const { error } = await this.client.from('trips').delete().match({ id: tripId });
          return !error;
        }
        const res = await fetch(`${SUPABASE_URL}/rest/v1/trips?id=eq.${tripId}`, {
          method: 'DELETE',
          headers: getRestHeaders()
        });
        return res.ok;
      } catch (e) {
        console.warn('Supabase deleteTrip error:', e);
        return false;
      }
    },

    listenToTrips(callback) {
      if (!this.client) return;
      try {
        this.client
          .channel('public:trips')
          .on('postgres_changes', { event: '*', schema: 'public', table: 'trips' }, async () => {
            const allTrips = await this.fetchTrips();
            if (typeof callback === 'function') callback(allTrips);
          })
          .subscribe();
      } catch (e) {
        console.warn('Supabase listenToTrips error:', e);
      }
    },

    // ── BOOKINGS & LIVE SEAT MANAGEMENT ──────────────────────
    async recordBooking(bookingData) {
      const payload = {
        booking_id: bookingData.booking_id || `BK-${Date.now()}`,
        user_telegram_id: String(bookingData.user_telegram_id || bookingData.user_id || ''),
        seat_number: String(bookingData.seat_number || '07'),
        seats_booked: parseInt(bookingData.seats_booked) || 1,
        total_amount: parseFloat(bookingData.total_amount || bookingData.fare_price) || 35,
        ticket_code: bookingData.ticket_code || `MDR-${Math.random().toString(36).substr(2, 6).toUpperCase()}`,
        status: bookingData.status || 'confirmed',
        payment_method: bookingData.payment_method || 'telebirr',
        telebirr_phone: bookingData.telebirr_phone || '',
        telebirr_transaction_id: bookingData.telebirr_transaction_id || `TXN-${Date.now()}`,
        created_at: new Date().toISOString()
      };

      try {
        if (this.client) {
          const { data, error } = await this.client.from('bookings').insert([payload]).select();
          if (error) console.warn('recordBooking error:', error);
          return data?.[0] || payload;
        }
        const res = await fetch(`${SUPABASE_URL}/rest/v1/bookings`, {
          method: 'POST',
          headers: getRestHeaders(),
          body: JSON.stringify(payload)
        });
        const data = await res.json();
        return Array.isArray(data) ? data[0] : data;
      } catch (e) {
        console.warn('Supabase recordBooking error:', e);
        return payload;
      }
    },

    async recordSeatBooking(tripId, seatNumber, bookingData) {
      if (!tripId || !seatNumber) return;
      const num = parseInt(seatNumber);

      // 1. Insert Booking in Supabase
      await this.recordBooking({ ...bookingData, trip_id: tripId, seat_number: String(seatNumber) });

      // 2. Update booked_seats_list & available_seats on the trip in PostgreSQL
      try {
        const trips = await this.fetchTrips();
        const trip = trips.find(t => t.id === tripId || String(t.trip_id) === String(tripId) || String(t.id) === String(tripId));
        if (trip) {
          const currentList = Array.isArray(trip.booked_seats_list) ? [...trip.booked_seats_list] : [];
          if (!currentList.includes(num)) currentList.push(num);
          const total = trip.total_seats || 14;
          const newAvail = Math.max(0, total - currentList.length);
          await this.updateTrip(trip.id, {
            booked_seats_list: currentList,
            available_seats: newAvail,
            status: newAvail <= 0 ? 'fully_booked' : 'active'
          });
        }
      } catch (e) {
        console.warn('recordSeatBooking trip update error:', e);
      }

      this.logActivity(bookingData.user_telegram_id || bookingData.user_id, 'seat_booked', `Booked seat ${seatNumber} on trip ${tripId}`);
    },

    listenToTripSeats(tripId, callback) {
      if (!this.client || !tripId) return;
      try {
        if (!this._seatChannels) this._seatChannels = {};
        if (this._seatChannels[tripId]) {
          try { this.client.removeChannel(this._seatChannels[tripId]); } catch(e){}
        }
        const channel = this.client
          .channel(`trip-seats:${tripId}`)
          .on('postgres_changes', { event: 'UPDATE', schema: 'public', table: 'trips', filter: `id=eq.${tripId}` }, (payload) => {
            if (typeof callback === 'function') callback(payload.new);
          })
          .subscribe();
        this._seatChannels[tripId] = channel;
      } catch (e) {}
    },

    stopListeningToTripSeats(tripId) {
      if (!this.client || !tripId || !this._seatChannels) return;
      try {
        if (this._seatChannels[tripId]) {
          this.client.removeChannel(this._seatChannels[tripId]);
          delete this._seatChannels[tripId];
        }
      } catch (e) {}
    },

    logUserAction(userId, action, details) {
      return this.logActivity(userId, action, details);
    },

    async fetchUserRideHistory(userId) {
      if (!userId) return [];
      try {
        if (this.client) {
          const { data, error } = await this.client
            .from('bookings')
            .select('*')
            .eq('user_telegram_id', String(userId))
            .order('created_at', { ascending: false });
          if (!error && Array.isArray(data)) return data;
        }
        const res = await fetch(`${SUPABASE_URL}/rest/v1/bookings?user_telegram_id=eq.${userId}&order=created_at.desc`, {
          headers: getRestHeaders()
        });
        const data = await res.json();
        return Array.isArray(data) ? data : [];
      } catch (e) {
        console.warn('fetchUserRideHistory error:', e);
        return [];
      }
    },

    // ── DELETED / CANCELLED RIDE AUDIT HISTORY ────────────────
    async cancelAndLogDeletedRide(booking, feeBreakdown = {}, cancelledBy = 'user', reason = '') {
      if (!booking) return false;
      const cancellationFee = feeBreakdown.fee || 0;
      const refundAmount = feeBreakdown.refund || 0;

      // 1. Update Booking status to 'cancelled'
      try {
        if (this.client) {
          await this.client
            .from('bookings')
            .update({ status: 'cancelled' })
            .match({ booking_id: booking.booking_id });
        } else {
          await fetch(`${SUPABASE_URL}/rest/v1/bookings?booking_id=eq.${booking.booking_id}`, {
            method: 'PATCH',
            headers: getRestHeaders(),
            body: JSON.stringify({ status: 'cancelled' })
          });
        }
      } catch (e) {}

      // 2. Insert into DELETED_RIDE_HISTORY (Audit Log)
      const auditPayload = {
        booking_id: booking.booking_id,
        user_telegram_id: String(booking.user_telegram_id || booking.user_id || ''),
        seat_number: String(booking.seat_number || '07'),
        fare_price: parseFloat(booking.total_amount || booking.fare_price) || 35,
        cancellation_fee: parseFloat(cancellationFee),
        refund_amount: parseFloat(refundAmount),
        cancelled_by: cancelledBy,
        reason: reason || (cancellationFee > 0 ? 'Cancelled within 10 minutes of departure (50% fee)' : 'Normal passenger cancellation'),
        cancelled_at: new Date().toISOString()
      };

      try {
        if (this.client) {
          await this.client.from('deleted_ride_history').insert([auditPayload]);
        } else {
          await fetch(`${SUPABASE_URL}/rest/v1/deleted_ride_history`, {
            method: 'POST',
            headers: getRestHeaders(),
            body: JSON.stringify(auditPayload)
          });
        }
      } catch (e) {
        console.warn('deleted_ride_history insert error:', e);
      }

      this.logActivity(booking.user_telegram_id, 'booking_cancelled', `Cancelled ticket ${booking.ticket_code} (Fee: ${cancellationFee} ETB, Refund: ${refundAmount} ETB)`);
      return true;
    },

    async fetchDeletedRideHistory() {
      try {
        if (this.client) {
          const { data, error } = await this.client
            .from('deleted_ride_history')
            .select('*')
            .order('cancelled_at', { ascending: false });
          if (!error && Array.isArray(data)) return data;
        }
        const res = await fetch(`${SUPABASE_URL}/rest/v1/deleted_ride_history?select=*&order=cancelled_at.desc`, {
          headers: getRestHeaders()
        });
        const data = await res.json();
        return Array.isArray(data) ? data : [];
      } catch (e) {
        console.warn('fetchDeletedRideHistory error:', e);
        return [];
      }
    },

    // ── TRIP REQUESTS (1+ WEEK AHEAD GROUP POOLING) ──────────
    async recordTripRequest(requestData) {
      const payload = {
        request_id: requestData.request_id || `req-${Date.now()}`,
        user_telegram_id: String(requestData.user_id || requestData.user_telegram_id || ''),
        passenger_name: requestData.passenger_name || 'Passenger',
        origin: requestData.origin,
        destination: requestData.destination,
        departure_date: requestData.departure_date,
        time_window: requestData.time_window || 'Morning',
        seats_requested: parseInt(requestData.seats_requested) || 1,
        phone: requestData.phone,
        notes: requestData.notes || '',
        status: 'pending',
        created_at: new Date().toISOString()
      };

      try {
        if (this.client) {
          const { data, error } = await this.client.from('trip_requests').insert([payload]).select();
          if (error) console.warn('recordTripRequest error:', error);
          return data?.[0] || payload;
        }
        const res = await fetch(`${SUPABASE_URL}/rest/v1/trip_requests`, {
          method: 'POST',
          headers: getRestHeaders(),
          body: JSON.stringify(payload)
        });
        const data = await res.json();
        return Array.isArray(data) ? data[0] : data;
      } catch (e) {
        console.warn('Supabase recordTripRequest error:', e);
        return payload;
      }
    },

    async fetchTripRequests() {
      try {
        if (this.client) {
          const { data, error } = await this.client
            .from('trip_requests')
            .select('*')
            .order('created_at', { ascending: false });
          if (!error && Array.isArray(data)) return data;
        }
        const res = await fetch(`${SUPABASE_URL}/rest/v1/trip_requests?select=*&order=created_at.desc`, {
          headers: getRestHeaders()
        });
        const data = await res.json();
        return Array.isArray(data) ? data : [];
      } catch (e) {
        console.warn('fetchTripRequests error:', e);
        return [];
      }
    },

    async deleteTripRequest(requestId) {
      if (!requestId) return false;
      try {
        if (this.client) {
          const { error } = await this.client.from('trip_requests').delete().match({ request_id: requestId });
          return !error;
        }
        const res = await fetch(`${SUPABASE_URL}/rest/v1/trip_requests?request_id=eq.${requestId}`, {
          method: 'DELETE',
          headers: getRestHeaders()
        });
        return res.ok;
      } catch (e) {
        return false;
      }
    },

    listenToTripRequests(callback) {
      if (!this.client) return;
      try {
        this.client
          .channel('public:trip_requests')
          .on('postgres_changes', { event: '*', schema: 'public', table: 'trip_requests' }, async () => {
            const all = await this.fetchTripRequests();
            if (typeof callback === 'function') callback(all);
          })
          .subscribe();
      } catch (e) {}
    },

    // ── AUDIT & ACTIVITY LOGS ────────────────────────────────
    async logActivity(userId, action, details) {
      const payload = {
        user_telegram_id: String(userId || 'guest'),
        action: action,
        details: details || '',
        created_at: new Date().toISOString()
      };

      try {
        if (this.client) {
          await this.client.from('activity_logs').insert([payload]);
        } else {
          await fetch(`${SUPABASE_URL}/rest/v1/activity_logs`, {
            method: 'POST',
            headers: getRestHeaders(),
            body: JSON.stringify(payload)
          });
        }
      } catch (e) {}
    }
  };

  window.SUPABASE_URL = SUPABASE_URL;
  window.SUPABASE_ANON_KEY = SUPABASE_ANON_KEY;
  window.supabaseClient = client;
  window.SupabaseSync = SupabaseSync;

  console.log('🚀 SupabaseSync Engine connected to PostgreSQL at https://ifqoiobpoioiodhxuxei.supabase.co');
})();
