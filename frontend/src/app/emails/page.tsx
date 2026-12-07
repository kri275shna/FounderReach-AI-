"use client";

import React, { Suspense, useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import {
  CheckCircle2,
  Copy,
  RefreshCw,
  Save,
  Send,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import {
  AlertBanner,
  Badge,
  Button,
  Card,
  Input,
  Skeleton,
  Textarea,
} from "@/components/ui/primitives";
import { api, ApiError } from "@/lib/api";
import type { EmailDraft, FounderSummary } from "@/lib/types";

function EmailStudioInner() {
  const searchParams = useSearchParams();
  const initialFounderId = searchParams.get("founderId") || "";

  const [founders, setFounders] = useState<FounderSummary[]>([]);
  const [selectedFounderId, setSelectedFounderId] = useState(initialFounderId);
  const [tone, setTone] = useState<"concise" | "technical">("concise");

  const [drafts, setDrafts] = useState<EmailDraft[]>([]);
  const [activeDraft, setActiveDraft] = useState<EmailDraft | null>(null);
  const [subject, setSubject] = useState("");
  const [body, setBody] = useState("");

  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  const loadStudio = useCallback(async () => {
    setLoading(true);
    try {
      const [founderRes, draftRes] = await Promise.all([
        api.listFounders({ page_size: 100 }),
        api.listEmails(),
      ]);
      let founderList = founderRes.items;
      if (initialFounderId && !founderList.some((f) => f.id === initialFounderId)) {
        try {
          const detail = await api.getFounder(initialFounderId);
          founderList = [
            {
              id: detail.id,
              startup_id: detail.startup.id,
              startup_name: detail.startup.name,
              startup_industry: detail.startup.industry,
              startup_location: detail.startup.location,
              startup_stage: detail.startup.stage,
              name: detail.name,
              designation: detail.designation,
              bio: detail.bio,
              public_profile_url: detail.public_profile_url,
              public_email: detail.public_email,
              email_verification_status: detail.email_verification_status,
              last_verified_at: detail.last_verified_at,
              match_score: detail.match?.overall_score ?? null,
              is_saved: detail.is_saved,
            },
            ...founderList,
          ];
        } catch {
          // ignore if invalid founderId
        }
      }
      setFounders(founderList);
      setDrafts(draftRes.items);

      const preferredId = initialFounderId || founderList[0]?.id || "";
      setSelectedFounderId((prev) => prev || preferredId);

      if (initialFounderId) {
        const matchDraft = draftRes.items.find((d) => d.founder_id === initialFounderId);
        if (matchDraft) {
          setActiveDraft(matchDraft);
          setSubject(matchDraft.subject);
          setBody(matchDraft.body);
        }
      } else if (draftRes.items[0]) {
        setActiveDraft(draftRes.items[0]);
        setSubject(draftRes.items[0].subject);
        setBody(draftRes.items[0].body);
        setSelectedFounderId(draftRes.items[0].founder_id);
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load Email Studio.");
    } finally {
      setLoading(false);
    }
  }, [initialFounderId]);

  useEffect(() => {
    loadStudio();
  }, [loadStudio]);

  const selectDraft = (d: EmailDraft) => {
    setActiveDraft(d);
    setSubject(d.subject);
    setBody(d.body);
    setSelectedFounderId(d.founder_id);
    setFeedback(null);
    setError(null);
  };

  const handleGenerate = async () => {
    if (!selectedFounderId) return;
    setBusy(true);
    setError(null);
    setFeedback(null);
    try {
      const created = await api.generateEmail(selectedFounderId, tone);
      setDrafts((prev) => [created, ...prev]);
      selectDraft(created);
      setFeedback(`Generated grounded email draft using ${created.generation_mode}.`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to generate email.");
    } finally {
      setBusy(false);
    }
  };

  const handleRegenerate = async () => {
    if (!activeDraft) return;
    setBusy(true);
    setError(null);
    setFeedback(null);
    try {
      const updated = await api.regenerateEmail(activeDraft.id, tone);
      setDrafts((prev) => prev.map((d) => (d.id === updated.id ? updated : d)));
      selectDraft(updated);
      setFeedback("Regenerated draft from verified facts.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to regenerate email.");
    } finally {
      setBusy(false);
    }
  };

  const handleSave = async () => {
    if (!activeDraft) return;
    setBusy(true);
    setError(null);
    setFeedback(null);
    try {
      const updated = await api.updateEmail(activeDraft.id, { subject, body });
      setDrafts((prev) => prev.map((d) => (d.id === updated.id ? updated : d)));
      selectDraft(updated);
      setFeedback("Draft edits saved.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to save draft.");
    } finally {
      setBusy(false);
    }
  };

  const handleApprove = async () => {
    if (!activeDraft) return;
    setBusy(true);
    setError(null);
    setFeedback(null);
    try {
      await api.updateEmail(activeDraft.id, { subject, body });
      const approved = await api.approveEmail(activeDraft.id);
      setDrafts((prev) => prev.map((d) => (d.id === approved.id ? approved : d)));
      selectDraft(approved);
      setFeedback("Draft approved and synced to Outreach Tracker.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to approve draft.");
    } finally {
      setBusy(false);
    }
  };

  const handleTestSend = async () => {
    if (!activeDraft) return;
    setBusy(true);
    setError(null);
    setFeedback(null);
    try {
      const res = await api.testSendEmail(activeDraft.id);
      setDrafts((prev) => prev.map((d) => (d.id === res.draft.id ? res.draft : d)));
      selectDraft(res.draft);
      setFeedback(res.message);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Test send failed.");
    } finally {
      setBusy(false);
    }
  };

  const handleCopy = async () => {
    if (!subject && !body) return;
    await navigator.clipboard.writeText(`Subject: ${subject}\n\n${body}`);
    setFeedback("Copied subject and email body to clipboard.");
  };

  return (
    <AppShell
      title="Email Studio"
      subtitle="Generate, edit, approve, and safely test-send personalized cold emails"
      actions={
        <Link href="/outreach">
          <Button variant="outline" size="sm">
            Open Outreach CRM
          </Button>
        </Link>
      }
    >
      <div className="space-y-5">
        <AlertBanner
          variant="info"
          message="Assignment Safety Guardrail: Emails are strictly grounded in verified data and Test Send delivers ONLY to your own account email — never to real founders."
        />

        {error && <AlertBanner variant="error" message={error} />}
        {feedback && <AlertBanner variant="success" message={feedback} />}

        {loading ? (
          <Skeleton className="h-80 w-full" />
        ) : (
          <div className="grid gap-6 lg:grid-cols-3">
            {/* Left: Target selector & drafts list */}
            <div className="space-y-4">
              <Card className="p-4 space-y-3">
                <h2 className="text-sm font-semibold text-slate-900">New Email Draft</h2>
                <div>
                  <label className="mb-1 block text-xs font-medium text-slate-600">
                    Select Founder
                  </label>
                  <select
                    value={selectedFounderId}
                    onChange={(e) => setSelectedFounderId(e.target.value)}
                    className="h-9 w-full rounded-lg border border-slate-200 bg-white px-2.5 text-sm text-slate-800 focus:border-indigo-500 focus:outline-none"
                  >
                    {founders.map((f) => (
                      <option key={f.id} value={f.id}>
                        {f.name} — {f.startup_name}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="mb-1 block text-xs font-medium text-slate-600">Tone</label>
                  <select
                    value={tone}
                    onChange={(e) => setTone(e.target.value as "concise" | "technical")}
                    className="h-9 w-full rounded-lg border border-slate-200 bg-white px-2.5 text-sm text-slate-800 focus:border-indigo-500 focus:outline-none"
                  >
                    <option value="concise">Concise & Warm</option>
                    <option value="technical">Direct & Technical</option>
                  </select>
                </div>
                <Button
                  variant="secondary"
                  className="w-full"
                  onClick={handleGenerate}
                  disabled={busy || !selectedFounderId}
                >
                  <Sparkles className="h-4 w-4" />
                  {busy ? "Generating..." : "Generate Personalized Email"}
                </Button>
              </Card>

              <Card className="p-4 space-y-2.5">
                <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                  Saved Drafts ({drafts.length})
                </h2>
                {drafts.length === 0 ? (
                  <p className="text-xs text-slate-500">No drafts yet. Generate your first email above.</p>
                ) : (
                  <div className="space-y-2 max-h-96 overflow-y-auto pr-1">
                    {drafts.map((d) => (
                      <button
                        key={d.id}
                        type="button"
                        onClick={() => selectDraft(d)}
                        className={`w-full rounded-lg border p-3 text-left transition-colors ${
                          activeDraft?.id === d.id
                            ? "border-slate-900 bg-slate-900 text-white"
                            : "border-slate-200 bg-white hover:bg-slate-50 text-slate-900"
                        }`}
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="truncate text-xs font-semibold">
                            {d.founder_name} ({d.startup_name})
                          </span>
                          <span className="rounded bg-white/20 px-1.5 py-0.5 text-[10px] uppercase">
                            {d.status}
                          </span>
                        </div>
                        <div
                          className={`mt-1 truncate text-xs ${
                            activeDraft?.id === d.id ? "text-slate-200" : "text-slate-500"
                          }`}
                        >
                          {d.subject}
                        </div>
                      </button>
                    ))}
                  </div>
                )}
              </Card>
            </div>

            {/* Right: Active Draft Editor */}
            <div className="lg:col-span-2">
              {!activeDraft ? (
                <Card className="p-10 text-center space-y-2">
                  <Sparkles className="mx-auto h-7 w-7 text-indigo-500" />
                  <h2 className="text-sm font-semibold text-slate-900">No draft selected</h2>
                  <p className="text-xs text-slate-500">
                    Choose a founder on the left and click Generate Personalized Email.
                  </p>
                </Card>
              ) : (
                <Card className="p-6 space-y-4">
                  <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-3">
                    <div>
                      <h2 className="text-base font-semibold text-slate-900">
                        To: {activeDraft.founder_name} ({activeDraft.founder_designation} at{" "}
                        {activeDraft.startup_name})
                      </h2>
                      <p className="mt-0.5 text-xs text-slate-500">
                        Mode: {activeDraft.generation_mode} • Status:{" "}
                        <strong className="uppercase">{activeDraft.status}</strong>
                      </p>
                    </div>
                    <Badge className="border-emerald-200 bg-emerald-50 text-emerald-800">
                      <ShieldCheck className="h-3.5 w-3.5" /> Grounded in Verified Facts
                    </Badge>
                  </div>

                  {activeDraft.personalization_explanation && (
                    <div className="rounded-lg border border-indigo-100 bg-indigo-50/50 p-3 text-xs text-indigo-950">
                      <strong>Personalization rationale:</strong>{" "}
                      {activeDraft.personalization_explanation}
                    </div>
                  )}

                  <div>
                    <label className="mb-1.5 block text-xs font-medium text-slate-700">
                      Subject
                    </label>
                    <Input
                      value={subject}
                      onChange={(e) => setSubject(e.target.value)}
                      placeholder="Email subject line"
                    />
                  </div>

                  <div>
                    <label className="mb-1.5 block text-xs font-medium text-slate-700">
                      Email Body
                    </label>
                    <Textarea
                      rows={11}
                      value={body}
                      onChange={(e) => setBody(e.target.value)}
                      placeholder="Email content..."
                    />
                  </div>

                  <div className="flex flex-wrap items-center justify-between gap-2 pt-2">
                    <div className="flex flex-wrap gap-2">
                      <Button variant="outline" size="sm" onClick={handleRegenerate} disabled={busy}>
                        <RefreshCw className="h-3.5 w-3.5" /> Regenerate
                      </Button>
                      <Button variant="outline" size="sm" onClick={handleCopy}>
                        <Copy className="h-3.5 w-3.5" /> Copy
                      </Button>
                    </div>
                    <div className="flex flex-wrap gap-2">
                      <Button variant="outline" size="sm" onClick={handleSave} disabled={busy}>
                        <Save className="h-3.5 w-3.5" /> Save Draft
                      </Button>
                      <Button variant="primary" size="sm" onClick={handleApprove} disabled={busy}>
                        <CheckCircle2 className="h-3.5 w-3.5" /> Approve Draft
                      </Button>
                      <Button variant="secondary" size="sm" onClick={handleTestSend} disabled={busy}>
                        <Send className="h-3.5 w-3.5" /> Send Test to Self
                      </Button>
                    </div>
                  </div>
                </Card>
              )}
            </div>
          </div>
        )}
      </div>
    </AppShell>
  );
}

export default function EmailsPage() {
  return (
    <Suspense
      fallback={
        <div className="flex min-h-screen items-center justify-center bg-slate-50 text-sm text-slate-500">
          Loading Email Studio...
        </div>
      }
    >
      <EmailStudioInner />
    </Suspense>
  );
}
