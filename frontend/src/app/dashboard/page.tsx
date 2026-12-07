"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import {
  ArrowRight,
  Bookmark,
  Building2,
  CalendarClock,
  CheckCircle2,
  Compass,
  FileText,
  MailCheck,
  MessageSquareReply,
  Send,
  Users,
} from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import {
  AlertBanner,
  Button,
  Card,
  OutreachStatusBadge,
  Skeleton,
} from "@/components/ui/primitives";
import { api, ApiError } from "@/lib/api";
import type { DashboardSummary } from "@/lib/types";
import { formatShortDate } from "@/lib/utils";

export default function DashboardPage() {
  const [data, setData] = useState<DashboardSummary | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .getDashboardSummary()
      .then(setData)
      .catch((err) =>
        setError(err instanceof ApiError ? err.message : "Failed to load dashboard metrics.")
      );
  }, []);

  const kpis = data
    ? [
        { label: "Curated Startups", value: data.total_startups, icon: Building2 },
        { label: "Verified Founders", value: data.total_founders, icon: Users },
        { label: "Recommended Matches (60+)", value: data.recommended_matches, icon: Compass },
        { label: "Saved Founders", value: data.saved_founders, icon: Bookmark },
        { label: "Email Drafts", value: data.email_drafts, icon: FileText },
        { label: "Approved Emails", value: data.approved_emails, icon: CheckCircle2 },
        { label: "Test Emails Sent", value: data.test_emails, icon: Send },
        { label: "Replies Recorded", value: data.replies_recorded, icon: MessageSquareReply },
      ]
    : [];

  return (
    <AppShell
      title="Dashboard"
      subtitle="Live outreach & discovery metrics computed directly from database records"
      actions={
        <Link href="/discover">
          <Button variant="primary" size="sm">
            Explore Startups <ArrowRight className="h-3.5 w-3.5" />
          </Button>
        </Link>
      }
    >
      {error && <AlertBanner variant="error" message={error} className="mb-4" />}

      {!data ? (
        <div className="space-y-6">
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {Array.from({ length: 8 }).map((_, i) => (
              <Skeleton key={i} className="h-24" />
            ))}
          </div>
          <Skeleton className="h-64 w-full" />
        </div>
      ) : (
        <div className="space-y-6">
          {!data.has_approved_profile && (
            <Card className="flex flex-col items-start justify-between gap-3 border-indigo-200 bg-indigo-50/70 p-4 sm:flex-row sm:items-center">
              <div>
                <div className="text-sm font-semibold text-indigo-950">
                  Complete your profile to unlock personalized startup rankings
                </div>
                <div className="text-xs text-indigo-800">
                  Upload your CV or fill out your skills and projects, then save your approved profile.
                </div>
              </div>
              <Link href="/onboarding">
                <Button variant="secondary" size="sm">
                  Start Onboarding <ArrowRight className="h-3.5 w-3.5" />
                </Button>
              </Link>
            </Card>
          )}

          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {kpis.map((kpi) => {
              const Icon = kpi.icon;
              return (
                <Card key={kpi.label} className="p-4">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-medium text-slate-500">{kpi.label}</span>
                    <Icon className="h-4 w-4 text-slate-400" />
                  </div>
                  <div className="mt-2 text-2xl font-bold tracking-tight text-slate-900">
                    {kpi.value}
                  </div>
                </Card>
              );
            })}
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            <Card className="p-5">
              <div className="mb-4 flex items-center justify-between">
                <h2 className="flex items-center gap-2 text-sm font-semibold text-slate-900">
                  <CalendarClock className="h-4 w-4 text-indigo-600" />
                  Upcoming Follow-ups
                </h2>
                <Link href="/outreach" className="text-xs font-medium text-indigo-600 hover:underline">
                  View CRM
                </Link>
              </div>
              {data.upcoming_follow_ups.length === 0 ? (
                <p className="text-xs text-slate-500">
                  No follow-up dates scheduled yet. Schedule follow-ups in the Outreach Tracker.
                </p>
              ) : (
                <div className="space-y-3">
                  {data.upcoming_follow_ups.map((item) => (
                    <div
                      key={item.outreach_id}
                      className="flex items-center justify-between rounded-lg border border-slate-100 bg-slate-50/70 p-3"
                    >
                      <div className="min-w-0">
                        <Link
                          href={`/founders/${item.founder_id}`}
                          className="truncate text-sm font-medium text-slate-900 hover:underline"
                        >
                          {item.founder_name}
                        </Link>
                        <div className="text-xs text-slate-500">{item.startup_name}</div>
                      </div>
                      <div className="flex items-center gap-2">
                        <OutreachStatusBadge status={item.status} />
                        <span className="text-xs font-medium text-slate-600">
                          {formatShortDate(item.follow_up_date)}
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </Card>

            <Card className="p-5">
              <div className="mb-4 flex items-center justify-between">
                <h2 className="flex items-center gap-2 text-sm font-semibold text-slate-900">
                  <MailCheck className="h-4 w-4 text-emerald-600" />
                  Recent Outreach Activity
                </h2>
                <Link href="/outreach" className="text-xs font-medium text-indigo-600 hover:underline">
                  Full timeline
                </Link>
              </div>
              {data.recent_activities.length === 0 ? (
                <p className="text-xs text-slate-500">
                  No outreach activity recorded yet. Generate an email draft or track a founder to begin.
                </p>
              ) : (
                <div className="space-y-3">
                  {data.recent_activities.map((act) => (
                    <div key={act.id} className="border-l-2 border-slate-200 pl-3 py-0.5">
                      <div className="text-xs font-medium text-slate-900">{act.summary}</div>
                      <div className="text-[11px] text-slate-500">
                        {act.founder_name} • {act.startup_name} • {formatShortDate(act.created_at)}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </Card>
          </div>
        </div>
      )}
    </AppShell>
  );
}
