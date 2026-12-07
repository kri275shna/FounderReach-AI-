"use client";

import { clearSession, getToken } from "./auth";
import type {
  AuthResponse,
  DashboardSummary,
  EmailDraft,
  FounderDetail,
  FounderSummary,
  MatchListResponse,
  MatchingWeights,
  OutreachDetail,
  OutreachStatus,
  OutreachSummary,
  ResumeExtractionResponse,
  StartupItem,
  StartupListResponse,
  UserProfile,
  UserPublic,
} from "./types";

export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

async function apiRequest<T>(
  path: string,
  options: RequestInit = {},
  isFormData = false
): Promise<T> {
  const token = getToken();
  const headers = new Headers(options.headers || {});
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  if (!isFormData && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
  });

  if (response.status === 401 && typeof window !== "undefined") {
    clearSession();
  }

  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const errBody = await response.json();
      if (typeof errBody?.detail === "string") {
        detail = errBody.detail;
      } else if (Array.isArray(errBody?.detail)) {
        detail = errBody.detail.map((e: { msg?: string }) => e.msg || "Validation error").join("; ");
      }
    } catch {
      // ignore non-JSON error body
    }
    throw new ApiError(detail, response.status);
  }

  return (await response.json()) as T;
}

export const api = {
  health: () =>
    apiRequest<{ status: string; database: string; ai_mode: string; smtp_enabled: boolean }>(
      "/health"
    ),

  register: (payload: { full_name: string; email: string; password: string }) =>
    apiRequest<AuthResponse>("/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  login: (payload: { email: string; password: string }) =>
    apiRequest<AuthResponse>("/auth/login", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  me: () => apiRequest<UserPublic>("/auth/me"),

  getProfile: () => apiRequest<UserProfile>("/profile"),

  updateProfile: (payload: {
    full_name?: string;
    headline?: string;
    summary?: string;
    education: Array<{ institution: string; degree: string; year: string }>;
    experience: Array<{ company: string; role: string; duration: string; highlights: string[] }>;
    interests: string[];
    preferred_roles: string[];
    preferred_industries: string[];
    preferred_locations: string[];
    skills: Array<{ name: string; proficiency?: string | null }>;
    projects: Array<{ title: string; description: string; tech_stack: string[]; url?: string | null }>;
    approve: boolean;
  }) =>
    apiRequest<UserProfile>("/profile", {
      method: "PUT",
      body: JSON.stringify(payload),
    }),

  updateWeights: (payload: MatchingWeights) =>
    apiRequest<UserProfile>("/profile/weights", {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  extractResume: (file: File) => {
    const formData = new FormData();
    formData.append("file", file);
    return apiRequest<ResumeExtractionResponse>(
      "/resumes/extract",
      { method: "POST", body: formData },
      true
    );
  },

  recomputeMatches: () =>
    apiRequest<{ computed_count: number; weights_used: MatchingWeights }>(
      "/matches/recompute",
      { method: "POST" }
    ),

  listMatches: (params: {
    q?: string;
    industry?: string;
    location?: string;
    stage?: string;
    min_score?: number;
    saved_only?: boolean;
    page?: number;
    page_size?: number;
  }) => {
    const search = new URLSearchParams();
    if (params.q) search.set("q", params.q);
    if (params.industry) search.set("industry", params.industry);
    if (params.location) search.set("location", params.location);
    if (params.stage) search.set("stage", params.stage);
    if (params.min_score !== undefined) search.set("min_score", String(params.min_score));
    if (params.saved_only) search.set("saved_only", "true");
    search.set("page", String(params.page || 1));
    search.set("page_size", String(params.page_size || 20));
    return apiRequest<MatchListResponse>(`/matches?${search.toString()}`);
  },

  listStartups: (params: {
    q?: string;
    industry?: string;
    location?: string;
    stage?: string;
    page?: number;
    page_size?: number;
  }) => {
    const search = new URLSearchParams();
    if (params.q) search.set("q", params.q);
    if (params.industry) search.set("industry", params.industry);
    if (params.location) search.set("location", params.location);
    if (params.stage) search.set("stage", params.stage);
    search.set("page", String(params.page || 1));
    search.set("page_size", String(params.page_size || 20));
    return apiRequest<StartupListResponse>(`/startups?${search.toString()}`);
  },

  getStartup: (startupId: string) => apiRequest<StartupItem>(`/startups/${startupId}`),

  listFounders: (params: { q?: string; saved_only?: boolean; page?: number; page_size?: number }) => {
    const search = new URLSearchParams();
    if (params.q) search.set("q", params.q);
    if (params.saved_only) search.set("saved_only", "true");
    search.set("page", String(params.page || 1));
    search.set("page_size", String(params.page_size || 50));
    return apiRequest<{ items: FounderSummary[]; total: number; page: number; page_size: number }>(
      `/founders?${search.toString()}`
    );
  },

  getFounder: (founderId: string) => apiRequest<FounderDetail>(`/founders/${founderId}`),

  saveFounder: (founderId: string, is_saved: boolean) =>
    apiRequest<{ founder_id: string; is_saved: boolean; saved_at?: string | null }>(
      `/founders/${founderId}/save`,
      { method: "POST", body: JSON.stringify({ is_saved }) }
    ),

  generateEmail: (founder_id: string, tone: "concise" | "technical" = "concise") =>
    apiRequest<EmailDraft>("/emails/generate", {
      method: "POST",
      body: JSON.stringify({ founder_id, tone }),
    }),

  listEmails: (founder_id?: string) => {
    const qs = founder_id ? `?founder_id=${founder_id}&page_size=50` : "?page_size=50";
    return apiRequest<{ items: EmailDraft[]; total: number }>(`/emails${qs}`);
  },

  updateEmail: (draftId: string, payload: { subject: string; body: string }) =>
    apiRequest<EmailDraft>(`/emails/${draftId}`, {
      method: "PUT",
      body: JSON.stringify(payload),
    }),

  regenerateEmail: (draftId: string, tone?: "concise" | "technical") =>
    apiRequest<EmailDraft>(`/emails/${draftId}/regenerate`, {
      method: "POST",
      body: JSON.stringify(tone ? { tone } : {}),
    }),

  approveEmail: (draftId: string) =>
    apiRequest<EmailDraft>(`/emails/${draftId}/approve`, { method: "POST" }),

  testSendEmail: (draftId: string) =>
    apiRequest<{
      draft: EmailDraft;
      delivered_to: string;
      delivery_mode: string;
      message: string;
    }>(`/emails/${draftId}/test-send`, { method: "POST" }),

  listOutreach: (params: { q?: string; status?: string; due_only?: boolean }) => {
    const search = new URLSearchParams();
    if (params.q) search.set("q", params.q);
    if (params.status) search.set("status", params.status);
    if (params.due_only) search.set("due_only", "true");
    search.set("page_size", "100");
    return apiRequest<{ items: OutreachSummary[]; total: number }>(
      `/outreach?${search.toString()}`
    );
  },

  createOutreach: (payload: { founder_id: string; notes?: string; follow_up_date?: string }) =>
    apiRequest<OutreachSummary>("/outreach", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getOutreachDetail: (outreachId: string) =>
    apiRequest<OutreachDetail>(`/outreach/${outreachId}`),

  updateOutreach: (
    outreachId: string,
    payload: {
      status?: OutreachStatus;
      notes?: string;
      follow_up_date?: string | null;
      clear_follow_up_date?: boolean;
    }
  ) =>
    apiRequest<OutreachSummary>(`/outreach/${outreachId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  getDashboardSummary: () => apiRequest<DashboardSummary>("/dashboard/summary"),
};
