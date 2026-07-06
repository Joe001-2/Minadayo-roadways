# Deployment Guide

## Prerequisites
- Docker & Docker Compose (optional, for containerized deployment)
- Git for version control
- Platform accounts: Heroku/Railway/Vercel/Netlify

## Local Development

See `QUICKSTART.md` for local setup.

## Containerized Deployment (Docker)

### Build and run locally with Docker

```bash
# Build containers
docker-compose build

# Run containers
docker-compose up

# Backend: http://localhost:8000
# Frontend: http://localhost:3000
```

### Production Docker Setup

1. **Set environment variables:**
   ```bash
   export TELEGRAM_BOT_TOKEN=your_token
   export FIREBASE_DATABASE_URL=your_db_url
   ```

2. **Build images:**
   ```bash
   docker build -f backend/Dockerfile -t minadayo-backend:latest .
   docker build -f frontend/Dockerfile -t minadayo-frontend:latest .
   ```

3. **Run containers:**
   ```bash
   docker run -d -p 8000:8000 -e TELEGRAM_BOT_TOKEN=$TELEGRAM_BOT_TOKEN minadayo-backend:latest
   docker run -d -p 3000:3000 minadayo-frontend:latest
   ```

## Backend Deployment

### Option 1: Heroku

```bash
# Login to Heroku
heroku login

# Create app
heroku create minadayo-backend

# Add buildpack for Python
heroku buildpacks:add heroku/python

# Set environment variables
heroku config:set TELEGRAM_BOT_TOKEN=your_token
heroku config:set FIREBASE_DATABASE_URL=your_db_url
heroku config:set FIREBASE_CREDENTIALS_PATH=firebase-credentials.json

# Push Firebase credentials (create config var with JSON content)
heroku config:set FIREBASE_CREDENTIALS="$(cat backend/firebase-credentials.json)"

# Deploy
git push heroku main
```

### Option 2: Railway

```bash
# Deploy with Railway CLI
railway login
railway init
railway link
railway up

# Set environment variables in dashboard
```

### Option 3: AWS Lambda + API Gateway

1. Install Zappa:
   ```bash
   pip install zappa
   zappa init
   ```

2. Deploy:
   ```bash
   zappa deploy production
   ```

## Frontend Deployment

### Option 1: Vercel

```bash
# Install Vercel CLI
npm install -g vercel

# Deploy
cd frontend
vercel

# Set environment variable
vercel env add REACT_APP_API_URL
```

### Option 2: Netlify

```bash
# Install Netlify CLI
npm install -g netlify-cli

# Build and deploy
cd frontend
netlify deploy --prod --dir dist
```

### Option 3: GitHub Pages

```bash
# Configure in package.json
"homepage": "https://yourusername.github.io/minadayo-roadways"

# Build and deploy
npm run build
npm run deploy
```

## Telegram Webhook Setup

### For Production

1. **Get your domain/IP:**
   - Must be HTTPS
   - Must be accessible from internet

2. **Set webhook:**
   ```bash
   curl -X POST https://api.telegram.org/bot{TOKEN}/setWebhook \
     -H "Content-Type: application/json" \
     -d '{
       "url": "https://yourdomain.com/api/v1/telegram/webhook",
       "max_connections": 100,
       "allowed_updates": ["message", "callback_query", "inline_query"]
     }'
   ```

3. **Verify webhook:**
   ```bash
   curl https://api.telegram.org/bot{TOKEN}/getWebhookInfo
   ```

## Environment Setup for Production

### Backend (.env)
```
TELEGRAM_BOT_TOKEN=your_production_token
TELEGRAM_WEBHOOK_URL=https://yourdomain.com/api/v1/telegram/webhook
FIREBASE_DATABASE_URL=https://your-project.firebaseio.com
FIREBASE_CREDENTIALS_PATH=/app/firebase-credentials.json
API_HOST=0.0.0.0
API_PORT=8000
DEBUG=False
```

### Frontend (.env)
```
REACT_APP_API_URL=https://yourdomain.com/api/v1
REACT_APP_ENV=production
```

## Database Optimization

### Firebase Realtime Database Rules

```json
{
  "rules": {
    "users": {
      "$uid": {
        ".read": "$uid === auth.uid",
        ".write": "$uid === auth.uid",
        ".validate": "newData.hasChildren(['telegram_id', 'first_name'])"
      }
    },
    "rides": {
      "$ride_id": {
        ".read": true,
        ".write": "root.child('users').child(auth.uid).exists()",
        ".validate": "newData.hasChildren(['creator_telegram_id', 'destination', 'departure_time'])"
      }
    },
    "receipts": {
      "$receipt_id": {
        ".read": "root.child('users').child(auth.uid).exists()",
        ".write": "newData.child('user_telegram_id').val() === auth.uid",
        ".validate": "newData.hasChildren(['ride_id', 'user_telegram_id', 'amount'])"
      }
    }
  }
}
```

## Monitoring & Logging

### Backend Logging
```python
# Add to main.py
import logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Log important events
logger.info(f"User {user_id} created ride {ride_id}")
logger.error(f"Firebase error: {error}")
```

### Frontend Error Tracking (Optional)
```javascript
// Add Sentry for error tracking
import * as Sentry from "@sentry/react";

Sentry.init({
  dsn: process.env.REACT_APP_SENTRY_DSN,
  environment: process.env.REACT_APP_ENV,
});
```

## Performance Optimization

### Backend
- Enable CORS caching headers
- Implement database indexes in Firebase
- Add rate limiting for API endpoints
- Cache ride search results

### Frontend
- Implement code splitting in Vite
- Optimize images
- Use React.memo for expensive components
- Implement service workers for offline support

## Security Checklist

- [ ] Enable HTTPS everywhere
- [ ] Set strong Firebase security rules
- [ ] Implement rate limiting on API
- [ ] Validate all user inputs
- [ ] Store secrets in environment variables (not in code)
- [ ] Enable CORS selectively
- [ ] Implement API authentication/authorization
- [ ] Use CSRF tokens for form submissions
- [ ] Keep dependencies updated
- [ ] Regular security audits

## Rollback Procedure

### Heroku
```bash
heroku releases
heroku rollback v123
```

### GitHub Actions (if using CI/CD)
```bash
git revert <commit-hash>
git push main
```

## Troubleshooting Deployment

### Backend won't connect to Firebase
- Verify credentials file is accessible
- Check Firebase rules aren't blocking access
- Ensure network allows outbound to Firebase

### Frontend API calls failing
- Check CORS settings on backend
- Verify API_URL environment variable
- Check network tab in browser dev tools

### Telegram webhook not receiving updates
- Verify HTTPS is working
- Check webhook URL is accessible
- Review Telegram webhook info for errors

---

**Happy deploying! 🚀**
