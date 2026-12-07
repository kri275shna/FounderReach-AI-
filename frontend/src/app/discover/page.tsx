"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  Bookmark,
  ExternalLink,
  Mail,
  RefreshCw,
  Search,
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
  VerificationBadge,
} from "@/components/ui/primitives";
import { api, ApiError } from "@/lib/api";
import type { MatchItem, StartupItem } from "@/lib/types";

export default function DiscoverPage() {
  const [tab, setTab] = useState<"matches" | "catalog">("matches");
  const [q, setQ] = useState("");
  const [industry, setIndustry] = useState("");
  const [location, setLocation] = useState("");
  const [stage, setStage] = useState("");
  const [savedOnly, setSavedOnly] = useState(false);

  const [matches, setMatches] = useState<MatchItem[]>([]);
  const [matchTotal, setMatchTotal] = useState(0);
  const [startups, setStartups] = useState<StartupItem[]>([]);
  const [startupTotal, setStartupTotal] = useState(0);
  const [industries, setIndustries] = useState<string[]>([]);
  const [locations, setLocations] = useState<string[]>([]);
  const [stages, setStages] = useState<string[]>([]);

  const [loading, setLoading] = useState(true);
  const [recomputing, setRecomputing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const fetchData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [startupRes, matchRes] = await Promise.all([
        api.listStartups({
          q: q || undefined,
          industry: industry || undefined,
          location: location || undefined,
          stage: stage || undefined,
          page_size: 50,
        }),
        api.listMatches({
          q: q || undefined,
          industry: industry || undefined,
          location: location || undefined,
          stage: stage || undefined,
          saved_only: savedOnly,
          page_size: 50,
        }),
      ]);
      setStartups(startupRes.items);
      setStartupTotal(startupRes.total);
      setIndustries(startupRes.available_industries);
      setLocations(startupRes.available_locations);
      setStages(startupRes.available_stages);
      setMatches(matchRes.items);
      setMatchTotal(matchRes.total);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load startup data.");
    } finally {
      setLoading(false);
    }
  }, [q, industry, location, stage, savedOnly]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  const handleRecompute = async () => {
    setRecomputing(true);
    setError(null);
    setNotice(null);
    try {
      const res = await api.recomputeMatches();
      setNotice(`Computed explainable match scores across ${res.computed_count} founders.`);
      setTab("matches");
      await fetchData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to compute matches.");
    } finally {
      setRecomputing(false);
    }
  };

  const handleToggleSave = async (founderId: string, nextSaved: boolean) => {
    try {
      await api.saveFounder(founderId, nextSaved);
      setMatches((prev) =>
        prev.map((m) => (m.founder_id === founderId ? { ...m, is_saved: nextSaved } : m))
      );
      setStartups((prev) =>
        prev.map((s) => ({
          ...s,
          founders: s.founders.map((f) =>
            f.id === founderId ? { ...f, is_saved: nextSaved } : f
          ),
        }))
      );
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not update bookmark.");
    }
  };

  return (
    <AppShell
      title="Startup & Founder Discovery"
      subtitle="Ranked recommendations from our curated database of Indian startups"
      actions={
        <Button variant="secondary" size="sm" onClick={handleRecompute} disabled={recomputing}>
          <RefreshCw className={`h-3.5 w-3.5 ${recomputing ? "animate-spin" : ""}`} />
          {recomputing ? "Scoring..." : "Recompute Matches"}
        </Button>
      }
    >
      <div className="space-y-5">
        {error && <AlertBanner variant="error" message={error} />}
        {notice && <AlertBanner variant="success" message={notice} />}

        {/* Tabs & Filters */}
        <Card className="p-4 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="inline-flex rounded-lg border border-slate-200 bg-slate-100 p-0.5">
              <button
                type="button"
                onClick={() => setTab("matches")}
                className={`rounded-md px-3 py-1.5 text-xs font-medium transition-colors ${
                  tab === "matches" ? "bg-white text-slate-900 shadow-sm" : "text-slate-600"
                }`}
              >
                Ranked Matches ({matchTotal})
              </button>
              <button
                type="button"
                onClick={() => setTab("catalog")}
                className={`rounded-md px-3 py-1.5 text-xs font-medium transition-colors ${
                  tab === "catalog" ? "bg-white text-slate-900 shadow-sm" : "text-slate-600"
                }`}
              >
                Startup Catalog ({startupTotal})
              </button>
            </div>

            <label className="inline-flex cursor-pointer items-center gap-2 text-xs font-medium text-slate-700">
              <input
                type="checkbox"
                checked={savedOnly}
                onChange={(e) => setSavedOnly(e.target.checked)}
                className="rounded border-slate-300 text-indigo-600 focus:ring-indigo-500"
              />
              Saved founders only
            </label>
          </div>

          <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-4">
            <div className="relative">
              <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
              <Input
                value={q}
                onChange={(e) => setQ(e.target.value)}
                placeholder="Search startup, founder, skill..."
                className="pl-9"
              />
            </div>

            <select
              value={industry}
              onChange={(e) => setIndustry(e.target.value)}
              className="h-9 rounded-lg border border-slate-200 bg-white px-3 text-sm text-slate-700 focus:border-indigo-500 focus:outline-none"
            >
              <option value="">All industries</option>
              {industries.map((ind) => (
                <option key={ind} value={ind}>
                  {ind}
                </option>
              ))}
            </select>

            <select
              value={location}
              onChange={(e) => setLocation(e.target.value)}
              className="h-9 rounded-lg border border-slate-200 bg-white px-3 text-sm text-slate-700 focus:border-indigo-500 focus:outline-none"
            >
              <option value="">All locations</option>
              {locations.map((loc) => (
                <option key={loc} value={loc}>
                  {loc}
                </option>
              ))}
            </select>

            <select
              value={stage}
              onChange={(e) => setStage(e.target.value)}
              className="h-9 rounded-lg border border-slate-200 bg-white px-3 text-sm text-slate-700 focus:border-indigo-500 focus:outline-none"
            >
              <option value="">All stages</option>
              {stages.map((st) => (
                <option key={st} value={st}>
                  {st}
                </option>
              ))}
            </select>
          </div>
        </Card>

        {loading ? (
          <div className="space-y-4">
            <Skeleton className="h-36 w-full" />
            <Skeleton className="h-36 w-full" />
          </div>
        ) : tab === "matches" ? (
          matches.length === 0 ? (
            <Card className="p-8 text-center space-y-3">
              <Sparkles className="mx-auto h-7 w-7 text-indigo-500" />
              <h2 className="text-sm font-semibold text-slate-900">
                No ranked matches computed yet (or none match your filters)
              </h2>
              <p className="mx-auto max-w-md text-xs text-slate-500">
                Make sure your profile is approved, then click Recompute Matches to score all curated Indian startups against your background.
              </p>
              <div className="flex justify-center gap-2">
                <Link href="/profile/edit">
                  <Button variant="outline" size="sm">
                    Review Profile
                  </Button>
                </Link>
                <Button variant="secondary" size="sm" onClick={handleRecompute} disabled={recomputing}>
                  Compute Matches Now
                </Button>
              </div>
            </Card>
          ) : (
            <div className="space-y-4">
              {matches.map((item) => (
                <Card key={item.id} className="p-5">
                  <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
                    <div className="space-y-1.5 min-w-0">
                      <div className="flex flex-wrap items-center gap-2">
                        <Link
                          href={`/founders/${item.founder_id}`}
                          className="text-base font-semibold text-slate-900 hover:text-indigo-600"
                        >
                          {item.founder_name}
                        </Link>
                        <span className="text-xs text-slate-500">• {item.founder_designation}</span>
                        <VerificationBadge status={item.email_verification_status} />
                      </div>
                      <div className="flex flex-wrap items-center gap-2 text-xs text-slate-600">
                        <span className="font-semibold text-slate-800">{item.startup_name}</span>
                        <span>• {item.startup_industry}</span>
                        <span>• {item.startup_location}</span>
                        {item.startup_stage && <Badge>{item.startup_stage}</Badge>}
                      </div>
                    </div>

                    <div className="flex shrink-0 items-center gap-2">
                      <div className="rounded-lg border border-indigo-200 bg-indigo-50 px-3 py-1.5 text-center">
                        <div className="text-[10px] font-medium uppercase tracking-wider text-indigo-700">
                          Match
                        </div>
                        <div className="text-lg font-bold text-indigo-900">
                          {Math.round(item.overall_score)}
                        </div>
                      </div>
                      <Button
                        variant={item.is_saved ? "primary" : "outline"}
                        size="sm"
                        onClick={() => handleToggleSave(item.founder_id, !item.is_saved)}
                        aria-label={item.is_saved ? "Unsave founder" : "Save founder"}
                      >
                        <Bookmark className="h-3.5 w-3.5" />
                        {item.is_saved ? "Saved" : "Save"}
                      </Button>
                    </div>
                  </div>

                  <p className="mt-3 text-sm text-slate-700">{item.explanation}</p>

                  <div className="mt-3 flex flex-wrap gap-1.5">
                    {item.matching_skills.map((skill) => (
                      <Badge
                        key={skill}
                        className="border-emerald-200 bg-emerald-50 text-emerald-800"
                      >
                        ✓ {skill}
                      </Badge>
                    ))}
                    {item.matching_projects.map((proj) => (
                      <Badge
                        key={proj}
                        className="border-indigo-200 bg-indigo-50 text-indigo-800"
                      >
                        Project: {proj}
                      </Badge>
                    ))}
                    {item.missing_skills.slice(0, 3).map((gap) => (
                      <Badge key={gap} className="border-slate-200 bg-slate-50 text-slate-500">
                        Gap: {gap}
                      </Badge>
                    ))}
                  </div>

                  <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-3">
                    <div className="flex flex-wrap gap-3 text-[11px] text-slate-500">
                      {Object.entries(item.component_scores).map(([k, v]) => (
                        <span key={k}>
                          <strong className="capitalize text-slate-700">{k}:</strong>{" "}
                          {Math.round(v)}%
                        </span>
                      ))}
                    </div>
                    <div className="flex items-center gap-2">
                      <Link href={`/founders/${item.founder_id}`}>
                        <Button variant="outline" size="sm">
                          View Profile
                        </Button>
                      </Link>
                      <Link href={`/emails?founderId=${item.founder_id}`}>
                        <Button variant="primary" size="sm">
                          <Mail className="h-3.5 w-3.5" /> Draft Email
                        </Button>
                      </Link>
                    </div>
                  </div>
                </Card>
              ))}
            </div>
          )
        ) : (
          <div className="grid gap-4 md:grid-cols-2">
            {startups.map((st) => (
              <Card key={st.id} className="p-5 flex flex-col justify-between">
                <div>
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <h3 className="text-base font-semibold text-slate-900">{st.name}</h3>
                      <p className="text-xs text-slate-500">
                        {st.industry} • {st.location} {st.stage ? `• ${st.stage}` : ""}
                      </p>
                    </div>
                    <a
                      href={st.website}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 text-xs font-medium text-indigo-600 hover:underline"
                    >
                      Site <ExternalLink className="h-3 w-3" />
                    </a>
                  </div>
                  <p className="mt-2.5 text-sm text-slate-600">{st.description}</p>
                  <div className="mt-3 flex flex-wrap gap-1.5">
                    {st.tech_tags.map((t) => (
                      <Badge key={t}>{t}</Badge>
                    ))}
                  </div>
                </div>

                <div className="mt-4 space-y-2 border-t border-slate-100 pt-3">
                  <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                    Founders
                  </div>
                  {st.founders.map((f) => (
                    <div key={f.id} className="flex items-center justify-between gap-2">
                      <div className="min-w-0">
                        <Link
                          href={`/founders/${f.id}`}
                          className="text-xs font-semibold text-slate-900 hover:text-indigo-600"
                        >
                          {f.name}
                        </Link>
                        <span className="ml-1.5 text-xs text-slate-500">{f.designation}</span>
                      </div>
                      <Link href={`/founders/${f.id}`}>
                        <Button variant="outline" size="sm">
                          Open
                        </Button>
                      </Link>
                    </div>
                  ))}
                </div>
              </Card>
            ))}
          </div>
        )}
      </div>
    </AppShell>
  );
}
