"use client";

import React, { useEffect, useState } from "react";
import { Save, Sliders } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { AlertBanner, Badge, Button, Card, Input, Skeleton } from "@/components/ui/primitives";
import { api, ApiError } from "@/lib/api";
import type { MatchingWeights } from "@/lib/types";

export default function SettingsPage() {
  const [weights, setWeights] = useState<MatchingWeights | null>(null);
  const [aiMode, setAiMode] = useState<string>("checking...");
  const [smtpEnabled, setSmtpEnabled] = useState<boolean>(false);
  const [email, setEmail] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([api.getProfile(), api.health()])
      .then(([prof, health]) => {
        setWeights(prof.matching_weights);
        setEmail(prof.email);
        setAiMode(health.ai_mode);
        setSmtpEnabled(health.smtp_enabled);
      })
      .catch((err) =>
        setError(err instanceof ApiError ? err.message : "Failed to load settings.")
      );
  }, []);

  const total = weights
    ? weights.skills +
      weights.role +
      weights.industry +
      weights.location +
      weights.company +
      weights.interests
    : 0;

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!weights) return;
    setError(null);
    setSuccess(null);
    if (total !== 100) {
      setError(`Weights must total exactly 100% (currently ${total}%).`);
      return;
    }

    setSaving(true);
    try {
      await api.updateWeights(weights);
      setSuccess("Matching weights updated! Recompute matches in Discovery to apply new rankings.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to save matching weights.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <AppShell
      title="Settings"
      subtitle="Configure explainable matching weights and inspect runtime AI/SMTP safety state"
    >
      {error && <AlertBanner variant="error" message={error} className="mb-4" />}
      {success && <AlertBanner variant="success" message={success} className="mb-4" />}

      {!weights ? (
        <Skeleton className="h-64 w-full" />
      ) : (
        <div className="space-y-6">
          <Card className="p-6 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="flex items-center gap-2 text-sm font-semibold text-slate-900">
                <Sliders className="h-4 w-4 text-indigo-600" />
                Explainable Matching Weights (Must Sum to 100%)
              </h2>
              <Badge
                className={
                  total === 100
                    ? "border-emerald-200 bg-emerald-50 text-emerald-800"
                    : "border-rose-200 bg-rose-50 text-rose-800"
                }
              >
                Total: {total}%
              </Badge>
            </div>

            <form onSubmit={handleSave} className="space-y-4">
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                {(Object.keys(weights) as Array<keyof MatchingWeights>).map((key) => (
                  <div key={key}>
                    <label className="mb-1.5 block text-xs font-medium capitalize text-slate-700">
                      {key} Weight (%)
                    </label>
                    <Input
                      type="number"
                      min={0}
                      max={100}
                      value={weights[key]}
                      onChange={(e) =>
                        setWeights({
                          ...weights,
                          [key]: Math.max(0, Math.min(100, Number(e.target.value) || 0)),
                        })
                      }
                    />
                  </div>
                ))}
              </div>
              <div className="flex justify-end">
                <Button type="submit" variant="primary" disabled={saving || total !== 100}>
                  <Save className="h-4 w-4" />
                  {saving ? "Saving..." : "Save Weights"}
                </Button>
              </div>
            </form>
          </Card>

          <Card className="p-6 space-y-3">
            <h2 className="text-sm font-semibold text-slate-900">Environment & Safety Status</h2>
            <div className="grid gap-3 text-xs sm:grid-cols-3">
              <div className="rounded-lg border border-slate-200 p-3">
                <div className="text-slate-500">Test-Send Recipient</div>
                <div className="mt-1 font-semibold text-slate-900">{email}</div>
              </div>
              <div className="rounded-lg border border-slate-200 p-3">
                <div className="text-slate-500">Active AI Provider Mode</div>
                <div className="mt-1 font-semibold text-slate-900">{aiMode}</div>
              </div>
              <div className="rounded-lg border border-slate-200 p-3">
                <div className="text-slate-500">SMTP Delivery</div>
                <div className="mt-1 font-semibold text-slate-900">
                  {smtpEnabled ? "Configured (Self-Only Test)" : "Dry-Run Preview (Safe Mode)"}
                </div>
              </div>
            </div>
          </Card>
        </div>
      )}
    </AppShell>
  );
}
