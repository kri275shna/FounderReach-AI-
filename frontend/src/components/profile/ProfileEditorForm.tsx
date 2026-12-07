"use client";

import React, { useState } from "react";
import { Plus, Trash2, CheckCircle2 } from "lucide-react";
import { api, ApiError } from "@/lib/api";
import type { EducationItem, ExperienceItem, UserProfile } from "@/lib/types";
import { AlertBanner, Button, Card, Input, Textarea } from "@/components/ui/primitives";

export interface ProfileDraftState {
  full_name: string;
  headline: string;
  summary: string;
  education: EducationItem[];
  experience: ExperienceItem[];
  interestsText: string;
  preferredRolesText: string;
  preferredIndustriesText: string;
  preferredLocationsText: string;
  skillsText: string;
  projects: Array<{
    title: string;
    description: string;
    techStackText: string;
    url: string;
  }>;
}

export function profileToDraft(profile: UserProfile): ProfileDraftState {
  return {
    full_name: profile.full_name || "",
    headline: profile.headline || "",
    summary: profile.summary || "",
    education: profile.education || [],
    experience: profile.experience || [],
    interestsText: (profile.interests || []).join(", "),
    preferredRolesText: (profile.preferred_roles || []).join(", "),
    preferredIndustriesText: (profile.preferred_industries || []).join(", "),
    preferredLocationsText: (profile.preferred_locations || []).join(", "),
    skillsText: (profile.skills || []).map((s) => s.name).join(", "),
    projects: (profile.projects || []).map((p) => ({
      title: p.title,
      description: p.description,
      techStackText: (p.tech_stack || []).join(", "),
      url: p.url || "",
    })),
  };
}

function splitCsv(raw: string): string[] {
  return raw
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean);
}

export function ProfileEditorForm({
  initialDraft,
  onSaved,
  submitLabel = "Save & Approve Profile",
}: {
  initialDraft: ProfileDraftState;
  onSaved?: (saved: UserProfile) => void;
  submitLabel?: string;
}) {
  const [draft, setDraft] = useState<ProfileDraftState>(initialDraft);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccess(null);

    if (draft.full_name.trim().length < 2) {
      setError("Full name must be at least 2 characters.");
      return;
    }

    setSaving(true);
    try {
      const saved = await api.updateProfile({
        full_name: draft.full_name.trim(),
        headline: draft.headline.trim() || undefined,
        summary: draft.summary.trim() || undefined,
        education: draft.education.filter((ed) => ed.institution.trim()),
        experience: draft.experience.filter((ex) => ex.company.trim() && ex.role.trim()),
        interests: splitCsv(draft.interestsText),
        preferred_roles: splitCsv(draft.preferredRolesText),
        preferred_industries: splitCsv(draft.preferredIndustriesText),
        preferred_locations: splitCsv(draft.preferredLocationsText),
        skills: splitCsv(draft.skillsText).map((name) => ({ name })),
        projects: draft.projects
          .filter((p) => p.title.trim())
          .map((p) => ({
            title: p.title.trim(),
            description: p.description.trim(),
            tech_stack: splitCsv(p.techStackText),
            url: p.url.trim() || null,
          })),
        approve: true,
      });
      setSuccess("Approved profile saved! You can now compute ranked Indian startup matches.");
      onSaved?.(saved);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to save profile.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <form onSubmit={handleSave} className="space-y-6">
      {error && <AlertBanner variant="error" message={error} />}
      {success && <AlertBanner variant="success" message={success} />}

      <Card className="p-5 space-y-4">
        <h2 className="text-sm font-semibold text-slate-900">Core Identity & Summary</h2>
        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="mb-1.5 block text-xs font-medium text-slate-700">
              Full Name *
            </label>
            <Input
              value={draft.full_name}
              onChange={(e) => setDraft({ ...draft, full_name: e.target.value })}
              placeholder="Krishna Sharma"
              required
            />
          </div>
          <div>
            <label className="mb-1.5 block text-xs font-medium text-slate-700">
              Headline
            </label>
            <Input
              value={draft.headline}
              onChange={(e) => setDraft({ ...draft, headline: e.target.value })}
              placeholder="Backend Engineer (Python / FastAPI / PostgreSQL)"
            />
          </div>
        </div>
        <div>
          <label className="mb-1.5 block text-xs font-medium text-slate-700">
            Professional Summary
          </label>
          <Textarea
            rows={3}
            value={draft.summary}
            onChange={(e) => setDraft({ ...draft, summary: e.target.value })}
            placeholder="Brief factual summary of your background..."
          />
        </div>
      </Card>

      <Card className="p-5 space-y-4">
        <h2 className="text-sm font-semibold text-slate-900">
          Skills & Target Preferences (Comma-separated)
        </h2>
        <div>
          <label className="mb-1.5 block text-xs font-medium text-slate-700">
            Technical Skills
          </label>
          <Input
            value={draft.skillsText}
            onChange={(e) => setDraft({ ...draft, skillsText: e.target.value })}
            placeholder="Python, FastAPI, PostgreSQL, TypeScript, React, Docker"
          />
        </div>
        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="mb-1.5 block text-xs font-medium text-slate-700">
              Preferred Roles
            </label>
            <Input
              value={draft.preferredRolesText}
              onChange={(e) => setDraft({ ...draft, preferredRolesText: e.target.value })}
              placeholder="Backend Engineer, Full-Stack Engineer"
            />
          </div>
          <div>
            <label className="mb-1.5 block text-xs font-medium text-slate-700">
              Preferred Industries
            </label>
            <Input
              value={draft.preferredIndustriesText}
              onChange={(e) =>
                setDraft({ ...draft, preferredIndustriesText: e.target.value })
              }
              placeholder="AI, DevTools, SaaS, Fintech"
            />
          </div>
          <div>
            <label className="mb-1.5 block text-xs font-medium text-slate-700">
              Preferred Locations
            </label>
            <Input
              value={draft.preferredLocationsText}
              onChange={(e) =>
                setDraft({ ...draft, preferredLocationsText: e.target.value })
              }
              placeholder="Bengaluru, Mumbai, Remote"
            />
          </div>
          <div>
            <label className="mb-1.5 block text-xs font-medium text-slate-700">
              Interests
            </label>
            <Input
              value={draft.interestsText}
              onChange={(e) => setDraft({ ...draft, interestsText: e.target.value })}
              placeholder="Developer Tools, Open Source, Applied AI"
            />
          </div>
        </div>
      </Card>

      <Card className="p-5 space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-semibold text-slate-900">Education</h2>
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={() =>
              setDraft({
                ...draft,
                education: [...draft.education, { institution: "", degree: "", year: "" }],
              })
            }
          >
            <Plus className="h-3.5 w-3.5" /> Add Education
          </Button>
        </div>
        {draft.education.length === 0 ? (
          <p className="text-xs text-slate-500">No education entries added yet.</p>
        ) : (
          <div className="space-y-3">
            {draft.education.map((edu, idx) => (
              <div key={idx} className="grid gap-2 sm:grid-cols-7 items-center">
                <Input
                  className="sm:col-span-3"
                  placeholder="Institution (e.g. MANIT Bhopal)"
                  value={edu.institution}
                  onChange={(e) => {
                    const next = [...draft.education];
                    next[idx] = { ...edu, institution: e.target.value };
                    setDraft({ ...draft, education: next });
                  }}
                />
                <Input
                  className="sm:col-span-2"
                  placeholder="Degree (e.g. B.Tech ECE)"
                  value={edu.degree}
                  onChange={(e) => {
                    const next = [...draft.education];
                    next[idx] = { ...edu, degree: e.target.value };
                    setDraft({ ...draft, education: next });
                  }}
                />
                <Input
                  className="sm:col-span-1"
                  placeholder="Year"
                  value={edu.year}
                  onChange={(e) => {
                    const next = [...draft.education];
                    next[idx] = { ...edu, year: e.target.value };
                    setDraft({ ...draft, education: next });
                  }}
                />
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  onClick={() => {
                    const next = draft.education.filter((_, i) => i !== idx);
                    setDraft({ ...draft, education: next });
                  }}
                >
                  <Trash2 className="h-4 w-4 text-rose-500" />
                </Button>
              </div>
            ))}
          </div>
        )}
      </Card>

      <Card className="p-5 space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-semibold text-slate-900">Experience</h2>
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={() =>
              setDraft({
                ...draft,
                experience: [
                  ...draft.experience,
                  { company: "", role: "", duration: "", highlights: [] },
                ],
              })
            }
          >
            <Plus className="h-3.5 w-3.5" /> Add Experience
          </Button>
        </div>
        {draft.experience.length === 0 ? (
          <p className="text-xs text-slate-500">No work experience added yet.</p>
        ) : (
          <div className="space-y-3">
            {draft.experience.map((exp, idx) => (
              <div key={idx} className="rounded-lg border border-slate-200 p-3 space-y-2">
                <div className="grid gap-2 sm:grid-cols-7 items-center">
                  <Input
                    className="sm:col-span-2"
                    placeholder="Role"
                    value={exp.role}
                    onChange={(e) => {
                      const next = [...draft.experience];
                      next[idx] = { ...exp, role: e.target.value };
                      setDraft({ ...draft, experience: next });
                    }}
                  />
                  <Input
                    className="sm:col-span-2"
                    placeholder="Company"
                    value={exp.company}
                    onChange={(e) => {
                      const next = [...draft.experience];
                      next[idx] = { ...exp, company: e.target.value };
                      setDraft({ ...draft, experience: next });
                    }}
                  />
                  <Input
                    className="sm:col-span-2"
                    placeholder="Duration (e.g. 6 months)"
                    value={exp.duration}
                    onChange={(e) => {
                      const next = [...draft.experience];
                      next[idx] = { ...exp, duration: e.target.value };
                      setDraft({ ...draft, experience: next });
                    }}
                  />
                  <Button
                    type="button"
                    variant="ghost"
                    size="sm"
                    onClick={() =>
                      setDraft({
                        ...draft,
                        experience: draft.experience.filter((_, i) => i !== idx),
                      })
                    }
                  >
                    <Trash2 className="h-4 w-4 text-rose-500" />
                  </Button>
                </div>
                <Input
                  placeholder="Highlights (comma-separated)"
                  value={(exp.highlights || []).join(", ")}
                  onChange={(e) => {
                    const next = [...draft.experience];
                    next[idx] = { ...exp, highlights: splitCsv(e.target.value) };
                    setDraft({ ...draft, experience: next });
                  }}
                />
              </div>
            ))}
          </div>
        )}
      </Card>

      <Card className="p-5 space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-semibold text-slate-900">Projects</h2>
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={() =>
              setDraft({
                ...draft,
                projects: [
                  ...draft.projects,
                  { title: "", description: "", techStackText: "", url: "" },
                ],
              })
            }
          >
            <Plus className="h-3.5 w-3.5" /> Add Project
          </Button>
        </div>
        {draft.projects.length === 0 ? (
          <p className="text-xs text-slate-500">
            No projects added yet. Adding projects strengthens match explanations and emails.
          </p>
        ) : (
          <div className="space-y-3">
            {draft.projects.map((proj, idx) => (
              <div key={idx} className="rounded-lg border border-slate-200 p-3 space-y-2">
                <div className="flex items-center gap-2">
                  <Input
                    placeholder="Project Title (e.g. AstralyTiQ)"
                    value={proj.title}
                    onChange={(e) => {
                      const next = [...draft.projects];
                      next[idx] = { ...proj, title: e.target.value };
                      setDraft({ ...draft, projects: next });
                    }}
                  />
                  <Input
                    placeholder="Tech Stack (e.g. Python, FastAPI, PostgreSQL)"
                    value={proj.techStackText}
                    onChange={(e) => {
                      const next = [...draft.projects];
                      next[idx] = { ...proj, techStackText: e.target.value };
                      setDraft({ ...draft, projects: next });
                    }}
                  />
                  <Button
                    type="button"
                    variant="ghost"
                    size="sm"
                    onClick={() =>
                      setDraft({
                        ...draft,
                        projects: draft.projects.filter((_, i) => i !== idx),
                      })
                    }
                  >
                    <Trash2 className="h-4 w-4 text-rose-500" />
                  </Button>
                </div>
                <Input
                  placeholder="Short project description"
                  value={proj.description}
                  onChange={(e) => {
                    const next = [...draft.projects];
                    next[idx] = { ...proj, description: e.target.value };
                    setDraft({ ...draft, projects: next });
                  }}
                />
              </div>
            ))}
          </div>
        )}
      </Card>

      <div className="flex justify-end">
        <Button type="submit" size="lg" variant="primary" disabled={saving}>
          <CheckCircle2 className="h-4 w-4" />
          {saving ? "Saving..." : submitLabel}
        </Button>
      </div>
    </form>
  );
}
