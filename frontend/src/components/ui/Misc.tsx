import type { ReactNode } from "react";

export function Card({ children, className = "" }: { children: ReactNode; className?: string }) {
  return <div className={`rounded-xl border border-ink-100 bg-white p-5 shadow-sm ${className}`}>{children}</div>;
}

const badgeTones: Record<string, string> = {
  neutral: "bg-ink-100 text-ink-700",
  success: "bg-brand-100 text-brand-800",
  warning: "bg-amber-100 text-amber-800",
  danger: "bg-red-100 text-red-700",
  info: "bg-sky-100 text-sky-800",
};

export function Badge({ children, tone = "neutral" }: { children: ReactNode; tone?: keyof typeof badgeTones }) {
  return (
    <span className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ${badgeTones[tone]}`}>
      {children}
    </span>
  );
}

export function statusTone(status: string): keyof typeof badgeTones {
  const success = ["ACTIVE", "APPROVED", "REWARDED", "PAID", "RESOLVED"];
  const danger = ["REJECTED", "SUSPENDED", "CANCELLED", "BLOCKED", "HIGH_RISK", "RESTRICTED"];
  const warning = ["PENDING", "UNDER_REVIEW", "PROCESSING", "PENDING_VERIFICATION", "REVIEW"];
  if (success.includes(status)) return "success";
  if (danger.includes(status)) return "danger";
  if (warning.includes(status)) return "warning";
  return "neutral";
}

export function Spinner({ className = "" }: { className?: string }) {
  return (
    <div
      className={`h-6 w-6 animate-spin rounded-full border-2 border-ink-300 border-t-brand-600 ${className}`}
      role="status"
      aria-label="Loading"
    />
  );
}

export function EmptyState({ title, description }: { title: string; description?: string }) {
  return (
    <div className="flex flex-col items-center justify-center gap-1 rounded-xl border border-dashed border-ink-200 py-12 text-center">
      <p className="text-sm font-medium text-ink-600">{title}</p>
      {description && <p className="text-sm text-ink-400">{description}</p>}
    </div>
  );
}

export function ErrorBanner({ message }: { message: string }) {
  return (
    <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">{message}</div>
  );
}
