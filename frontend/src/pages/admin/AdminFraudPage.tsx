import { useState } from "react";
import {
  useAdminSecurityEvents,
  useResolveSecurityEvent,
} from "@/hooks/useAdmin";

function formatDate(value: string | null) {
  if (!value) return "Not available";
  const date = new Date(value);
  return Number.isNaN(date.getTime())
    ? "Not available"
    : date.toLocaleString();
}

function Metric({
  label,
  value,
  detail,
  tone,
}: {
  label: string;
  value: number;
  detail: string;
  tone: "emerald" | "gold" | "red";
}) {
  const colors = {
    emerald: "text-emerald-400 bg-emerald-400/10 border-emerald-400/20",
    gold: "text-amber-400 bg-amber-400/10 border-amber-400/20",
    red: "text-rose-400 bg-rose-400/10 border-rose-400/20",
  };

  return (
    <div className="rounded-2xl border border-white/[0.07] bg-[#101713] p-5">
      <div className="flex items-center justify-between gap-3">
        <span className="text-sm text-slate-400">{label}</span>
        <span className={`rounded-xl border px-3 py-1 text-xs ${colors[tone]}`}>
          {detail}
        </span>
      </div>
      <p className="mt-4 text-3xl font-bold tracking-tight text-white">
        {value.toLocaleString()}
      </p>
    </div>
  );
}

export function AdminFraudPage() {
  const [resolved, setResolved] = useState("false");
  const { data, isLoading, isError } = useAdminSecurityEvents(resolved);
  const resolveEvent = useResolveSecurityEvent();

  const events = data?.results ?? [];
  const unresolvedCount = events.filter((event) => !event.resolved).length;
  const resolvedCount = events.filter((event) => event.resolved).length;

  const onResolve = (eventId: string) => {
    const notes = window.prompt("Resolution notes (optional):") ?? "";
    resolveEvent.mutate({ eventId, notes });
  };

  return (
    <div className="min-h-screen space-y-7 bg-[#080d0a] pb-10 text-white">
      <section className="relative overflow-hidden rounded-3xl border border-emerald-400/20 bg-gradient-to-br from-[#123525] via-[#10251b] to-[#111711] p-6 md:p-8">
        <div className="pointer-events-none absolute -right-16 -top-20 h-64 w-64 rounded-full bg-emerald-400/10 blur-3xl" />
        <div className="relative">
          <div className="mb-4 inline-flex items-center gap-2 rounded-full border border-emerald-300/20 bg-black/20 px-3 py-1.5 text-xs font-semibold uppercase tracking-[0.18em] text-emerald-300">
            <span className="h-2 w-2 rounded-full bg-emerald-400" />
            Security Operations
          </div>
          <h1 className="text-2xl font-bold tracking-tight md:text-3xl">
            Fraud & Security Center
          </h1>
          <p className="mt-2 max-w-2xl text-sm leading-6 text-slate-300">
            Monitor suspicious activity, review risk signals and track the
            resolution of security events across Guaranty Tasks.
          </p>
          <div className="mt-6 flex flex-wrap items-center gap-3 text-xs text-slate-300">
            <span className="rounded-lg border border-white/10 bg-black/20 px-3 py-2">
              Live event monitoring
            </span>
            <span className="rounded-lg border border-white/10 bg-black/20 px-3 py-2">
              Admin security review
            </span>
          </div>
        </div>
      </section>

      <section className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <Metric
          label="Events displayed"
          value={events.length}
          detail="Current filter"
          tone="gold"
        />
        <Metric
          label="Unresolved events"
          value={unresolvedCount}
          detail="Needs attention"
          tone="red"
        />
        <Metric
          label="Resolved events"
          value={resolvedCount}
          detail="Reviewed"
          tone="emerald"
        />
      </section>

      <section className="overflow-hidden rounded-2xl border border-white/[0.07] bg-[#101713]">
        <div className="flex flex-col gap-4 border-b border-white/[0.07] p-5 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.18em] text-emerald-400">
              Threat intelligence
            </p>
            <h2 className="mt-1 text-lg font-bold">Security event register</h2>
            <p className="mt-1 text-sm text-slate-400">
              Investigate and resolve reported security events.
            </p>
          </div>

          <select
            value={resolved}
            onChange={(e) => setResolved(e.target.value)}
            className="w-full rounded-xl border border-white/10 bg-[#080d0a] px-4 py-3 text-sm text-white outline-none focus:border-emerald-500 sm:w-52"
          >
            <option value="false">Unresolved events</option>
            <option value="true">Resolved events</option>
            <option value="">All events</option>
          </select>
        </div>

        <div className="space-y-4 p-4 md:p-5">
          {isLoading && (
            <div className="flex items-center justify-center gap-3 py-14 text-sm text-slate-400">
              <span className="h-5 w-5 animate-spin rounded-full border-2 border-emerald-400/20 border-t-emerald-400" />
              Loading security events...
            </div>
          )}

          {isError && !isLoading && (
            <div className="rounded-xl border border-rose-400/20 bg-rose-400/5 p-5 text-sm text-rose-300">
              Unable to load security events. Please refresh and try again.
            </div>
          )}

          {!isLoading && !isError && events.length === 0 && (
            <div className="rounded-xl border border-dashed border-white/10 py-12 text-center">
              <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-emerald-400/10 text-2xl text-emerald-400">
                ✓
              </div>
              <h3 className="mt-4 font-semibold text-white">
                No security events found
              </h3>
              <p className="mt-1 text-sm text-slate-400">
                There are no events matching this filter.
              </p>
            </div>
          )}

          {!isLoading &&
            events.map((event) => (
              <article
                key={event.id}
                className="rounded-2xl border border-white/[0.07] bg-[#0b120e] p-4 transition-colors hover:border-emerald-400/20 md:p-5"
              >
                <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="rounded-lg border border-amber-400/20 bg-amber-400/10 px-3 py-1 text-xs font-bold text-amber-300">
                        {event.event_type.replace(/_/g, " ")}
                      </span>
                      <span
                        className={`rounded-lg px-3 py-1 text-xs font-semibold ${
                          event.resolved
                            ? "bg-emerald-400/10 text-emerald-300"
                            : "bg-rose-400/10 text-rose-300"
                        }`}
                      >
                        {event.resolved ? "Resolved" : "Unresolved"}
                      </span>
                      <span
                        className={`rounded-lg px-3 py-1 text-xs font-semibold ${
                          event.points_awarded > 0
                            ? "bg-rose-400/10 text-rose-300"
                            : "bg-slate-400/10 text-slate-300"
                        }`}
                      >
                        Risk points: {event.points_awarded > 0 ? "+" : ""}
                        {event.points_awarded}
                      </span>
                    </div>

                    <p className="mt-4 text-sm leading-6 text-slate-200">
                      {event.description}
                    </p>

                    <div className="mt-5 grid grid-cols-1 gap-3 sm:grid-cols-2">
                      <div className="rounded-xl border border-white/[0.06] bg-white/[0.02] p-3">
                        <p className="text-[11px] uppercase tracking-wider text-slate-500">
                          Associated account
                        </p>
                        <p className="mt-1 break-all text-sm font-medium text-slate-200">
                          {event.user_email ?? "No specific user"}
                        </p>
                      </div>
                      <div className="rounded-xl border border-white/[0.06] bg-white/[0.02] p-3">
                        <p className="text-[11px] uppercase tracking-wider text-slate-500">
                          IP address
                        </p>
                        <p className="mt-1 break-all font-mono text-sm text-slate-200">
                          {event.ip_address ?? "Not recorded"}
                        </p>
                      </div>
                      <div className="rounded-xl border border-white/[0.06] bg-white/[0.02] p-3">
                        <p className="text-[11px] uppercase tracking-wider text-slate-500">
                          Event reported
                        </p>
                        <p className="mt-1 text-sm text-slate-200">
                          {formatDate(event.created_at)}
                        </p>
                      </div>
                      <div className="rounded-xl border border-white/[0.06] bg-white/[0.02] p-3">
                        <p className="text-[11px] uppercase tracking-wider text-slate-500">
                          Event reference
                        </p>
                        <p className="mt-1 break-all font-mono text-xs text-slate-300">
                          {event.id}
                        </p>
                      </div>
                    </div>

                    {event.resolved && (
                      <div className="mt-4 rounded-xl border border-emerald-400/15 bg-emerald-400/[0.04] p-4">
                        <p className="text-xs font-semibold uppercase tracking-wider text-emerald-400">
                          Resolution record
                        </p>
                        <div className="mt-3 grid grid-cols-1 gap-3 sm:grid-cols-2">
                          <div>
                            <p className="text-[11px] text-slate-500">
                              Resolved by
                            </p>
                            <p className="mt-1 break-all text-sm text-slate-200">
                              {event.resolved_by ?? "Not specified"}
                            </p>
                          </div>
                          <div>
                            <p className="text-[11px] text-slate-500">
                              Resolved at
                            </p>
                            <p className="mt-1 text-sm text-slate-200">
                              {formatDate(event.resolved_at)}
                            </p>
                          </div>
                        </div>
                        {event.resolution_notes && (
                          <div className="mt-3 border-t border-white/[0.06] pt-3">
                            <p className="text-[11px] text-slate-500">
                              Resolution notes
                            </p>
                            <p className="mt-1 whitespace-pre-wrap text-sm leading-6 text-slate-300">
                              {event.resolution_notes}
                            </p>
                          </div>
                        )}
                      </div>
                    )}
                  </div>

                  {!event.resolved && (
                    <button
                      type="button"
                      onClick={() => onResolve(event.id)}
                      disabled={resolveEvent.isPending}
                      className="shrink-0 rounded-xl border border-emerald-400/25 bg-emerald-400/10 px-5 py-3 text-sm font-semibold text-emerald-300 transition-colors hover:bg-emerald-400/20 disabled:cursor-not-allowed disabled:opacity-50"
                    >
                      {resolveEvent.isPending ? "Processing..." : "Resolve event"}
                    </button>
                  )}
                </div>
              </article>
            ))}
        </div>
      </section>

      <p className="text-center text-xs text-slate-500">
        Guaranty Tasks · Security & Fraud Administration
      </p>
    </div>
  );
}
