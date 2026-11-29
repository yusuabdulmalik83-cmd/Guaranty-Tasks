import type { ReactNode } from "react";

export function Card({
  children,
  className = "",
}: {
  children: ReactNode;
  className?: string;
}) {
  return (
    <div
      className={`gt-card ${className}`}
    >
      {children}
    </div>
  );
}

const badgeTones: Record<string, string> = {
  neutral: "border border-[#34463b] bg-[#1b2921] text-[#b8c9bf]",
  success: "border border-emerald-500/30 bg-emerald-500/10 text-emerald-400",
  warning: "border border-amber-500/30 bg-amber-500/10 text-amber-400",
  danger: "border border-red-500/30 bg-red-500/10 text-red-400",
  info: "border border-sky-500/30 bg-sky-500/10 text-sky-400",
};

export function Badge({
  children,
  tone = "neutral",
}: {
  children: ReactNode;
  tone?: keyof typeof badgeTones;
}) {
  return (
    <span
      className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ${badgeTones[tone]}`}
    >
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
      className={`h-6 w-6 animate-spin rounded-full border-2 border-[#294534] border-t-[#00d084] ${className}`}
      role="status"
      aria-label="Loading"
    />
  );
}

export function EmptyState({
  title,
  description,
}: {
  title: string;
  description?: string;
}) {
  return (
    <div className="flex flex-col items-center justify-center gap-1 rounded-xl border border-dashed border-[#294534] bg-[#101713] py-12 text-center">
      <p className="text-sm font-medium text-[#e5eee8]">{title}</p>
      {description && (
        <p className="text-sm text-[#91a198]">{description}</p>
      )}
    </div>
  );
}

export function ErrorBanner({ message }: { message: string }) {
  return (
    <div className="rounded-xl border border-red-500/30 bg-red-500/10 px-4 py-3 text-sm text-red-400">
      {message}
    </div>
  );
}
