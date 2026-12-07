"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { Compass, FileUp } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import {
  ProfileEditorForm,
  profileToDraft,
  type ProfileDraftState,
} from "@/components/profile/ProfileEditorForm";
import { AlertBanner, Badge, Button, Skeleton } from "@/components/ui/primitives";
import { api, ApiError } from "@/lib/api";
import type { UserProfile } from "@/lib/types";

export default function ProfileEditPage() {
  const [profile, setProfile] = useState<UserProfile | null>(null);
  const [draft, setDraft] = useState<ProfileDraftState | null>(null);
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

  return (
    <AppShell
      title="Profile Editor"
      subtitle="Review and maintain your approved background, skills, projects, and job preferences"
      actions={
        <div className="flex items-center gap-2">
          {profile && (
            <Badge
              className={
                profile.is_approved
                  ? "border-emerald-200 bg-emerald-50 text-emerald-800"
                  : "border-amber-200 bg-amber-50 text-amber-800"
              }
            >
              {profile.is_approved ? "Approved Profile" : "Pending Approval"}
            </Badge>
          )}
          <Link href="/profile/upload">
            <Button variant="outline" size="sm">
              <FileUp className="h-3.5 w-3.5" /> Upload CV
            </Button>
          </Link>
          <Link href="/discover">
            <Button variant="secondary" size="sm">
              <Compass className="h-3.5 w-3.5" /> Discover
            </Button>
          </Link>
        </div>
      }
    >
      {error && <AlertBanner variant="error" message={error} className="mb-4" />}
      {!draft ? (
        <div className="space-y-4">
          <Skeleton className="h-40 w-full" />
          <Skeleton className="h-56 w-full" />
        </div>
      ) : (
        <ProfileEditorForm
          initialDraft={draft}
          onSaved={(saved) => {
            setProfile(saved);
            setDraft(profileToDraft(saved));
          }}
        />
      )}
    </AppShell>
  );
}
