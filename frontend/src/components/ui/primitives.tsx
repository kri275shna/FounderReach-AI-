import React from "react";
import { AlertCircle, CheckCircle2, Info, ShieldCheck, ShieldQuestion, ShieldAlert } from "lucide-react";
import { cn } from "@/lib/utils";
import type { EmailVerificationStatus, OutreachStatus } from "@/lib/types";

export function Card({
  className,
  children,
}: {
  className?: string;
  children: React.ReactNode;
}) {
  return (
    <div
      className={cn(
        "rounded-xl border border-slate-200 bg-white shadow-sm",
        className
      )}
    >
      {children}
    </div>
  );
}

export function Button({
  variant = "primary",
  size = "md",
  className,
  children,
  ...props
}: React.ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: "primary" | "secondary" | "outline" | "ghost" | "danger";
  size?: "sm" | "md" | "lg";
}) {
  const variants = {
    primary: "bg-slate-900 text-white hover:bg-slate-800 disabled:bg-slate-300",
    secondary: "bg-indigo-600 text-white hover:bg-indigo-700 disabled:bg-indigo-300",
    outline: "border border-slate-200 bg-white text-slate-700 hover:bg-slate-50",
    ghost: "text-slate-600 hover:bg-slate-100 hover:text-slate-900",
    danger: "bg-rose-600 text-white hover:bg-rose-700",
  };
  const sizes = {
    sm: "h-8 px-3 text-xs",
    md: "h-9 px-4 text-sm",
    lg: "h-11 px-5 text-sm",
  };
  return (
    <button
      className={cn(
        "inline-flex items-center justify-center gap-2 rounded-lg font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 disabled:cursor-not-allowed",
        variants[variant],
        sizes[size],
        className
      )}
      {...props}
    >
      {children}
    </button>
  );
}

export function Input({
  className,
  ...props
}: React.InputHTMLAttributes<HTMLInputElement>) {
  return (
    <input
      className={cn(
        "h-9 w-full rounded-lg border border-slate-200 bg-white px-3 text-sm text-slate-900 placeholder:text-slate-400 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20",
        className
      )}
      {...props}
    />
  );
}

export function Textarea({
  className,
  ...props
}: React.TextareaHTMLAttributes<HTMLTextAreaElement>) {
  return (
    <textarea
      className={cn(
        "w-full rounded-lg border border-slate-200 bg-white p-3 text-sm text-slate-900 placeholder:text-slate-400 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20",
        className
      )}
      {...props}
    />
  );
}

export function Badge({
  className,
  children,
}: {
  className?: string;
  children: React.ReactNode;
}) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-full border border-slate-200 bg-slate-50 px-2.5 py-0.5 text-xs font-medium text-slate-700",
        className
      )}
    >
      {children}
    </span>
  );
}

export function AlertBanner({
  variant = "info",
  message,
  className,
}: {
  variant?: "info" | "success" | "error" | "warning";
  message: string;
  className?: string;
}) {
  const styles = {
    info: "border-indigo-200 bg-indigo-50 text-indigo-900",
    success: "border-emerald-200 bg-emerald-50 text-emerald-900",
    error: "border-rose-200 bg-rose-50 text-rose-900",
    warning: "border-amber-200 bg-amber-50 text-amber-900",
  };
  const Icon = variant === "success" ? CheckCircle2 : variant === "error" ? AlertCircle : Info;
  return (
    <div className={cn("flex items-start gap-2.5 rounded-lg border p-3 text-sm", styles[variant], className)}>
      <Icon className="mt-0.5 h-4 w-4 shrink-0" />
      <span>{message}</span>
    </div>
  );
}

export function VerificationBadge({ status }: { status: EmailVerificationStatus }) {
  const map: Record<
    EmailVerificationStatus,
    { label: string; classes: string; icon: React.ReactNode }
  > = {
    publicly_listed: {
      label: "Publicly Listed",
      classes: "border-emerald-200 bg-emerald-50 text-emerald-800",
      icon: <ShieldCheck className="h-3.5 w-3.5" />,
    },
    independently_verified: {
      label: "Independently Verified",
      classes: "border-blue-200 bg-blue-50 text-blue-800",
      icon: <ShieldCheck className="h-3.5 w-3.5" />,
    },
    unverified_candidate: {
      label: "Unverified Candidate",
      classes: "border-amber-200 bg-amber-50 text-amber-800",
      icon: <ShieldAlert className="h-3.5 w-3.5" />,
    },
    unavailable: {
      label: "Email Unavailable",
      classes: "border-slate-200 bg-slate-100 text-slate-600",
      icon: <ShieldQuestion className="h-3.5 w-3.5" />,
    },
  };
  const cfg = map[status] || map.unavailable;
  return (
    <Badge className={cfg.classes}>
      {cfg.icon}
      {cfg.label}
    </Badge>
  );
}

export function OutreachStatusBadge({ status }: { status: OutreachStatus }) {
  const map: Record<OutreachStatus, string> = {
    Draft: "border-slate-200 bg-slate-100 text-slate-700",
    Approved: "border-indigo-200 bg-indigo-50 text-indigo-700",
    "Test Sent": "border-sky-200 bg-sky-50 text-sky-700",
    Replied: "border-emerald-200 bg-emerald-50 text-emerald-700",
    "Follow-up": "border-amber-200 bg-amber-50 text-amber-700",
    Closed: "border-rose-200 bg-rose-50 text-rose-700",
  };
  return <Badge className={map[status]}>{status}</Badge>;
}

export function Skeleton({ className }: { className?: string }) {
  return <div className={cn("animate-pulse rounded-lg bg-slate-200/70", className)} />;
}
