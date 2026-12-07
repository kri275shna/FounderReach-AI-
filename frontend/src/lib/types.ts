export type EmailVerificationStatus =
  | "publicly_listed"
  | "independently_verified"
  | "unverified_candidate"
  | "unavailable";

export type OutreachStatus =
  | "Draft"
  | "Approved"
  | "Test Sent"
  | "Replied"
  | "Follow-up"
  | "Closed";

export interface UserPublic {
  id: string;
  email: string;
  full_name: string;
  has_approved_profile: boolean;
}

export interface AuthResponse {
  user: UserPublic;
  access_token: string;
  token_type: string;
}

export interface EducationItem {
  institution: string;
  degree: string;
  year: string;
}

export interface ExperienceItem {
  company: string;
  role: string;
  duration: string;
  highlights: string[];
}

export interface ProfileSkill {
  id: string;
  name: string;
  normalized_name: string;
  proficiency?: string | null;
}

export interface ProfileProject {
  id: string;
  title: string;
  description: string;
  tech_stack: string[];
  url?: string | null;
}

export interface MatchingWeights {
  skills: number;
  role: number;
  industry: number;
  location: number;
  company: number;
  interests: number;
}

export interface UserProfile {
  id: string;
  user_id: string;
  full_name: string;
  email: string;
  headline?: string | null;
  summary?: string | null;
  education: EducationItem[];
  experience: ExperienceItem[];
  interests: string[];
  preferred_roles: string[];
  preferred_industries: string[];
  preferred_locations: string[];
  matching_weights: MatchingWeights;
  is_approved: boolean;
  approved_at?: string | null;
  skills: ProfileSkill[];
  projects: ProfileProject[];
}

export interface ExtractedResumeData {
  full_name: string;
  headline: string;
  summary: string;
  education: EducationItem[];
  experience: ExperienceItem[];
  skills: string[];
  projects: Array<{
    title: string;
    description: string;
    tech_stack: string[];
    url?: string | null;
  }>;
  interests: string[];
}

export interface ResumeExtractionResponse {
  extraction_mode: string;
  filename: string;
  character_count: number;
  warnings: string[];
  extracted: ExtractedResumeData;
}

export interface FounderSource {
  id: string;
  source_type: string;
  source_url: string;
  evidence_note: string;
  verified_at: string;
}

export interface FounderSummary {
  id: string;
  startup_id: string;
  startup_name: string;
  startup_industry: string;
  startup_location: string;
  startup_stage?: string | null;
  name: string;
  designation: string;
  bio: string;
  public_profile_url?: string | null;
  public_email?: string | null;
  email_verification_status: EmailVerificationStatus;
  last_verified_at: string;
  match_score?: number | null;
  is_saved: boolean;
}

export interface StartupItem {
  id: string;
  name: string;
  website: string;
  website_domain: string;
  description: string;
  industry: string;
  location: string;
  product_info: string;
  stage?: string | null;
  tech_tags: string[];
  target_roles: string[];
  source_url: string;
  verified_at: string;
  founders: FounderSummary[];
}

export interface StartupListResponse {
  items: StartupItem[];
  total: number;
  page: number;
  page_size: number;
  available_industries: string[];
  available_locations: string[];
  available_stages: string[];
}

export interface MatchItem {
  id: string;
  startup_id: string;
  startup_name: string;
  startup_website: string;
  startup_description: string;
  startup_industry: string;
  startup_location: string;
  startup_stage?: string | null;
  startup_tech_tags: string[];
  founder_id: string;
  founder_name: string;
  founder_designation: string;
  founder_public_profile_url?: string | null;
  email_verification_status: EmailVerificationStatus;
  overall_score: number;
  component_scores: Record<string, number>;
  matching_skills: string[];
  matching_projects: string[];
  missing_skills: string[];
  matching_role?: string | null;
  industry_compatibility: string;
  explanation: string;
  is_saved: boolean;
  saved_at?: string | null;
}

export interface MatchListResponse {
  items: MatchItem[];
  total: number;
  page: number;
  page_size: number;
}

export interface FounderDetail {
  id: string;
  name: string;
  designation: string;
  bio: string;
  public_profile_url?: string | null;
  public_email?: string | null;
  email_source?: string | null;
  email_verification_status: EmailVerificationStatus;
  last_verified_at: string;
  sources: FounderSource[];
  startup: StartupItem;
  match?: {
    overall_score: number;
    component_scores: Record<string, number>;
    matching_skills: string[];
    matching_projects: string[];
    missing_skills: string[];
    matching_role?: string | null;
    explanation: string;
  } | null;
  is_saved: boolean;
  outreach_id?: string | null;
  outreach_status?: OutreachStatus | null;
}

export interface EmailDraft {
  id: string;
  user_id: string;
  founder_id: string;
  founder_name: string;
  founder_designation: string;
  startup_id?: string | null;
  startup_name: string;
  match_id?: string | null;
  subject: string;
  body: string;
  personalization_explanation: string;
  generation_mode: string;
  status: string;
  test_sent_at?: string | null;
  created_at: string;
  updated_at: string;
}

export interface OutreachSummary {
  id: string;
  founder_id: string;
  founder_name: string;
  founder_designation: string;
  founder_email?: string | null;
  email_verification_status: EmailVerificationStatus;
  startup_id: string;
  startup_name: string;
  startup_industry: string;
  startup_location: string;
  latest_draft_id?: string | null;
  latest_draft_subject?: string | null;
  status: OutreachStatus;
  notes: string;
  follow_up_date?: string | null;
  last_action_at: string;
  created_at: string;
  updated_at: string;
}

export interface ActivityItem {
  id: string;
  outreach_id: string;
  founder_id: string;
  action_type: string;
  summary: string;
  metadata_json: Record<string, unknown>;
  created_at: string;
}

export interface OutreachDetail {
  outreach: OutreachSummary;
  drafts: EmailDraft[];
  activities: ActivityItem[];
}

export interface DashboardSummary {
  total_startups: number;
  total_founders: number;
  total_matches: number;
  recommended_matches: number;
  saved_founders: number;
  email_drafts: number;
  approved_emails: number;
  test_emails: number;
  replies_recorded: number;
  has_approved_profile: boolean;
  upcoming_follow_ups: Array<{
    outreach_id: string;
    founder_id: string;
    founder_name: string;
    startup_name: string;
    status: OutreachStatus;
    follow_up_date: string;
  }>;
  recent_activities: Array<{
    id: string;
    outreach_id: string;
    founder_id: string;
    founder_name: string;
    startup_name: string;
    action_type: string;
    summary: string;
    created_at: string;
  }>;
}
