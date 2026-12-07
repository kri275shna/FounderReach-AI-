"use client";

import { useEffect } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowRight, CheckCircle2, Compass, Mail, ShieldCheck, Sparkles } from "lucide-react";
import { getToken } from "@/lib/auth";
import { Button, Card } from "@/components/ui/primitives";

export default function HomePage() {
  const router = useRouter();

  useEffect(() => {
    if (getToken()) {
      router.replace("/dashboard");
    }
  }, [router]);

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4 sm:px-6">
          <div className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-slate-900 text-white font-semibold text-sm">
              FR
            </div>
            <span className="text-base font-semibold tracking-tight text-slate-900">
              FounderReach AI
            </span>
          </div>
          <div className="flex items-center gap-3">
            <Link href="/login">
              <Button variant="ghost">Sign in</Button>
            </Link>
            <Link href="/register">
              <Button variant="primary">Get started</Button>
            </Link>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-4 py-16 sm:px-6">
        <div className="max-w-3xl">
          <div className="inline-flex items-center gap-2 rounded-full border border-indigo-200 bg-indigo-50 px-3 py-1 text-xs font-medium text-indigo-800">
            <Sparkles className="h-3.5 w-3.5" />
            Curated Indian Startups • Explainable Matching • Zero Fabricated Contacts
          </div>
          <h1 className="mt-6 text-4xl font-bold tracking-tight text-slate-900 sm:text-5xl">
            Reach the right Indian startup founders with grounded, honest outreach.
          </h1>
          <p className="mt-4 text-lg text-slate-600">
            Upload your CV, review extracted facts, discover curated Indian startups ranked transparently against your skills and projects, generate concise founder emails, and track every outreach conversation in one CRM.
          </p>
          <div className="mt-8 flex flex-wrap gap-3">
            <Link href="/register">
              <Button size="lg" variant="primary">
                Create free account <ArrowRight className="h-4 w-4" />
              </Button>
            </Link>
            <Link href="/login">
              <Button size="lg" variant="outline">
                Sign in to workspace
              </Button>
            </Link>
          </div>
        </div>

        <div className="mt-14 grid gap-6 md:grid-cols-3">
          <Card className="p-6">
            <Compass className="h-6 w-6 text-indigo-600" />
            <h2 className="mt-4 text-base font-semibold text-slate-900">
              Explainable Indian Startup Matching
            </h2>
            <p className="mt-2 text-sm text-slate-600">
              Weighted scoring across skills, role, industry, location, projects, and interests — with transparent breakdowns and missing-skill gaps.
            </p>
          </Card>
          <Card className="p-6">
            <ShieldCheck className="h-6 w-6 text-emerald-600" />
            <h2 className="mt-4 text-base font-semibold text-slate-900">
              Source-Verified Founder Profiles
            </h2>
            <p className="mt-2 text-sm text-slate-600">
              97 curated Indian startups with clickable source links and honest 4-tier contact verification — never guessed or misrepresented.
            </p>
          </Card>
          <Card className="p-6">
            <Mail className="h-6 w-6 text-slate-900" />
            <h2 className="mt-4 text-base font-semibold text-slate-900">
              Email Studio & Outreach CRM
            </h2>
            <p className="mt-2 text-sm text-slate-600">
              Draft short, factual cold emails, safely test-send to your own inbox, and track statuses, notes, and follow-up dates.
            </p>
          </Card>
        </div>

        <div className="mt-10 flex flex-wrap items-center gap-6 text-xs text-slate-500">
          <span className="inline-flex items-center gap-1.5">
            <CheckCircle2 className="h-4 w-4 text-emerald-600" /> Zero paid AI keys required
          </span>
          <span className="inline-flex items-center gap-1.5">
            <CheckCircle2 className="h-4 w-4 text-emerald-600" /> Deterministic fallback when offline
          </span>
          <span className="inline-flex items-center gap-1.5">
            <CheckCircle2 className="h-4 w-4 text-emerald-600" /> Safe self-only test sending
          </span>
        </div>
      </main>
    </div>
  );
}
