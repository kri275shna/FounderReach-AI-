"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { Calendar, Clock, Search, Send } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import {
  AlertBanner,
  Button,
  Card,
  Input,
  OutreachStatusBadge,
  Skeleton,
  Textarea,
  VerificationBadge,
} from "@/components/ui/primitives";
import { api, ApiError } from "@/lib/api";
import type { OutreachDetail, OutreachStatus, OutreachSummary } from "@/lib/types";
import { formatShortDate } from "@/lib/utils";

const ALL_STATUSES: OutreachStatus[] = [
  "Draft",
  "Approved",
  "Test Sent",
  "Replied",
  "Follow-up",
  "Closed",
];

export default function OutreachPage() {
  const [q, setQ] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [dueOnly, setDueOnly] = useState(false);

  const [items, setItems] = useState<OutreachSummary[]>([]);
  const [selectedDetail, setSelectedDetail] = useState<OutreachDetail | null>(null);
  const hasAutoSelected = React.useRef(false);
  const [editStatus, setEditStatus] = useState<OutreachStatus>("Draft");
  const [editNotes, setEditNotes] = useState("");
  const [editFollowUp, setEditFollowUp] = useState("");

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  const fetchOutreach = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.listOutreach({
        q: q || undefined,
        status: statusFilter || undefined,
        due_only: dueOnly,
      });
      setItems(res.items);
      if (res.items.length > 0 && !hasAutoSelected.current) {
        hasAutoSelected.current = true;
        const detail = await api.getOutreachDetail(res.items[0].id);
        setSelectedDetail(detail);
        setEditStatus(detail.outreach.status);
        setEditNotes(detail.outreach.notes);
        setEditFollowUp(detail.outreach.follow_up_date || "");
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load outreach records.");
    } finally {
      setLoading(false);
    }
  }, [q, statusFilter, dueOnly]);

  useEffect(() => {
    fetchOutreach();
  }, [fetchOutreach]);

  const openDetail = async (id: string) => {
    setError(null);
    setFeedback(null);
    try {
      const detail = await api.getOutreachDetail(id);
      setSelectedDetail(detail);
      setEditStatus(detail.outreach.status);
      setEditNotes(detail.outreach.notes);
      setEditFollowUp(detail.outreach.follow_up_date || "");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load outreach details.");
    }
  };

  const handleSaveChanges = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedDetail) return;
    setSaving(true);
    setError(null);
    setFeedback(null);
    try {
      await api.updateOutreach(selectedDetail.outreach.id, {
        status: editStatus,
        notes: editNotes,
        follow_up_date: editFollowUp || null,
        clear_follow_up_date: !editFollowUp,
      });
      const refreshed = await api.getOutreachDetail(selectedDetail.outreach.id);
      setSelectedDetail(refreshed);
      setItems((prev) =>
        prev.map((it) => (it.id === refreshed.outreach.id ? refreshed.outreach : it))
      );
      setFeedback("Outreach CRM record updated.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to update outreach record.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <AppShell
      title="Outreach Tracker"
      subtitle="Unified founder contact history, email drafts, notes, follow-ups, and timeline"
      actions={
        <Link href="/discover">
          <Button variant="outline" size="sm">
            Discover Founders
          </Button>
        </Link>
      }
    >
      <div className="space-y-5">
        {error && <AlertBanner variant="error" message={error} />}
        {feedback && <AlertBanner variant="success" message={feedback} />}

        <Card className="p-4">
          <div className="grid gap-3 sm:grid-cols-3 items-center">
            <div className="relative">
              <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
              <Input
                value={q}
                onChange={(e) => setQ(e.target.value)}
                placeholder="Search founder, startup, notes..."
                className="pl-9"
              />
            </div>

            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="h-9 rounded-lg border border-slate-200 bg-white px-3 text-sm text-slate-700 focus:border-indigo-500 focus:outline-none"
            >
              <option value="">All statuses</option>
              {ALL_STATUSES.map((st) => (
                <option key={st} value={st}>
                  {st}
                </option>
              ))}
            </select>

            <label className="inline-flex cursor-pointer items-center gap-2 text-xs font-medium text-slate-700">
              <input
                type="checkbox"
                checked={dueOnly}
                onChange={(e) => setDueOnly(e.target.checked)}
                className="rounded border-slate-300 text-indigo-600 focus:ring-indigo-500"
              />
              Follow-ups due today or overdue
            </label>
          </div>
        </Card>

        {loading ? (
          <Skeleton className="h-72 w-full" />
        ) : items.length === 0 ? (
          <Card className="p-10 text-center space-y-3">
            <Send className="mx-auto h-7 w-7 text-slate-400" />
            <h2 className="text-sm font-semibold text-slate-900">No outreach records yet</h2>
            <p className="text-xs text-slate-500">
              Draft an email in Email Studio or click Track Outreach on any founder profile.
            </p>
            <Link href="/discover" className="inline-block">
              <Button variant="primary" size="sm">
                Find Founders
              </Button>
            </Link>
          </Card>
        ) : (
          <div className="grid gap-6 lg:grid-cols-5">
            {/* Pipeline List */}
            <div className="lg:col-span-2 space-y-2.5">
              {items.map((item) => {
                const active = selectedDetail?.outreach.id === item.id;
                return (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => openDetail(item.id)}
                    className={`w-full rounded-xl border p-4 text-left transition-colors ${
                      active
                        ? "border-slate-900 bg-white ring-1 ring-slate-900"
                        : "border-slate-200 bg-white hover:bg-slate-50"
                    }`}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <div className="text-sm font-semibold text-slate-900">
                          {item.founder_name}
                        </div>
                        <div className="text-xs text-slate-500">
                          {item.founder_designation} • {item.startup_name}
                        </div>
                      </div>
                      <OutreachStatusBadge status={item.status} />
                    </div>
                    {item.latest_draft_subject && (
                      <div className="mt-2 truncate text-xs text-slate-600">
                        Draft: {item.latest_draft_subject}
                      </div>
                    )}
                    <div className="mt-2 flex items-center justify-between text-[11px] text-slate-500">
                      <span>Updated {formatShortDate(item.last_action_at)}</span>
                      {item.follow_up_date && (
                        <span className="inline-flex items-center gap-1 font-medium text-amber-700">
                          <Calendar className="h-3 w-3" /> Follow-up {formatShortDate(item.follow_up_date)}
                        </span>
                      )}
                    </div>
                  </button>
                );
              })}
            </div>

            {/* Detail Inspector & Activity Timeline */}
            <div className="lg:col-span-3">
              {selectedDetail ? (
                <Card className="p-6 space-y-6">
                  <div className="flex flex-wrap items-start justify-between gap-3 border-b border-slate-100 pb-4">
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <Link
                          href={`/founders/${selectedDetail.outreach.founder_id}`}
                          className="text-lg font-bold text-slate-900 hover:text-indigo-600"
                        >
                          {selectedDetail.outreach.founder_name}
                        </Link>
                        <VerificationBadge
                          status={selectedDetail.outreach.email_verification_status}
                        />
                      </div>
                      <p className="text-xs text-slate-500">
                        {selectedDetail.outreach.founder_designation} at{" "}
                        {selectedDetail.outreach.startup_name} ({selectedDetail.outreach.startup_location})
                      </p>
                    </div>
                    <Link href={`/emails?founderId=${selectedDetail.outreach.founder_id}`}>
                      <Button variant="outline" size="sm">
                        Open Email Studio
                      </Button>
                    </Link>
                  </div>

                  <form onSubmit={handleSaveChanges} className="space-y-4">
                    <div className="grid gap-4 sm:grid-cols-2">
                      <div>
                        <label className="mb-1.5 block text-xs font-medium text-slate-700">
                          Outreach Status
                        </label>
                        <select
                          value={editStatus}
                          onChange={(e) => setEditStatus(e.target.value as OutreachStatus)}
                          className="h-9 w-full rounded-lg border border-slate-200 bg-white px-3 text-sm text-slate-800 focus:border-indigo-500 focus:outline-none"
                        >
                          {ALL_STATUSES.map((st) => (
                            <option key={st} value={st}>
                              {st}
                            </option>
                          ))}
                        </select>
                      </div>

                      <div>
                        <label className="mb-1.5 block text-xs font-medium text-slate-700">
                          Follow-up Date
                        </label>
                        <Input
                          type="date"
                          value={editFollowUp}
                          onChange={(e) => setEditFollowUp(e.target.value)}
                        />
                      </div>
                    </div>

                    <div>
                      <label className="mb-1.5 block text-xs font-medium text-slate-700">
                        Contact Notes
                      </label>
                      <Textarea
                        rows={3}
                        value={editNotes}
                        onChange={(e) => setEditNotes(e.target.value)}
                        placeholder="Record conversation takeaways, referral context, or next steps..."
                      />
                    </div>

                    <div className="flex justify-end">
                      <Button type="submit" variant="primary" size="sm" disabled={saving}>
                        {saving ? "Saving..." : "Update Outreach Record"}
                      </Button>
                    </div>
                  </form>

                  <div className="space-y-3 border-t border-slate-100 pt-4">
                    <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                      Email Draft History ({selectedDetail.drafts.length})
                    </h3>
                    {selectedDetail.drafts.length === 0 ? (
                      <p className="text-xs text-slate-500">No drafts created yet for this founder.</p>
                    ) : (
                      <div className="space-y-2">
                        {selectedDetail.drafts.map((d) => (
                          <div key={d.id} className="rounded-lg border border-slate-200 p-3 text-xs">
                            <div className="flex items-center justify-between gap-2">
                              <span className="font-semibold text-slate-900">{d.subject}</span>
                              <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] uppercase text-slate-700">
                                {d.status}
                              </span>
                            </div>
                            <p className="mt-1 line-clamp-2 text-slate-600">{d.body}</p>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>

                  <div className="space-y-3 border-t border-slate-100 pt-4">
                    <h3 className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-slate-500">
                      <Clock className="h-3.5 w-3.5" /> Activity Timeline
                    </h3>
                    <div className="space-y-2.5">
                      {selectedDetail.activities.map((act) => (
                        <div key={act.id} className="border-l-2 border-indigo-200 pl-3 py-0.5">
                          <div className="text-xs font-medium text-slate-900">{act.summary}</div>
                          <div className="text-[11px] text-slate-500">
                            {formatShortDate(act.created_at)} • {act.action_type}
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                </Card>
              ) : null}
            </div>
          </div>
        )}
      </div>
    </AppShell>
  );
}
