# DRAINOVA AI – Production Deployment Guide

## 1. Backend Deployment (Render)
1. Create a new **Web Service** on Render pointing to this repository.
2. **Root Directory**: `backend`
3. **Build Command**: `pip install -r requirements.txt`
4. **Start Command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
5. Set environment variables from `.env.example` (especially `DRAINGUARD_JWT_SECRET`, `OPENWEATHER_API_KEY`, `GEMINI_API_KEY`).

## 2. PostgreSQL Configuration (Optional)
- SQLite (`drainguard.db`) works out-of-the-box for single-instance academic/demo deployments.
- For multi-worker production, provision a Render PostgreSQL database and update `SQLALCHEMY_DATABASE_URL` in `backend/app/database.py` to use `DATABASE_URL` (`psycopg2-binary`).

## 3. Frontend Deployment (Vercel)
1. Import the repository on Vercel.
2. **Root Directory**: `frontend`
3. **Build Command**: `npm run build`
4. **Output Directory**: `dist`
5. **Environment Variable**: Set `VITE_API_BASE=https://<your-render-backend>.onrender.com`

## 4. CORS & Production WebSockets (`wss://`)
- `OverviewDashboard.jsx` automatically converts `https://` in `VITE_API_BASE` to `wss://` for `/api/ws/telemetry`.
- Ensure your Render service allows WebSocket upgrades (enabled by default on Render).

## 5. Troubleshooting
- **401 Unauthorized on WebSocket**: Ensure the user is signed in and `dg_token` is present in `localStorage`.
- **Weather / Assistant in Demo Mode**: Verify `OPENWEATHER_API_KEY` or `GEMINI_API_KEY` is set in Render environment variables.
