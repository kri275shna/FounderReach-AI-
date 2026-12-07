# FounderReach AI — System Architecture & Repository Structure

## 1. Architectural Philosophy
FounderReach AI is designed as a **clean modular monolith backend (FastAPI)** paired with a **decoupled Next.js App Router frontend** and a **normalized PostgreSQL database**.

**Why this architecture:**
- **Aligned with developer strengths:** Leverages FastAPI, SQLAlchemy, PostgreSQL, JWT, Next.js, TypeScript, and clean REST boundaries without introducing unnecessary distributed complexity (no message brokers, microservices, or paid external SaaS dependencies).
- **Zero-paid-AI resilience:** AI features (resume parsing and email drafting) communicate through an abstract `AIProvider` interface that attempts local **Ollama** inference first and seamlessly falls back to a **deterministic rule-based engine** whenever Ollama is disabled, offline, or returns malformed output.
- **Strict honesty & safety boundaries:** Unreviewed resume parses are never persisted as verified user profiles; unverified founder emails are never labeled as verified; real outbound founder emails are hard-blocked at the API layer (only test-sends to the logged-in user's own email are permitted).

---

## 2. Repository Folder Structure

```text
founderreach-ai/
├── .env.example                    # Safe environment variable template
├── .gitignore                      # Excludes secrets, caches, builds, uploads
├── README.md                       # Project overview & quickstart (Phase 11)
├── deployment.md                   # Hosting guide for Vercel + Render + Postgres (Phase 11)
├── docs/
│   ├── architecture.md             # System architecture, data flows & folder structure
│   ├── database_schema.md          # ER diagram & normalized PostgreSQL specification
│   ├── schema.sql                  # Reference DDL matching Alembic migrations
│   ├── api_contracts.md            # REST API endpoint contracts & schemas
│   └── methodology.md              # Assignment Methodology Doc (Phase 11)
├── backend/
│   ├── alembic/                    # Alembic database migrations
│   │   ├── versions/
│   │   └── env.py
│   ├── alembic.ini
│   ├── requirements.txt            # FastAPI, SQLAlchemy, PyMuPDF, python-docx, Pytest, etc.
│   ├── app/
│   │   ├── main.py                 # FastAPI app factory, CORS, exception handlers
│   │   ├── core/
│   │   │   ├── config.py           # Pydantic BaseSettings
│   │   │   ├── security.py         # Password hashing (bcrypt) & JWT handling
│   │   │   └── deps.py             # DB session & current_user dependencies
│   │   ├── db/
│   │   │   ├── base.py             # DeclarativeBase & timestamp mixins
│   │   │   └── session.py          # Engine & SessionLocal
│   │   ├── models/                 # SQLAlchemy ORM models (11 tables)
│   │   ├── schemas/                # Pydantic v2 request/response schemas
│   │   ├── routers/                # API v1 route modules (auth, profiles, resumes, startups, founders, matches, emails, outreach, dashboard, settings)
│   │   ├── services/               # Business logic layer
│   │   │   ├── auth_service.py
│   │   │   ├── profile_service.py
│   │   │   ├── resume_service.py   # PyMuPDF / python-docx + Ollama/rule fallback
│   │   │   ├── startup_service.py
│   │   │   ├── founder_service.py
│   │   │   ├── matching_service.py # Weighted explainable scoring engine
│   │   │   ├── email_service.py    # Fact-grounded Ollama/template generator + safe test send
│   │   │   ├── outreach_service.py # CRM status state machine + activity timeline
│   │   │   └── analytics_service.py
│   │   └── data/
│   │       ├── curated_startups.json  # Sourced 50-100 Indian startups & founders
│   │       └── seed.py                # Idempotent deduplicating seed runner
│   └── tests/                      # Pytest unit & integration tests
│       ├── conftest.py
│       ├── test_auth.py
│       ├── test_profiles.py
│       ├── test_resumes.py
│       ├── test_startups_founders.py
│       ├── test_matching.py
│       ├── test_email_studio.py
│       └── test_outreach_dashboard.py
├── frontend/
│   ├── package.json
│   ├── next.config.ts
│   ├── tsconfig.json
│   ├── tailwind.config.ts
│   ├── src/
│   │   ├── app/
│   │   │   ├── (auth)/login/page.tsx
│   │   │   ├── (auth)/register/page.tsx
│   │   │   ├── onboarding/page.tsx
│   │   │   ├── profile/upload/page.tsx
│   │   │   ├── profile/edit/page.tsx
│   │   │   ├── dashboard/page.tsx
│   │   │   ├── discover/page.tsx
│   │   │   ├── founders/[id]/page.tsx
│   │   │   ├── emails/page.tsx
│   │   │   ├── outreach/page.tsx
│   │   │   └── settings/page.tsx
│   │   ├── components/
│   │   │   ├── ui/                 # shadcn/ui primitives
│   │   │   ├── layout/             # AppShell, Sidebar, Topbar, MobileNav
│   │   │   ├── profile/
│   │   │   ├── discovery/
│   │   │   ├── email-studio/
│   │   │   └── outreach/
│   │   ├── lib/
│   │   │   ├── api.ts              # Typed fetch client + JWT attachment
│   │   │   ├── auth.ts             # Session & token helpers
│   │   │   └── types.ts            # Shared TypeScript interfaces
│   │   └── hooks/
│   └── tests/e2e/                  # Playwright end-to-end specs
└── scripts/
    └── verify_seed_data.py         # Data-quality, deduplication & URL/MX validation utility
```

---

## 3. System Architecture Diagram

```mermaid
flowchart LR
    subgraph Client["Frontend (Next.js App Router + TypeScript + Tailwind + shadcn/ui)"]
        UI_Auth["Auth & Onboarding"]
        UI_Profile["Resume Upload & Profile Editor"]
        UI_Discover["Startup Discovery & Founder Profile"]
        UI_Email["Email Studio"]
        UI_CRM["Outreach Tracker & Dashboard"]
    end

    subgraph API["Backend API (FastAPI + Pydantic + JWT)"]
        R_Auth["Auth & Profile Routers"]
        R_Resume["Resume Extraction Router"]
        R_Catalog["Startup & Founder Routers"]
        R_Match["Matching Engine Router"]
        R_Email["Email Studio Router"]
        R_CRM["Outreach & Analytics Routers"]
    end

    subgraph Services["Domain Services"]
        S_Parser["PyMuPDF / python-docx Parser"]
        S_AI["AI Abstraction Layer"]
        S_Matcher["Weighted Scoring Engine"]
        S_CRM["Outreach State & Activity Logger"]
        S_Mailer["SMTP Test-Send Guard (Self-Only)"]
    end

    subgraph Runtime["Local / Data Layer"]
        Ollama["Local Ollama (Optional)"]
        Fallback["Deterministic Rule & Template Fallback"]
        DB[("PostgreSQL (11 Normalized Tables)")]
        Seed["Curated Indian Startups Dataset (50-100)"]
    end

    Client -->|"HTTPS / JSON + Bearer JWT"| API
    R_Auth --> DB
    R_Resume --> S_Parser --> S_AI
    S_AI -->|"If enabled & healthy"| Ollama
    S_AI -->|"If unavailable / invalid JSON"| Fallback
    R_Catalog --> DB
    Seed -->|"Idempotent Seed + Deduplication"| DB
    R_Match --> S_Matcher --> DB
    R_Email --> S_AI
    R_Email --> S_Mailer
    R_Email --> DB
    R_CRM --> S_CRM --> DB
```

---

## 4. End-to-End Data Flows

### 4.1 Resume Extraction & Profile Approval Flow
1. User uploads `.pdf` or `.docx` (max 5 MB) to `POST /api/v1/resumes/extract`.
2. `resume_service` validates file magic bytes, file size, and non-empty text via `PyMuPDF` or `python-docx`.
3. `AIProvider` attempts structured JSON extraction via Ollama; on failure/disabled state, runs deterministic regex + section header + skill taxonomy extraction.
4. Backend validates output with Pydantic, deduplicates skills, flags missing sections, and returns **draft extracted JSON** (`approved: false`) without overwriting the user's saved profile.
5. User reviews, edits, adds preferred roles/industries/locations, and submits `PUT /api/v1/profile/approve`. Only then are `user_profiles`, `profile_skills`, and `profile_projects` committed with `is_approved = true`.

### 4.2 Explainable Matching Flow
1. Triggered via `POST /api/v1/matches/recompute` or on-demand via `GET /api/v1/matches`.
2. `matching_service` loads the user's approved profile, skills, and projects alongside curated startups and founders.
3. For each startup/founder pair, it computes 6 normalized sub-scores (0.0–1.0):
   - **Skills (35%)**: Exact & normalized intersection against `startups.tech_tags` (missing user skills list stays explicit).
   - **Role (25%)**: Alignment between `user_profiles.preferred_roles` and `startups.target_roles` / founder hiring context.
   - **Industry (15%)**: Alignment between `preferred_industries` and `startups.industry`.
   - **Location (10%)**: Alignment between `preferred_locations` (including `Remote`) and `startups.location`.
   - **Company Compatibility (10%)**: Alignment with company stage, product domain, and project overlap.
   - **Interests (5%)**: Keyword intersection between `user_profiles.interests` and startup/founder domains.
4. **Missing preference neutrality:** If a user leaves an optional preference blank (e.g., `preferred_locations = []`), that component defaults to a neutral `0.5` baseline rather than awarding a free `1.0` or unfairly punishing with `0.0`, and the explanation explicitly states which preferences were unspecified.
5. Results are persisted in `matches` with exact `component_scores`, `matching_skills`, `matching_projects`, `missing_skills`, and plain-English `explanation`.

### 4.3 Fact-Grounded Email Generation & Safe Test-Send Flow
1. User opens Email Studio for a founder (`POST /api/v1/emails/generate`).
2. `email_service` builds a strict context dictionary containing *only* verified fields: user's approved name/education/skills/projects, founder's name/designation/bio, startup's name/product/verified description, and the computed match explanation.
3. Ollama generates subject, body, and `personalization_explanation` (or deterministic grounded template generates them when Ollama is unavailable).
4. Validator rejects unreplaced template brackets or missing fields and falls back cleanly if needed.
5. Draft is saved to `email_drafts`, creating or linking the unique `(user_id, founder_id)` `outreach` record (`status = Draft`) and logging an `activities` row.
6. **Test-Send Guardrail:** `POST /api/v1/emails/{draft_id}/test-send` ignores any external recipient input and delivers **strictly** to `current_user.email` (via SMTP if `SMTP_ENABLED=true`, or records a simulated safe test-send preview when `SMTP_ENABLED=false`), updating status to `Test Sent`.

---

## 5. Security & Ownership Boundaries
- **JWT Stateless Auth:** Every protected route resolves `current_user` from a signed JWT (`HS256`).
- **Row-Level Ownership:** Profiles, skills, projects, matches, email drafts, outreach records, and activities all store `user_id` and enforce `record.user_id == current_user.id` at the service/query layer (returning `404` or `403` on mismatch).
- **Catalog Immutability:** `startups`, `founders`, and `founder_sources` are shared read-only resources for regular users, seeded and validated via controlled seed scripts.
- **No Secret Leakage:** Config is loaded strictly via Pydantic settings from environment variables; logs never print tokens, passwords, or `.env` values.
