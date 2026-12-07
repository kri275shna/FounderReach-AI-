# Deployment Guide — FounderReach AI

This guide deploys FounderReach AI frugally on free/low-cost tiers:
- **PostgreSQL:** Neon (`neon.tech`) or Supabase (`supabase.com`) free tier
- **Backend (FastAPI):** Render Web Service (free / starter tier)
- **Frontend (Next.js):** Vercel (Hobby free tier)

---

## 1. Provision Managed PostgreSQL
1. Create a free PostgreSQL database in **Neon** or **Supabase**.
2. Copy the connection string and convert the driver prefix for SQLAlchemy + `psycopg` v3:
   ```text
   postgresql+psycopg://USER:PASSWORD@HOST:5432/DB_NAME?sslmode=require
   ```

---

## 2. Deploy Backend to Render
1. Create a new **Web Service** on Render connected to your GitHub repository.
2. Configure service settings:
   - **Root Directory:** `backend`
   - **Runtime:** Python 3.11
   - **Build Command:**
     ```bash
     pip install -r requirements.txt
     ```
   - **Start Command:**
     ```bash
     alembic upgrade head && python -m app.data.seed && uvicorn app.main:app --host 0.0.0.0 --port $PORT
     ```
3. Add **Environment Variables** in Render (never commit these to Git):
   - `APP_ENV=production`
   - `DEBUG=false`
   - `DATABASE_URL=<your-neon-or-supabase-psycopg-url>`
   - `JWT_SECRET_KEY=<random-32+-char-secret>`
   - `CORS_ORIGINS=https://<your-vercel-domain>.vercel.app`
   - `OLLAMA_ENABLED=false` (deterministic parser & template engine run with zero external API keys)
   - `SMTP_ENABLED=false` (or configure your own SMTP server for self-only test emails)
4. Verify `/api/v1/health` returns `{"status": "ok", "database": "ok"}`.

---

## 3. Deploy Frontend to Vercel
1. Import the repository into **Vercel**.
2. Set **Root Directory** to `frontend`.
3. Add **Environment Variable**:
   - `NEXT_PUBLIC_API_URL=https://<your-render-service>.onrender.com/api/v1`
4. Deploy. Vercel runs `npm run build` automatically.
5. Update `CORS_ORIGINS` on Render if your Vercel URL uses a custom domain.

---

## 4. Production Safety Checklist
- `APP_ENV=production` enforces that `JWT_SECRET_KEY` cannot be left as a placeholder.
- Real founder emails cannot be dispatched from `/api/v1/emails/{id}/test-send`; test-send is locked to `current_user.email`.
- Database seeding (`python -m app.data.seed`) is idempotent and safe to run on every deploy.
