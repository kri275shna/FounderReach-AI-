"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowRight, CheckCircle2, Compass, FileUp, Sparkles } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import {
  ProfileEditorForm,
  profileToDraft,
  type ProfileDraftState,
} from "@/components/profile/ProfileEditorForm";
import { AlertBanner, Button, Card, Skeleton } from "@/components/ui/primitives";
import { api, ApiError } from "@/lib/api";
import type { UserProfile } from "@/lib/types";

export default function OnboardingPage() {
  const router = useRouter();
  const [profile, setProfile] = useState<UserProfile | null>(null);
  const [draft, setDraft] = useState<ProfileDraftState | null>(null);
  const [uploading, setUploading] = useState(false);
  const [computing, setComputing] = useState(false);
  const [warnings, setWarnings] = useState<string[]>([]);
  const [extractionMode, setExtractionMode] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .getProfile()
      .then((p) => {
        setProfile(p);
        setDraft(profileToDraft(p));
      })
      .catch((err) => {
        setError(err instanceof ApiError ? err.message : "Failed to load profile.");
      });
  }, []);

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setError(null);
    setUploading(true);
    try {
      const res = await api.extractResume(file);
      setWarnings(res.warnings);
      setExtractionMode(res.extraction_mode);
      const ex = res.extracted;
      setDraft((prev) => ({
        full_name: ex.full_name || prev?.full_name || "",
        headline: ex.headline || prev?.headline || "",
        summary: ex.summary || prev?.summary || "",
        education: ex.education,
        experience: ex.experience,
        interestsText: ex.interests.join(", "),
        preferredRolesText: prev?.preferredRolesText || "",
        preferredIndustriesText: prev?.preferredIndustriesText || "",
        preferredLocationsText: prev?.preferredLocationsText || "",
        skillsText: ex.skills.join(", "),
        projects: ex.projects.map((p) => ({
          title: p.title,
          description: p.description,
          techStackText: (p.tech_stack || []).join(", "),
          url: p.url || "",
        })),
      }));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Resume extraction failed.");
    } finally {
      setUploading(false);
    }
  };

  const handleComputeMatches = async () => {
    setComputing(true);
    setError(null);
    try {
      await api.recomputeMatches();
      router.push("/discover");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to compute matches.");
    } finally {
      setComputing(false);
    }
  };

  return (
    <AppShell
      title="Onboarding"
      subtitle="Step 1: Add or extract your background • Step 2: Review & approve • Step 3: Match with Indian founders"
      actions={
        profile?.is_approved ? (
          <Button variant="secondary" onClick={handleComputeMatches} disabled={computing}>
            <Compass className="h-4 w-4" />
            {computing ? "Matching..." : "Compute Startup Matches"}
          </Button>
        ) : undefined
      }
    >
      <div className="space-y-6">
        <div className="grid gap-4 md:grid-cols-3">
          <Card className="p-4">
            <div className="flex items-center gap-2 text-xs font-semibold text-indigo-600">
              <FileUp className="h-4 w-4" /> Step 1 — Upload CV or Enter Manually
            </div>
            <p className="mt-1 text-xs text-slate-600">
              Upload PDF/DOCX to pre-fill structured facts, or fill the form below directly.
            </p>
          </Card>
          <Card className="p-4">
            <div className="flex items-center gap-2 text-xs font-semibold text-slate-800">
              <CheckCircle2 className="h-4 w-4 text-emerald-600" /> Step 2 — Review & Approve
            </div>
            <p className="mt-1 text-xs text-slate-600">
              Nothing is saved as verified until you review, edit, and click Save & Approve.
            </p>
          </Card>
          <Card className="p-4">
            <div className="flex items-center gap-2 text-xs font-semibold text-slate-800">
              <Sparkles className="h-4 w-4 text-indigo-600" /> Step 3 — Discover Founders
            </div>
            <p className="mt-1 text-xs text-slate-600">
              Run the explainable matching engine across 97 curated Indian startups.
            </p>
          </Card>
        </div>

        {error && <AlertBanner variant="error" message={error} />}

        <Card className="p-5">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <h2 className="text-sm font-semibold text-slate-900">
                Quick CV Pre-fill (PDF or DOCX, max 5 MB)
              </h2>
              <p className="text-xs text-slate-500">
                Extracted fields populate the review form below without auto-saving.
              </p>
            </div>
            <label className="inline-flex cursor-pointer items-center gap-2 rounded-lg bg-slate-900 px-4 py-2 text-sm font-medium text-white hover:bg-slate-800">
              <FileUp className="h-4 w-4" />
              {uploading ? "Extracting..." : "Upload Resume"}
              <input
                type="file"
                accept=".pdf,.docx"
                className="hidden"
                onChange={handleFileUpload}
                disabled={uploading}
              />
            </label>
          </div>

          {extractionMode && (
            <div className="mt-4 space-y-2">
              <AlertBanner
                variant="info"
                message={`Extracted via ${extractionMode}. Review every field below before saving.`}
              />
              {warnings.map((w, idx) => (
                <AlertBanner key={idx} variant="warning" message={w} />
              ))}
            </div>
          )}
        </Card>

        {!draft ? (
          <Skeleton className="h-64 w-full" />
        ) : (
          <ProfileEditorForm
            key={JSON.stringify(draft.skillsText + draft.full_name + draft.projects.length)}
            initialDraft={draft}
            onSaved={(saved) => {
              setProfile(saved);
              setDraft(profileToDraft(saved));
            }}
          />
        )}

        {profile?.is_approved && (
          <Card className="flex flex-col items-start justify-between gap-3 border-emerald-200 bg-emerald-50/70 p-5 sm:flex-row sm:items-center">
            <div>
              <div className="text-sm font-semibold text-emerald-900">
                Your profile is approved!
              </div>
              <div className="text-xs text-emerald-800">
                Ready to compute ranked matches against curated Indian startups.
              </div>
            </div>
            <div className="flex gap-2">
              <Link href="/discover">
                <Button variant="outline">Browse Catalog</Button>
              </Link>
              <Button variant="secondary" onClick={handleComputeMatches} disabled={computing}>
                {computing ? "Computing..." : "Find Ranked Startups"}
                <ArrowRight className="h-4 w-4" />
              </Button>
            </div>
          </Card>
        )}
      </div>
    </AppShell>
  );
}
