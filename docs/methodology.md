# Methodology Document — FounderReach AI

> Structured using the exact assignment evaluation sections to explain product judgment, data sourcing, founder-email verification, matching economics, and engineering trade-offs.

---

## 1. Approach
**Problem understood:** Job seekers and early-career builders targeting Indian startups struggle with three disconnected problems: (1) generic job portals miss high-signal startups where reaching founders directly works best; (2) automated cold-email tools frequently hallucinate company achievements or guess unverified emails; and (3) candidates manage CVs, research, drafts, and follow-ups across fragmented spreadsheets.

**What was built:** FounderReach AI is a complete end-to-end SaaS MVP implementing the full five-stage workflow:
1. **Add Your Background:** Upload a PDF/DOCX CV (or enter manually), inspect extracted JSON facts, edit, and explicitly approve.
2. **Find the Right People:** Compute deterministic, explainable 0–100 match scores across a self-sourced database of **97 Indian startups and 183 founders**.
3. **Profile View:** Inspect founder bios, company details, explicit email verification statuses, and clickable source evidence citations.
4. **Review & Send Emails:** Generate concise, fact-grounded cold emails with zero fabricated claims, edit/regenerate/approve drafts, and execute a safe self-only **Test Send**.
5. **Track Outreach:** Manage all 6 CRM statuses (`Draft`, `Approved`, `Test Sent`, `Replied`, `Follow-up`, `Closed`), notes, follow-up dates, activity timeline, and live database-backed Dashboard analytics.

**From brief to product:** Every design decision prioritized factual honesty, zero paid API dependencies, clean relational integrity, and verifiable end-to-end execution over superficial UI polish.

---

## 2. Data Sourcing
Instead of relying on opaque third-party lead brokers or scraping behind login walls, we built an independent, verifiable dataset ([curated_startups.json](backend/app/data/curated_startups.json)) containing **97 Indian startups**, **183 founders**, and **184 source citations**.

- **Selection criteria:** Indian-founded or India-headquartered technology startups across Bengaluru, Mumbai, Gurugram, Noida, New Delhi, Hyderabad, Chennai, Kochi, and Coimbatore where an engineer/builder would realistically want to work—spanning AI, DevTools, SaaS, Fintech, HealthTech, Logistics, DeepTech, Climate & EV, AgriTech, EdTech, and Consumer.
- **Permitted public sources used:**
  - Official startup websites and team/leadership pages
  - Public accelerator portfolios (e.g., Y Combinator public company directory)
  - Public corporate/founder biographies and registries
- **Quality & Deduplication controls:**
  - `sourcing_service.py` normalizes company names and canonical domains (`website_domain`), enforcing unique database constraints on `startups.normalized_name`, `startups.website_domain`, and `founders.(startup_id, normalized_name)`.
  - Every startup stores `source_url` and `verified_at`; every founder links to `founder_sources` with `source_type`, `source_url`, `evidence_note`, and `verified_at`.
  - [verify_seed_data.py](scripts/verify_seed_data.py) validates schema completeness, deduplication, and provenance before seeding.

---

## 3. Email-Finding Method (and Cost per 1,000 Founders)

### Verification Taxonomy
Every founder record stores one of four explicit states (`email_verification_status`):
1. **`publicly_listed`**: Direct email explicitly published on an official company website, blog, or public directory (e.g., `pranay@signoz.io`, `ankit@signoz.io`).
2. **`independently_verified`**: Email confirmed through public corporate/registry or technical commit records alongside valid domain MX records (e.g., `rajoshi@hasura.io`).
3. **`unverified_candidate`**: Corporate domain pattern (`first@domain.com`) inferred only when MX records exist and catch-all caveats apply—never displayed as verified.
4. **`unavailable`**: No public email was found; stored honestly as `null` rather than guessing.

In our 183-founder sample, we strictly kept `public_email = null` (`unavailable`) whenever a direct founder address was not publicly verified, ensuring zero false confidence.

### Finding & Checking Workflow at Scale (1,000 Founders)
To scale cleanly from ~183 founders to **1,000 founders**:
1. **Public Collection (Free):** Query official `/team`, `/about`, `/security.txt`, GitHub public commit metadata (`@domain.com`), press kits, and YC/accelerator public profiles while respecting `robots.txt` and rate limits.
2. **Domain & MX Check (Free):** Automated `dnspython` MX lookups (`scripts/verify_seed_data.py --check-mx`) confirm whether the domain accepts mail and identify provider (Google Workspace, Microsoft 365, Zoho).
3. **Pattern Generation + Safe SMTP Handshake Check:** For founders without public emails, generate top 2 corporate patterns (`first@`, `first.last@`), detect catch-all domains (approx. 25–35% of startup domains accept any recipient, making SMTP `RCPT TO` inconclusive), and verify non-catch-all mailboxes via low-volume SMTP probes or bulk verification APIs.
4. **Human QA:** Spot-check ambiguous or catch-all records and refresh `last_verified_at` quarterly.

### Cost Estimate per 1,000 Founders
| Item | DIY / Frugal Approach | Outsourced / Production Scale |
| :--- | :--- | :--- |
| Public research & provenance tagging | $0 (15–25 hrs manual curation) | $150–$300 (part-time research analyst) |
| DNS / MX validation (`dnspython`) | $0 (open-source script) | $0 |
| Bulk SMTP / bounce verification (1,000 checks) | $0–$10 (self-throttled probes) | $10–$25 (bulk verifier like MillionVerifier/ZeroBounce) |
| **Total per 1,000 founders** | **$0–$10 + ~20 hrs** | **~$160–$325** |

---

## 4. Matching and Personalisation

### Explainable Weighted Matching (`matching_service.py`)
Each `(user, founder)` pair is scored deterministically from 0 to 100 across 6 configurable dimensions:
- **Skills (35%):** Normalized skill overlap (e.g., `Postgres` → `PostgreSQL`) across both `profile_skills` and `profile_projects.tech_stack` vs. `startups.tech_tags`, returning explicit `matching_skills` and `missing_skills`.
- **Role (25%):** Token similarity between `preferred_roles` and `startups.target_roles`.
- **Industry (15%):** Direct, related, or adjacent tech domain match against `startups.industry`.
- **Location (10%):** City match, `Remote`/`India` flexibility, or partial match against `startups.location`.
- **Company Compatibility (10%):** Project-to-startup stack/domain overlap (`matching_projects`) plus experience and startup stage affinity.
- **Interests (5%):** Overlap between user interests and startup/founder descriptions.

**Missing preference neutrality:** If a user leaves optional preferences empty (`preferred_roles`, `preferred_industries`, `preferred_locations`, `interests`), those dimensions receive a neutral `50.0` baseline rather than silently awarding `100.0` or unfairly penalizing with `0.0`.

### Grounded Email Personalisation (`email_service.py`)
- Generation accepts **only** approved user profile facts (`is_approved = true`), verified startup/founder records, and the match explanation.
- Post-generation validation rejects unreplaced placeholders (`[Company]`, `{{Name}}`), excessive length, or empty content.
- **Test-send safety:** `POST /api/v1/emails/{id}/test-send` ignores external addresses and routes strictly to `current_user.email` (or safe dry-run preview when `SMTP_ENABLED=false`).

---

## 5. Tools and AI Used
- **Zero paid AI APIs:** No OpenAI, Anthropic, or paid enrichment keys are used anywhere.
- **Local Open-Source LLM (Optional):** `ai_client.py` integrates with local **Ollama** (`llama3.2` via `/api/generate` JSON mode) when `OLLAMA_ENABLED=true`.
- **Deterministic Fallbacks:** When Ollama is disabled, offline, or returns malformed JSON, `resume_service.py` runs a deterministic section-header + skill-taxonomy + regex parser, and `email_service.py` runs concise/technical grounded templates.
- **Document & QA Tools:** `PyMuPDF` (`fitz`), `python-docx`, `Pytest`, and `Playwright` (Chromium).

---

## 6. Tech Stack and Architecture
- **Backend:** FastAPI + SQLAlchemy 2.0 + Alembic + Pydantic v2 + PostgreSQL (11 normalized tables: `users`, `user_profiles`, `profile_skills`, `profile_projects`, `startups`, `founders`, `founder_sources`, `matches`, `email_drafts`, `outreach`, `activities`).
- **Frontend:** Next.js 15 App Router + TypeScript + Tailwind CSS + Lucide Icons across 11 functional screens.
- **Why chosen:** Aligns directly with the developer's strengths (Python/FastAPI, PostgreSQL, JWT, React/Next.js/TypeScript), keeps deployment simple (single backend service + static/SSR frontend + Postgres), and enforces strict ownership & validation boundaries.

---

## 7. Costs
- **MVP Build & Hosting Cost:** **$0/month** using free tiers (Vercel Hobby frontend, Render free/starter backend, Neon/Supabase free PostgreSQL, deterministic/local Ollama AI, no paid APIs).
- **At Scale (1,000+ founders, 5,000 MAU):** ~$45–$90/month infrastructure (managed Postgres ~$15–$25, backend compute ~$20–$35, frontend ~$0–$20) + optional ~$20/1,000 contacts for periodic SMTP re-verification.

---

## 8. Limitations and Trade-offs
1. **Sparse public founder emails:** Because we refuse to guess unverified emails, most founders in the curated catalog show `Email Unavailable` until verified via public channels or user-supplied contact research.
2. **Deterministic CV parsing nuances:** Non-standard two-column PDF layouts can occasionally drop section boundaries—mitigated by our mandatory human review/edit step before profile approval.
3. **No live Gmail/Outlook sending:** Intentionally out of scope during the assignment for safety; users can copy approved drafts or run self-only test sends.
4. **Static seed refresh:** Catalog updates currently run via curated JSON + idempotent `seed.py` rather than live automated crawlers (to respect site terms and avoid noisy unverified records).

---

## 9. Beyond the Product (Roadmap)
1. **Gmail/Outlook Draft-Only OAuth Integration:** Push approved drafts straight to the user's Gmail `Drafts` folder (keeping human-in-the-loop before send).
2. **Fresh Signal Triggers:** Track permitted public RSS/press signals (e.g., new Seed/Series A announcements or open GitHub issues) to suggest timely "why now" hooks in Email Studio.
3. **Automated Catch-All Confidence Scoring:** Combine DNS provider detection + public GitHub commit verification to surface confidence percentages transparently.
4. **Collaborative Interview & Referral Notes:** Allow mentors/peers to review cold-email drafts before approval.
