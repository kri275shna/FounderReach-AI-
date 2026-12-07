# FounderReach AI

**AI-Powered Indian Startup Discovery, Explainable Matching & Cold-Email Outreach CRM**

FounderReach AI helps candidates discover curated Indian startups, inspect source-verified founder profiles, understand *why* each company fits their background, generate concise cold-email drafts grounded strictly in verified facts, run safe self-only test sends, and manage outreach follow-ups from one CRM.

---

## Key Capabilities

- **CV Extraction & Human Review Gate:** Upload `.pdf` or `.docx` resumes (`PyMuPDF` / `python-docx`) into structured JSON validated by Pydantic. Extracted facts are never auto-saved as approved until you review and confirm them.
- **Zero Paid AI Keys:** Runs cleanly with optional local **Ollama** and automatically falls back to a deterministic rule-based parser and grounded template generator when Ollama is unavailable.
- **Curated Indian Startup Catalog:** 97 real Indian startups, 183 founders, and 184 verifiable source citations across Bengaluru, Mumbai, Gurugram, Noida, New Delhi, Hyderabad, Chennai, Kochi, and Coimbatore.
- **Honest Contact Verification:** Explicitly distinguishes `publicly_listed`, `independently_verified`, `unverified_candidate`, and `unavailable` — never presenting guessed emails as verified.
- **Explainable Weighted Matching:** Configurable 6-dimension scorer (default: Skills 35%, Role 25%, Industry 15%, Location 10%, Company Compatibility 10%, Interests 5%) with neutral handling for unspecified preferences, matched projects, and missing-skill gaps.
- **AI Email Studio (Safe Mode):** Draft, edit, regenerate, copy, approve, and test-send strictly to your own account email. Outbound emails to real founders are blocked.
- **Outreach CRM & Live Dashboard:** Tracks `Draft`, `Approved`, `Test Sent`, `Replied`, `Follow-up`, and `Closed`, prevents duplicate `(user, founder)` records, logs an activity timeline, and computes dashboard analytics live from SQL records.

---

## Tech Stack

- **Frontend:** Next.js 15 (App Router), React 19, TypeScript, Tailwind CSS, Lucide Icons
- **Backend:** Python 3.11, FastAPI, SQLAlchemy 2.0, Alembic, Pydantic v2, JWT (`python-jose` + `bcrypt`)
- **Database:** PostgreSQL (`psycopg` v3; isolated SQLite supported for local/CI testing)
- **Document Parsing & AI:** `PyMuPDF`, `python-docx`, local Ollama (optional) + deterministic fallback
- **Testing:** Pytest (26 backend tests) + Playwright (full Chromium E2E journey)

---

## Documentation

- [System Architecture & Folder Structure](docs/architecture.md)
- [Database ER Diagram & PostgreSQL Schema](docs/database_schema.md) ([schema.sql](docs/schema.sql))
- [REST API Contracts](docs/api_contracts.md)
- [Methodology Document](docs/methodology.md)
- [Deployment Guide](deployment.md)

---

## Local Setup

### 1. Clone & Configure Environment
```bash
git clone <YOUR_GITHUB_REPO_URL>
cd Project
cp .env.example backend/.env
```
Edit `backend/.env` with your PostgreSQL `DATABASE_URL` and a freshly generated `JWT_SECRET_KEY`:
```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

### 2. Backend Setup (FastAPI + Alembic + Seed)
```bash
cd backend
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
python -m app.data.seed
uvicorn app.main:app --reload --port 8000
```
Interactive OpenAPI documentation is available at `http://localhost:8000/docs`.

*(Quick local evaluation without PostgreSQL: set `DATABASE_URL=sqlite:///./local.db` in `backend/.env` and run `python -m app.data.bootstrap_e2e` before starting `uvicorn`.)*

### 3. Frontend Setup (Next.js)
```bash
cd frontend
npm install
# Optional: create frontend/.env.local with NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1
npm run dev
```
Open `http://localhost:3000`.

### 4. Sample Demo Account Flow
No pre-seeded personal credentials are stored in the repository. To test immediately:
1. Open `http://localhost:3000/register` and create a demo account (e.g., `demo@example.com` / `DemoPass123!`).
2. Upload [frontend/tests/fixtures/sample_cv.pdf](frontend/tests/fixtures/sample_cv.pdf) on the **Onboarding** page (or fill skills manually).
3. Review extracted details, add preferred role (`Backend Engineer`), industry (`DevTools, AI`), and location (`Bengaluru`), then click **Save & Approve Profile**.
4. Click **Find Ranked Startups** to explore scored matches, open any founder profile, generate an email, and run a safe **Send Test to Self**.

---

## Running Tests

### Backend Unit & Integration Tests (Pytest)
```bash
cd backend
pytest
```

### End-to-End Browser Test (Playwright)
```bash
python scripts/run_e2e.py
```
`scripts/run_e2e.py` boots a freshly seeded FastAPI server and Next.js production server, executes the full registration-to-CRM Playwright test across desktop and mobile (`375x812`) viewports, and cleans up temporary test artifacts.
