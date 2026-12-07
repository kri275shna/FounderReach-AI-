# FounderReach AI — Database Design & ER Diagram

## 1. Design Decisions
- **UUID Primary Keys:** All 11 tables use `UUID` primary keys to prevent sequential ID enumeration on public-facing API URLs while keeping foreign keys compact and indexable.
- **Exact 11-Table Normalized Schema:** Matches the system specification without table bloat. User-configurable matching weights live in `user_profiles.matching_weights`, and saved-founder bookmarking lives on `matches.is_saved` / `matches.saved_at` (upserted on demand).
- **Deduplication Constraints:**
  - `startups`: unique `normalized_name` and unique `website_domain` prevent duplicate companies from multiple directories.
  - `founders`: unique `(startup_id, normalized_name)` prevents duplicate founder entries per startup.
  - `profile_skills`: unique `(profile_id, normalized_name)` eliminates duplicate skills (e.g., `Postgres` vs `PostgreSQL`).
  - `outreach` & `matches`: unique `(user_id, founder_id)` guarantees one canonical CRM thread and match record per user–founder pair.
- **Evidence & Honest Verification:** Every startup carries `source_url` and `verified_at`; every founder carries `email_verification_status` (`publicly_listed`, `independently_verified`, `unverified_candidate`, `unavailable`), `email_source`, `last_verified_at`, and 1-to-many `founder_sources` citations.

---

## 2. Entity-Relationship Diagram

```mermaid
erDiagram
    users ||--o| user_profiles : "owns"
    user_profiles ||--o{ profile_skills : "has"
    user_profiles ||--o{ profile_projects : "has"

    startups ||--o{ founders : "founded_by"
    founders ||--o{ founder_sources : "evidenced_by"

    users ||--o{ matches : "receives"
    startups ||--o{ matches : "scored_in"
    founders ||--o{ matches : "matched_in"

    users ||--o{ email_drafts : "authors"
    founders ||--o{ email_drafts : "addressed_to"
    matches ||--o{ email_drafts : "informs"

    users ||--o{ outreach : "tracks"
    founders ||--o{ outreach : "contacted_in"
    email_drafts ||--o{ outreach : "latest_draft"

    outreach ||--o{ activities : "logs"
    users ||--o{ activities : "performs"
    founders ||--o{ activities : "relates_to"

    users {
        uuid id PK
        string email UK
        string password_hash
        string full_name
        boolean is_active
        timestamptz created_at
        timestamptz updated_at
    }

    user_profiles {
        uuid id PK
        uuid user_id UK,FK
        string headline
        text summary
        jsonb education
        jsonb experience
        jsonb interests
        jsonb preferred_roles
        jsonb preferred_industries
        jsonb preferred_locations
        jsonb matching_weights
        boolean is_approved
        timestamptz approved_at
        timestamptz created_at
        timestamptz updated_at
    }

    profile_skills {
        uuid id PK
        uuid profile_id FK
        string name
        string normalized_name
        string proficiency
        timestamptz created_at
        timestamptz updated_at
    }

    profile_projects {
        uuid id PK
        uuid profile_id FK
        string title
        text description
        jsonb tech_stack
        string url
        timestamptz created_at
        timestamptz updated_at
    }

    startups {
        uuid id PK
        string name
        string normalized_name UK
        string website
        string website_domain UK
        text description
        string industry
        string location
        text product_info
        string stage
        jsonb tech_tags
        jsonb target_roles
        string source_url
        timestamptz verified_at
        timestamptz created_at
        timestamptz updated_at
    }

    founders {
        uuid id PK
        uuid startup_id FK
        string name
        string normalized_name
        string designation
        text bio
        string public_profile_url
        string public_email
        string email_source
        enum email_verification_status
        timestamptz last_verified_at
        timestamptz created_at
        timestamptz updated_at
    }

    founder_sources {
        uuid id PK
        uuid founder_id FK
        string source_type
        string source_url
        text evidence_note
        timestamptz verified_at
        timestamptz created_at
        timestamptz updated_at
    }

    matches {
        uuid id PK
        uuid user_id FK
        uuid startup_id FK
        uuid founder_id FK
        numeric overall_score
        jsonb component_scores
        jsonb matching_skills
        jsonb matching_projects
        jsonb missing_skills
        string matching_role
        text explanation
        boolean is_saved
        timestamptz saved_at
        timestamptz created_at
        timestamptz updated_at
    }

    email_drafts {
        uuid id PK
        uuid user_id FK
        uuid founder_id FK
        uuid match_id FK
        string subject
        text body
        text personalization_explanation
        string generation_mode
        string status
        timestamptz test_sent_at
        timestamptz created_at
        timestamptz updated_at
    }

    outreach {
        uuid id PK
        uuid user_id FK
        uuid founder_id FK
        uuid latest_draft_id FK
        enum status
        text notes
        date follow_up_date
        timestamptz last_action_at
        timestamptz created_at
        timestamptz updated_at
    }

    activities {
        uuid id PK
        uuid user_id FK
        uuid outreach_id FK
        uuid founder_id FK
        string action_type
        text summary
        jsonb metadata_json
        timestamptz created_at
        timestamptz updated_at
    }
```

---

## 3. Table-by-Table Constraints & Indexing Strategy

| Table | Primary Key | Unique Constraints | Key Indexes | Cascade / Ownership |
| :--- | :--- | :--- | :--- | :--- |
| `users` | `id` | `email` | `ix_users_email` | Root owner |
| `user_profiles` | `id` | `user_id` | `ix_user_profiles_user_id` | `CASCADE` on `users.id` |
| `profile_skills` | `id` | `(profile_id, normalized_name)` | `ix_profile_skills_profile_id`, `ix_profile_skills_norm` | `CASCADE` on `user_profiles.id` |
| `profile_projects` | `id` | — | `ix_profile_projects_profile_id` | `CASCADE` on `user_profiles.id` |
| `startups` | `id` | `normalized_name`, `website_domain` | `ix_startups_industry`, `ix_startups_location`, `ix_startups_stage` | Shared catalog |
| `founders` | `id` | `(startup_id, normalized_name)` | `ix_founders_startup_id`, `ix_founders_email_status` | `CASCADE` on `startups.id` |
| `founder_sources` | `id` | `(founder_id, source_url)` | `ix_founder_sources_founder_id` | `CASCADE` on `founders.id` |
| `matches` | `id` | `(user_id, founder_id)` | `ix_matches_user_score`, `ix_matches_user_saved` | `CASCADE` on `users.id` & `founders.id` |
| `email_drafts` | `id` | — | `ix_email_drafts_user_founder`, `ix_email_drafts_status` | `CASCADE` on `users.id` & `founders.id` |
| `outreach` | `id` | `(user_id, founder_id)` | `ix_outreach_user_status`, `ix_outreach_follow_up` | `CASCADE` on `users.id` & `founders.id` |
| `activities` | `id` | — | `ix_activities_outreach_created`, `ix_activities_user_created` | `CASCADE` on `outreach.id` |

See [schema.sql](file:///c:/Users/SS/Desktop/Project/docs/schema.sql) for the exact PostgreSQL DDL.
