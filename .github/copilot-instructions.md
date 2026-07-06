<!-- Use this file to provide workspace-specific custom instructions to Copilot. For more details, visit https://code.visualstudio.com/docs/copilot/copilot-customization#_use-a-githubcopilotinstructionsmd-file -->

## Minadayo Roadways - Development Guidelines

### Project Overview
Telegram mini app for booking shared taxi rides with digital payment receipts.

- **Backend:** Python FastAPI with Firebase
- **Frontend:** React + Vite mini app  
- **Database:** Firebase Realtime Database
- **Bot Framework:** python-telegram-bot

### Key Features Implemented
1. **Ride Management** - Create, search, join rides
2. **Ride Matching** - Algorithm to match riders by destination/time
3. **User Profiles** - Track ride history and ratings
4. **Payment Receipts** - Submit, verify, generate digital receipts
5. **Telegram Integration** - Bot commands and webhook

### Architecture
```
Backend (FastAPI) ↔ Frontend (React)
        ↓              ↓
   Firebase DB    Telegram API
```

### File Structure Guidelines
- `/backend/app/routes/` - API endpoints (keep separate by domain)
- `/backend/app/services/` - Business logic (service layer)
- `/backend/app/models.py` - Pydantic schemas
- `/frontend/src/components/` - React components (one per file)
- `/frontend/src/styles/` - Component-specific CSS

### Development Priorities
1. Firebase database schema validation
2. Ride matching algorithm refinement
3. Receipt verification workflow
4. Image upload and storage
5. Error handling and validation

### Important Notes
- All async operations use `async/await`
- Firebase integration requires valid credentials
- Telegram webhook must be HTTPS in production
- React components use hooks, no class components
- CSS is component-scoped to prevent conflicts

### Testing Checklist
- [ ] Register new user
- [ ] Create ride
- [ ] Search and find rides
- [ ] Join existing ride
- [ ] Submit payment receipt
- [ ] Verify receipt
- [ ] View digital receipt
- [ ] Check My Rides history

### Environment Setup
- Requires `.env` in backend root
- Requires `.env` in frontend root  
- Firebase credentials JSON needed
- Telegram bot token from @BotFather

### Common Commands

**Backend:**
```bash
cd backend
pip install -r requirements.txt
python main.py
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

### Key Dependencies
- FastAPI - API framework
- Firebase Admin SDK - Database
- python-telegram-bot - Bot integration
- React 18 - UI framework
- Vite - Build tool
