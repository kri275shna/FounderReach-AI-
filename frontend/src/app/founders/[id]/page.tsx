"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import {
  ArrowLeft,
  Bookmark,
  Building2,
  ExternalLink,
  Link2,
  Mail,
  Send,
} from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import {
  AlertBanner,
  Badge,
  Button,
  Card,
  OutreachStatusBadge,
  Skeleton,
  VerificationBadge,
} from "@/components/ui/primitives";
import { api, ApiError } from "@/lib/api";
import type { FounderDetail } from "@/lib/types";
import { formatShortDate } from "@/lib/utils";

export default function FounderProfilePage() {
  const params = useParams<{ id: string }>();
  const router = useRouter();
  const founderId = params?.id;

  const [founder, setFounder] = useState<FounderDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [tracking, setTracking] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!founderId) return;
    setLoading(true);
    api
      .getFounder(founderId)
      .then(setFounder)
      .catch((err) =>
        setError(err instanceof ApiError ? err.message : "Failed to load founder profile.")
      )
      .finally(() => setLoading(false));
  }, [founderId]);

  const handleToggleSave = async () => {
    if (!founder) return;
    setSaving(true);
    try {
      const res = await api.saveFounder(founder.id, !founder.is_saved);
      setFounder({ ...founder, is_saved: res.is_saved });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not update bookmark.");
    } finally {
      setSaving(false);
    }
  };

  const handleTrackOutreach = async () => {
    if (!founder) return;
    if (founder.outreach_id) {
      router.push("/outreach");
      return;
    }
    setTracking(true);
    try {
      const created = await api.createOutreach({ founder_id: founder.id });
      setFounder({
        ...founder,
        outreach_id: created.id,
        outreach_status: created.status,
      });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not start outreach tracking.");
    } finally {
      setTracking(false);
    }
  };

  return (
    <AppShell
      title={founder ? founder.name : "Founder Profile"}
      subtitle={founder ? `${founder.designation} at ${founder.startup.name}` : "Verified profile & sources"}
      actions={
        <Link href="/discover">
          <Button variant="outline" size="sm">
            <ArrowLeft className="h-3.5 w-3.5" /> Back to Discovery
          </Button>
        </Link>
      }
    >
      {error && <AlertBanner variant="error" message={error} className="mb-4" />}

      {loading ? (
        <div className="space-y-4">
          <Skeleton className="h-44 w-full" />
          <Skeleton className="h-48 w-full" />
        </div>
      ) : !founder ? null : (
        <div className="space-y-6">
          <Card className="p-6">
            <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
              <div className="space-y-2">
                <div className="flex flex-wrap items-center gap-2.5">
                  <h2 className="text-xl font-bold text-slate-900">{founder.name}</h2>
                  <VerificationBadge status={founder.email_verification_status} />
                  {founder.outreach_status && (
                    <OutreachStatusBadge status={founder.outreach_status} />
                  )}
                </div>
                <p className="text-sm font-medium text-slate-700">
                  {founder.designation} • {founder.startup.name}
                </p>
                <p className="text-sm text-slate-600">{founder.bio}</p>

                <div className="flex flex-wrap items-center gap-4 pt-2 text-xs text-slate-600">
                  {founder.public_email ? (
                    <span>
                      <strong>Public Email:</strong>{" "}
                      <code className="rounded bg-slate-100 px-1.5 py-0.5 text-slate-900">
                        {founder.public_email}
                      </code>
                    </span>
                  ) : (
                    <span>
                      <strong>Direct Email:</strong> Unavailable from public sources
                    </span>
                  )}
                  {founder.public_profile_url && (
                    <a
                      href={founder.public_profile_url}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 font-medium text-indigo-600 hover:underline"
                    >
                      Public Profile <ExternalLink className="h-3 w-3" />
                    </a>
                  )}
                  <span>Last verified: {formatShortDate(founder.last_verified_at)}</span>
                </div>
              </div>

              <div className="flex flex-wrap shrink-0 gap-2">
                <Button
                  variant={founder.is_saved ? "primary" : "outline"}
                  onClick={handleToggleSave}
                  disabled={saving}
                >
                  <Bookmark className="h-4 w-4" />
                  {founder.is_saved ? "Saved" : "Save"}
                </Button>
                <Button variant="outline" onClick={handleTrackOutreach} disabled={tracking}>
                  <Send className="h-4 w-4" />
                  {founder.outreach_id ? "View in CRM" : "Track Outreach"}
                </Button>
                <Link href={`/emails?founderId=${founder.id}`}>
                  <Button variant="secondary">
                    <Mail className="h-4 w-4" /> Draft Cold Email
                  </Button>
                </Link>
              </div>
            </div>
          </Card>

          {founder.match && (
            <Card className="p-6 space-y-4 border-indigo-200 bg-indigo-50/30">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-semibold text-slate-900">
                  Explainable Match Breakdown
                </h3>
                <Badge className="border-indigo-200 bg-indigo-50 text-indigo-900 text-sm font-bold px-3 py-1">
                  Score: {Math.round(founder.match.overall_score)} / 100
                </Badge>
              </div>
              <p className="text-sm text-slate-700">{founder.match.explanation}</p>
              <div className="grid gap-3 sm:grid-cols-3 md:grid-cols-6">
                {Object.entries(founder.match.component_scores).map(([key, val]) => (
                  <div key={key} className="rounded-lg border border-slate-200 bg-white p-2.5">
                    <div className="text-[11px] capitalize text-slate-500">{key}</div>
                    <div className="text-sm font-bold text-slate-900">{Math.round(val)}%</div>
                  </div>
                ))}
              </div>
              <div className="flex flex-wrap gap-1.5">
                {founder.match.matching_skills.map((s) => (
                  <Badge key={s} className="border-emerald-200 bg-emerald-50 text-emerald-800">
                    Matched: {s}
                  </Badge>
                ))}
                {founder.match.matching_projects.map((p) => (
                  <Badge key={p} className="border-indigo-200 bg-indigo-50 text-indigo-800">
                    Project: {p}
                  </Badge>
                ))}
                {founder.match.missing_skills.map((g) => (
                  <Badge key={g}>Gap: {g}</Badge>
                ))}
              </div>
            </Card>
          )}

          <div className="grid gap-6 lg:grid-cols-2">
            <Card className="p-6 space-y-3">
              <div className="flex items-center justify-between">
                <h3 className="flex items-center gap-2 text-sm font-semibold text-slate-900">
                  <Building2 className="h-4 w-4 text-slate-500" />
                  Company: {founder.startup.name}
                </h3>
                <a
                  href={founder.startup.website}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1 text-xs font-medium text-indigo-600 hover:underline"
                >
                  {founder.startup.website_domain} <ExternalLink className="h-3 w-3" />
                </a>
              </div>
              <div className="flex flex-wrap gap-2 text-xs text-slate-500">
                <Badge>{founder.startup.industry}</Badge>
                <Badge>{founder.startup.location}</Badge>
                {founder.startup.stage && <Badge>{founder.startup.stage}</Badge>}
              </div>
              <p className="text-sm text-slate-700">{founder.startup.description}</p>
              {founder.startup.product_info && (
                <p className="text-xs text-slate-600">
                  <strong>Product:</strong> {founder.startup.product_info}
                </p>
              )}
              <div className="pt-1 flex flex-wrap gap-1.5">
                {founder.startup.tech_tags.map((t) => (
                  <Badge key={t}>{t}</Badge>
                ))}
              </div>
            </Card>

            <Card className="p-6 space-y-3">
              <h3 className="flex items-center gap-2 text-sm font-semibold text-slate-900">
                <Link2 className="h-4 w-4 text-slate-500" />
                Source Citations & Verification Evidence
              </h3>
              <div className="space-y-3">
                {founder.sources.map((src) => (
                  <div
                    key={src.id}
                    className="rounded-lg border border-slate-200 bg-slate-50/70 p-3 text-xs"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-semibold uppercase tracking-wider text-slate-700">
                        {src.source_type.replace("_", " ")}
                      </span>
                      <span className="text-slate-500">{formatShortDate(src.verified_at)}</span>
                    </div>
                    <p className="mt-1 text-slate-600">{src.evidence_note}</p>
                    <a
                      href={src.source_url}
                      target="_blank"
                      rel="noreferrer"
                      className="mt-1.5 inline-flex items-center gap-1 font-medium text-indigo-600 hover:underline break-all"
                    >
                      {src.source_url} <ExternalLink className="h-3 w-3 shrink-0" />
                    </a>
                  </div>
                ))}
              </div>
            </Card>
          </div>
        </div>
      )}
    </AppShell>
  );
}
