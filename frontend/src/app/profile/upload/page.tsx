"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import { FileUp, ShieldAlert } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import {
  ProfileEditorForm,
  type ProfileDraftState,
} from "@/components/profile/ProfileEditorForm";
import { AlertBanner, Card } from "@/components/ui/primitives";
import { api, ApiError } from "@/lib/api";
import type { ResumeExtractionResponse } from "@/lib/types";

export default function ResumeUploadPage() {
  const router = useRouter();
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<ResumeExtractionResponse | null>(null);
  const [draft, setDraft] = useState<ProfileDraftState | null>(null);

  const handleFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setError(null);
    setUploading(true);
    try {
      const res = await api.extractResume(file);
      setResult(res);
      const ex = res.extracted;
      setDraft({
        full_name: ex.full_name || "",
        headline: ex.headline || "",
        summary: ex.summary || "",
        education: ex.education,
        experience: ex.experience,
        interestsText: ex.interests.join(", "),
        preferredRolesText: "",
        preferredIndustriesText: "",
        preferredLocationsText: "",
        skillsText: ex.skills.join(", "),
        projects: ex.projects.map((p) => ({
          title: p.title,
          description: p.description,
          techStackText: (p.tech_stack || []).join(", "),
          url: p.url || "",
        })),
      });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to extract resume.");
      setResult(null);
      setDraft(null);
    } finally {
      setUploading(false);
    }
  };

  return (
    <AppShell
      title="Resume Upload & Review"
      subtitle="Upload a PDF or DOCX CV to extract structured facts for your review"
    >
      <div className="space-y-6">
        <Card className="p-6">
          <div className="flex flex-col items-center justify-center rounded-xl border-2 border-dashed border-slate-300 bg-slate-50/60 px-6 py-10 text-center">
            <FileUp className="h-9 w-9 text-slate-500" />
            <h2 className="mt-3 text-sm font-semibold text-slate-900">
              Select your resume (.pdf or .docx)
            </h2>
            <p className="mt-1 max-w-md text-xs text-slate-500">
              Max file size 5 MB. We extract education, skills, experience, projects, and interests into editable JSON without auto-saving unverified data.
            </p>
            <label className="mt-5 inline-flex cursor-pointer items-center gap-2 rounded-lg bg-slate-900 px-4 py-2 text-sm font-medium text-white hover:bg-slate-800">
              <FileUp className="h-4 w-4" />
              {uploading ? "Processing file..." : "Choose PDF or DOCX"}
              <input
                type="file"
                accept=".pdf,.docx"
                onChange={handleFileChange}
                className="hidden"
                disabled={uploading}
              />
            </label>
          </div>
        </Card>

        {error && <AlertBanner variant="error" message={error} />}

        {result && draft && (
          <div className="space-y-4">
            <Card className="p-4 space-y-2 border-indigo-200 bg-indigo-50/50">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="text-xs font-semibold text-indigo-950">
                  Parsed {result.filename} ({result.character_count} characters) • Mode:{" "}
                  {result.extraction_mode}
                </div>
                <span className="inline-flex items-center gap-1 text-xs font-medium text-amber-800">
                  <ShieldAlert className="h-3.5 w-3.5" /> Unsaved Draft — Review Required
                </span>
              </div>
              {result.warnings.map((w, idx) => (
                <AlertBanner key={idx} variant="warning" message={w} />
              ))}
            </Card>

            <ProfileEditorForm
              key={result.filename + result.character_count}
              initialDraft={draft}
              submitLabel="Approve & Save Extracted Profile"
              onSaved={() => {
                router.push("/profile/edit");
              }}
            />
          </div>
        )}
      </div>
    </AppShell>
  );
}
