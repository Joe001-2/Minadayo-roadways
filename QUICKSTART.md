# Quick Start Guide

Get the Minadayo Roadways taxi app running in 5 minutes!

## Prerequisites
- Python 3.8+
- Node.js 16+  
- Firebase account
- Telegram bot (from @BotFather)

## Step-by-Step Setup

### 1. Backend Setup (5 min)

```bash
# Navigate to backend
cd backend

# Install Python dependencies
pip install -r requirements.txt

# Copy environment template
cp .env.example .env

# Edit .env with your credentials
# - Add Telegram bot token
# - Add Firebase URLs and credentials path
```

**Get your credentials:**
- **Telegram Token:** Chat with @BotFather → /newbot
- **Firebase URL:** Firebase Console → Realtime Database
- **Firebase JSON:** Firebase Console → Project Settings → Service Accounts

```bash
# Download Firebase credentials JSON to backend/firebase-credentials.json

# Run the server
python main.py
```

Server ready at `http://localhost:8000` ✅

### 2. Frontend Setup (5 min)

```bash
# Open new terminal, navigate to frontend
cd frontend

# Install Node dependencies
npm install

# Start dev server
npm run dev
```

App ready at `http://localhost:5173` ✅

## Testing the App

### 1. Test Backend API
```bash
# Health check
curl http://localhost:8000/health

# Should return:
# {"status":"healthy","service":"minadayo-api"}
```

### 2. Test Telegram Bot
1. Search for your bot on Telegram
2. Click `/start`
3. Tap "Open Booking App" button
4. Mini app loads!

### 3. Test Core Features

**Create a ride:**
1. Click "✏️ Create Ride"
2. Fill in origin/destination/time
3. Submit

**Search rides:**
1. Click "🔍 Find Rides"
2. Enter destination and time
3. View available rides

**Submit receipt:**
1. Join a ride
2. Click "Join & Submit Payment"
3. Upload receipt image
4. Get digital receipt

## Troubleshooting

### Backend won't start
```bash
# Check Python version
python --version  # Should be 3.8+

# Reinstall dependencies
pip install --upgrade -r requirements.txt

# Check port 8000 is free
# On Windows: netstat -ano | findstr :8000
```

### Firebase connection fails
```bash
# Verify credentials file exists
ls backend/firebase-credentials.json

# Check .env variables
cat backend/.env

# Verify JSON file is valid
python -c "import json; json.load(open('backend/firebase-credentials.json'))"
```

### Frontend won't load
```bash
# Clear cache
rm -rf frontend/node_modules package-lock.json

# Reinstall
npm install

# Check port 5173 is free
```

### Telegram webhook issues
```bash
# Test webhook setup (production only)
curl -X POST https://api.telegram.org/bot{YOUR_TOKEN}/setWebhook?url=https://yourdomain.com/api/v1/telegram/webhook
```

## File Locations Quick Reference

| What | Where |
|------|-------|
| Environment config | `backend/.env` |
| Firebase credentials | `backend/firebase-credentials.json` |
| API code | `backend/app/` |
| React components | `frontend/src/components/` |
| Styles | `frontend/src/styles/` |
| API client | `frontend/src/api/client.js` |

## Next Steps

1. **Test all features** with sample data
2. **Set up Firebase** properly with indexes
3. **Deploy to production**:
   - Backend: Heroku/Railway/AWS
   - Frontend: Vercel/Netlify
4. **Configure Telegram webhook** for production
5. **Add image upload** to Firebase Storage

## Need Help?

- Check `README.md` for full documentation
- Review `.github/copilot-instructions.md` for architecture
- Check `backend/.env.example` for configuration options

---

**Happy coding! 🚀**
