# Minadayo Roadways - Shared Taxi Booking App

A Telegram mini app for booking shared taxi rides with integrated payment receipt verification system.

## Features

✨ **Core Features:**
- 🚕 Create and search shared taxi rides
- 👥 Match riders by destination and departure time
- 💰 Split ride costs with other passengers
- 🧾 Digital payment receipts with driver verification
- 📱 Telegram bot integration
- 🎯 Real-time ride matching algorithm

## Project Structure

```
Minadayo roadways/
├── backend/              # Python FastAPI backend
│   ├── app/
│   │   ├── routes/       # API endpoints (users, rides, receipts)
│   │   ├── services/     # Business logic
│   │   ├── models.py     # Pydantic models
│   │   ├── config.py     # Configuration
│   │   ├── firebase_db.py  # Firebase integration
│   │   └── telegram_bot.py # Telegram bot handlers
│   ├── main.py           # FastAPI entry point
│   └── requirements.txt   # Python dependencies
│
└── frontend/             # React Vite mini app
    ├── src/
    │   ├── components/   # React components
    │   ├── styles/       # CSS files
    │   ├── api/          # API client
    │   └── utils/        # Utilities
    ├── index.html        # Entry HTML
    ├── package.json      # NPM dependencies
    └── vite.config.js    # Vite configuration
```

## Tech Stack

### Backend
- **Framework:** FastAPI (Python)
- **Database:** Firebase Realtime Database
- **Telegram Bot:** python-telegram-bot
- **Server:** Uvicorn

### Frontend
- **Framework:** React 18 + Vite
- **API Client:** Axios
- **Routing:** React Router
- **Styling:** CSS3

## Setup Instructions

### Prerequisites
- Python 3.8+
- Node.js 16+
- Firebase project with Realtime Database
- Telegram Bot Token

### Backend Setup

1. **Install dependencies:**
   ```bash
   cd backend
   pip install -r requirements.txt
   ```

2. **Configure environment:**
   ```bash
   cp .env.example .env
   ```
   
   Edit `.env` with:
   - `TELEGRAM_BOT_TOKEN`: Your Telegram bot token from @BotFather
   - `TELEGRAM_WEBHOOK_URL`: Your webhook URL (for production)
   - `FIREBASE_CREDENTIALS_PATH`: Path to Firebase service account JSON
   - `FIREBASE_DATABASE_URL`: Your Firebase Realtime DB URL

3. **Setup Firebase Credentials:**
   - Go to Firebase Console → Project Settings
   - Download service account JSON key
   - Save as `firebase-credentials.json` in backend folder

4. **Run the server:**
   ```bash
   python main.py
   ```
   
   Server will start at `http://localhost:8000`

### Frontend Setup

1. **Install dependencies:**
   ```bash
   cd frontend
   npm install
   ```

2. **Create .env file:**
   ```bash
   echo "REACT_APP_API_URL=http://localhost:8000/api/v1" > .env
   ```

3. **Start development server:**
   ```bash
   npm run dev
   ```
   
   Access at `http://localhost:5173`

## API Endpoints

### Users
- `POST /api/v1/users/register` - Register/update user
- `GET /api/v1/users/{telegram_id}/profile` - Get user profile
- `PUT /api/v1/users/{telegram_id}/phone` - Update phone number

### Rides
- `POST /api/v1/rides/create` - Create new ride
- `GET /api/v1/rides/search/{destination}` - Search rides
- `POST /api/v1/rides/join/{ride_id}` - Join a ride
- `GET /api/v1/rides/{ride_id}` - Get ride details
- `POST /api/v1/rides/{ride_id}/cancel` - Cancel ride
- `POST /api/v1/rides/{ride_id}/complete` - Complete ride

### Receipts
- `POST /api/v1/receipts/submit` - Submit payment receipt
- `GET /api/v1/receipts/{receipt_id}` - Get receipt details
- `POST /api/v1/receipts/{receipt_id}/verify` - Verify receipt
- `GET /api/v1/receipts/ride/{ride_id}/all` - Get all receipts for ride
- `GET /api/v1/receipts/{receipt_id}/digital` - Get digital receipt

## Telegram Bot Commands

- `/start` - Start the bot and access the mini app
- `/help` - Show help and features
- `/status` - Check ride status
- `/rides` - Manage your rides
- `/contact` - Get support info

## Payment Flow

1. **User joins a ride** → Designated payment spot/method
2. **User submits receipt** → Uploads payment proof (bank transfer, cash, etc.)
3. **Receipt verification** → Driver/admin verifies payment
4. **Digital receipt generated** → User gets code to show driver
5. **Ride completion** → Driver confirms, user can rate

## Database Schema

### Users Collection
```
users/{telegram_id}
├── first_name
├── last_name
├── username
├── phone_number
├── created_at
├── rides_completed
├── rating
└── verified
```

### Rides Collection
```
rides/{ride_id}
├── creator_telegram_id
├── origin
├── destination
├── departure_time
├── passengers[]
├── max_passengers
├── available_seats
├── status
├── created_at
└── notes
```

### Receipts Collection
```
receipts/{receipt_id}
├── ride_id
├── user_telegram_id
├── receipt_image_url
├── amount
├── payment_method
├── verified
├── created_at
└── verification_notes
```

## Deployment

### Backend (Using Heroku/Railway/AWS)
```bash
# Build
pip freeze > requirements.txt

# Deploy
# Follow platform-specific instructions
```

### Frontend (Using Vercel/Netlify)
```bash
# Build
npm run build

# Deploy dist/ folder
```

### Telegram Webhook Setup
1. Set webhook URL: `https://yourdomain.com/api/v1/telegram/webhook`
2. Update in `.env` and Telegram Bot API

## Configuration

### Environment Variables

**Backend (.env):**
```
TELEGRAM_BOT_TOKEN=your_token
TELEGRAM_WEBHOOK_URL=https://your-domain.com/api/v1/telegram/webhook
FIREBASE_CREDENTIALS_PATH=firebase-credentials.json
FIREBASE_DATABASE_URL=https://your-project.firebaseio.com
API_HOST=0.0.0.0
API_PORT=8000
DEBUG=True
```

**Frontend (.env):**
```
REACT_APP_API_URL=http://localhost:8000/api/v1
```

## Development Workflow

1. **Backend Development:**
   - Modify files in `backend/app/`
   - Server auto-reloads with `DEBUG=True`
   - Test with: `curl http://localhost:8000/health`

2. **Frontend Development:**
   - Hot reload enabled with `npm run dev`
   - Changes reflect immediately

3. **Testing Telegram Integration:**
   - Use @BotFather to create/test bot
   - Use Telegram Desktop for testing webhook

## Common Issues & Solutions

### Firebase Connection Error
- Verify service account JSON path
- Check Firebase credentials file validity
- Ensure database URL is correct

### Telegram Webhook Not Working
- Verify HTTPS is enabled on webhook URL
- Check firewall/security rules
- Test with: `curl -X POST https://api.telegram.org/bot{TOKEN}/setWebhook`

### CORS Errors
- Ensure frontend URL is allowed in backend CORS config
- Check API base URL in frontend `.env`

## Next Steps

1. **Implement image upload** to Firebase Storage
2. **Add QR code generation** for receipts
3. **Implement payment verification** system
4. **Add driver rating system**
5. **Implement notification system** (Telegram notifications)
6. **Add analytics dashboard**
7. **Implement SMS/Email verification**
8. **Add admin panel** for receipt verification

## Contributing

1. Create a feature branch
2. Make changes
3. Test thoroughly
4. Submit pull request

## License

MIT License - See LICENSE file for details

## Support

For issues and questions:
- Email: support@minadayoroadways.com
- Telegram: @MinadayoSupport

---

**Version:** 1.0.0  
**Last Updated:** 2026-05-31
