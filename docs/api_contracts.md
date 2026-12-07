# FounderReach AI — REST API Contracts (`/api/v1`)

All endpoints return `application/json`. Protected endpoints require `Authorization: Bearer <access_token>`.

## Standard Error Envelope
```json
{
  "detail": "Human-readable error message",
  "code": "ERROR_CODE"
}
```
- `400 Bad Request`: Validation error, invalid file type/empty/corrupted resume, invalid status transition.
- `401 Unauthorized`: Missing, expired, or invalid JWT.
- `403 Forbidden`: Attempt to access/modify another user's resource, or external recipient blocked in test-send.
- `404 Not Found`: Missing resource (or non-owned user resource).
- `409 Conflict`: Duplicate registration email or duplicate outreach/skill violation.
- `422 Unprocessable Entity`: Pydantic schema validation error.

---

## 1. Health & System
| Method | Endpoint | Auth | Purpose |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/health` | Public | Returns DB connectivity and AI mode (`ollama` or `deterministic_fallback`) |

---

## 2. Authentication (`/api/v1/auth`)
| Method | Endpoint | Auth | Request Body | Response (`200`/`201`) |
| :--- | :--- | :--- | :--- | :--- |
| `POST` | `/auth/register` | Public | `{ "full_name", "email", "password" }` | `{ "user": {...}, "access_token", "token_type": "bearer" }` |
| `POST` | `/auth/login` | Public | `{ "email", "password" }` | `{ "user": {...}, "access_token", "token_type": "bearer" }` |
| `GET` | `/auth/me` | Bearer | — | `{ "id", "email", "full_name", "has_approved_profile" }` |

---

## 3. User Profile & Skills/Projects (`/api/v1/profile`)
| Method | Endpoint | Auth | Purpose |
| :--- | :--- | :--- | :--- |
| `GET` | `/profile` | Bearer | Get current user's profile, `skills[]`, `projects[]`, preferences, and `is_approved` status |
| `PUT` | `/profile` | Bearer | Create or update profile fields, preferences, skills, and projects; sets `is_approved=true` when `approve=true` |
| `PATCH` | `/profile/weights` | Bearer | Update configurable matching weights (validated to sum to 100) |

**`PUT /profile` Request Payload:**
```json
{
  "full_name": "Krishna Sharma",
  "headline": "Backend Engineer (Python / FastAPI / PostgreSQL)",
  "summary": "ECE graduate building REST APIs and data systems.",
  "education": [{ "institution": "MANIT Bhopal", "degree": "B.Tech ECE", "year": "2025" }],
  "experience": [{ "company": "Example Lab", "role": "Backend Intern", "duration": "3 months", "highlights": ["Built FastAPI services"] }],
  "interests": ["Developer Tools", "AI Infrastructure", "Fintech"],
  "preferred_roles": ["Backend Engineer", "Software Engineer"],
  "preferred_industries": ["SaaS", "Fintech", "DevTools"],
  "preferred_locations": ["Bengaluru", "Remote"],
  "skills": [{ "name": "Python", "proficiency": "Advanced" }],
  "projects": [{ "title": "AstralyTiQ", "description": "No-code analytics backend", "tech_stack": ["FastAPI", "PostgreSQL"], "url": "" }],
  "approve": true
}
```

---

## 4. Resume Upload & Extraction (`/api/v1/resumes`)
| Method | Endpoint | Auth | Purpose |
| :--- | :--- | :--- | :--- |
| `POST` | `/resumes/extract` | Bearer | Accepts `multipart/form-data` (`file`: `.pdf` or `.docx`, max 5 MB). Returns **unpersisted** structured JSON + `warnings[]` + `extraction_mode` (`ollama` \| `deterministic_fallback`) for user review |

**Response (`200 OK`):**
```json
{
  "extraction_mode": "deterministic_fallback",
  "warnings": ["Interests section not found in resume; please add manually if applicable."],
  "extracted": {
    "full_name": "Krishna Sharma",
    "headline": "",
    "summary": "",
    "education": [],
    "experience": [],
    "skills": ["Python", "FastAPI", "PostgreSQL"],
    "projects": [],
    "interests": []
  }
}
```

---

## 5. Startups & Founders Catalog (`/api/v1/startups`, `/api/v1/founders`)
| Method | Endpoint | Auth | Query Params / Purpose |
| :--- | :--- | :--- | :--- |
| `GET` | `/startups` | Bearer | `q`, `industry`, `location`, `stage`, `page` (default 1), `page_size` (default 20). Returns paginated startups + founder summaries |
| `GET` | `/startups/{startup_id}` | Bearer | Full startup details, `source_url`, `verified_at`, and founders list |
| `GET` | `/founders` | Bearer | `q`, `industry`, `location`, `email_status`, `saved_only`, `page`, `page_size` |
| `GET` | `/founders/{founder_id}` | Bearer | Full founder profile: bio, company details, `public_email`, `email_verification_status`, `founder_sources[]`, current user's match score/explanation, and outreach status |
| `POST` | `/founders/{founder_id}/save` | Bearer | Toggle or set `{ "is_saved": true }` on user's match record (upserts match if needed) |

---

## 6. Explainable Matching Engine (`/api/v1/matches`)
| Method | Endpoint | Auth | Purpose |
| :--- | :--- | :--- | :--- |
| `POST` | `/matches/recompute` | Bearer | Re-evaluates all curated startups/founders against user's approved profile & current weights; persists scores & explanations |
| `GET` | `/matches` | Bearer | Ranked list of matches (`q`, `industry`, `location`, `stage`, `min_score`, `saved_only`, `page`, `page_size`) |

**Match Item Schema:**
```json
{
  "id": "uuid",
  "startup_id": "uuid",
  "startup_name": "Example Startup",
  "startup_industry": "DevTools",
  "startup_location": "Bengaluru",
  "startup_stage": "Seed",
  "founder_id": "uuid",
  "founder_name": "Founder Name",
  "founder_designation": "Co-founder & CTO",
  "email_verification_status": "publicly_listed",
  "overall_score": 87.5,
  "component_scores": {
    "skills": 92.0,
    "role": 100.0,
    "industry": 100.0,
    "location": 100.0,
    "company": 70.0,
    "interests": 50.0
  },
  "matching_skills": ["Python", "FastAPI", "PostgreSQL"],
  "matching_projects": ["AstralyTiQ"],
  "missing_skills": ["Kubernetes"],
  "matching_role": "Backend Engineer",
  "explanation": "Strong alignment on Python, FastAPI, and PostgreSQL matching their backend engineering stack in Bengaluru.",
  "is_saved": false
}
```

---

## 7. AI Email Studio (`/api/v1/emails`)
| Method | Endpoint | Auth | Purpose |
| :--- | :--- | :--- | :--- |
| `POST` | `/emails/generate` | Bearer | Body: `{ "founder_id", "tone"?: "concise" \| "technical" }`. Generates & persists draft using approved user profile + verified founder/startup facts + match explanation |
| `GET` | `/emails` | Bearer | List user's drafts (`founder_id` optional filter, paginated) |
| `GET` | `/emails/{draft_id}` | Bearer | Fetch single owned draft |
| `PUT` | `/emails/{draft_id}` | Bearer | Edit `subject` and `body` |
| `POST` | `/emails/{draft_id}/regenerate` | Bearer | Regenerate draft with fresh variation while remaining strictly grounded |
| `POST` | `/emails/{draft_id}/approve` | Bearer | Mark draft `approved` and sync `outreach.status = Approved` + log activity |
| `POST` | `/emails/{draft_id}/test-send` | Bearer | **Safety Guarded:** Sends test copy strictly to `current_user.email` (SMTP if enabled, else dry-run recorded preview), marks draft & outreach `Test Sent`, logs activity |

---

## 8. Outreach CRM (`/api/v1/outreach`)
| Method | Endpoint | Auth | Purpose |
| :--- | :--- | :--- | :--- |
| `GET` | `/outreach` | Bearer | List user's outreach records (`q`, `status`, `due_only`, `page`, `page_size`) |
| `POST` | `/outreach` | Bearer | Create outreach record `{ "founder_id", "notes"?, "follow_up_date"? }` (`409 Conflict` if record already exists for `(user_id, founder_id)`) |
| `GET` | `/outreach/{outreach_id}` | Bearer | Full outreach detail including founder/startup info, email draft history, and chronological `activities[]` timeline |
| `PATCH` | `/outreach/{outreach_id}` | Bearer | Update `status` (`Draft` \| `Approved` \| `Test Sent` \| `Replied` \| `Follow-up` \| `Closed`), `notes`, or `follow_up_date`; appends `activities` log |

---

## 9. Dashboard Analytics (`/api/v1/dashboard`)
| Method | Endpoint | Auth | Purpose |
| :--- | :--- | :--- | :--- |
| `GET` | `/dashboard/summary` | Bearer | Real SQL-computed metrics: `total_startups`, `total_founders`, `recommended_matches`, `saved_founders`, `email_drafts`, `approved_emails`, `test_emails`, `replies_recorded`, `upcoming_follow_ups[]`, `recent_activities[]` |
