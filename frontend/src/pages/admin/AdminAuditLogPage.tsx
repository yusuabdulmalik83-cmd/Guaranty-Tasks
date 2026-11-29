import { useState } from "react";
import { Card, EmptyState, Spinner } from "@/components/ui/Misc";
import { useAdminAuditLogs } from "@/hooks/useAdmin";

export function AdminAuditLogPage() {
  const { data, isLoading, isError } = useAdminAuditLogs();
  const [expanded, setExpanded] = useState<string[]>([]);
  const entries = data?.results ?? [];

  const toggleMetadata = (id: string) => {
    setExpanded((current) =>
      current.includes(id)
        ? current.filter((item) => item !== id)
        : [...current, id]
    );
  };

  const formatDate = (value: string) => {
    const date = new Date(value);
    return Number.isNaN(date.getTime())
      ? value
      : date.toLocaleString();
  };

  return (
    <div className="flex flex-col gap-6">
      <section className="relative overflow-hidden rounded-3xl border border-[#176344] bg-gradient-to-br from-[#10291d] via-[#0b1711] to-[#11140e] p-5 sm:p-7">
        <div className="pointer-events-none absolute -right-12 -top-16 h-56 w-56 rounded-full bg-[#00d084]/10 blur-3xl" />
        <div className="relative">
          <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-[0.22em] text-[#e8bd55]">
            <span className="h-2 w-2 rounded-full bg-[#00d084]" />
            System monitoring
          </div>
          <h1 className="mt-3 text-2xl font-black tracking-tight text-white sm:text-3xl">
            Audit Activity
          </h1>
          <p className="mt-2 max-w-xl text-sm leading-6 text-[#a5b8ac]">
            A transparent record of administrative actions and important
            platform activities. Review who performed an action, its target,
            source IP and supporting metadata.
          </p>
          <div className="mt-6 flex flex-wrap gap-3">
            <div className="rounded-2xl border border-[#28533d] bg-black/20 px-4 py-3">
              <p className="text-[10px] font-bold uppercase tracking-wider text-[#91a198]">
                Records loaded
              </p>
              <p className="mt-1 text-2xl font-black tabular-nums text-[#00d084]">
                {entries.length}
              </p>
            </div>
            <div className="rounded-2xl border border-[#28533d] bg-black/20 px-4 py-3">
              <p className="text-[10px] font-bold uppercase tracking-wider text-[#91a198]">
                Expanded details
              </p>
              <p className="mt-1 text-2xl font-black tabular-nums text-[#e8bd55]">
                {expanded.length}
              </p>
            </div>
          </div>
        </div>
      </section>

      <div className="flex flex-col gap-1">
        <h2 className="text-lg font-bold text-white">Activity history</h2>
        <p className="text-xs text-[#91a198]">
          Administrative activity and system audit trail.
        </p>
      </div>

      {isLoading ? (
        <div className="flex justify-center py-16">
          <Spinner />
        </div>
      ) : isError ? (
        <Card className="!border-red-900/50 !bg-red-950/20 !p-5">
          <p className="font-semibold text-red-300">
            Unable to load audit records
          </p>
          <p className="mt-1 text-sm text-[#b7a5a5]">
            Please check your connection and try again.
          </p>
        </Card>
      ) : entries.length > 0 ? (
        <div className="flex flex-col gap-3">
          {entries.map((entry) => {
            const hasMetadata =
              entry.metadata && Object.keys(entry.metadata).length > 0;
            const isExpanded = expanded.includes(entry.id);

            return (
              <Card
                key={entry.id}
                className="!border-[#263b2e] !bg-[#0d1510] !p-4 sm:!p-5"
              >
                <div className="flex flex-col gap-4">
                  <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
                    <div className="flex min-w-0 items-start gap-3">
                      <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border border-[#176344] bg-[#00d084]/10 text-sm font-black text-[#00d084]">
                        A
                      </div>
                      <div className="min-w-0">
                        <p className="break-all font-mono text-sm font-bold text-white">
                          {entry.action}
                        </p>
                        <p className="mt-1 text-xs text-[#91a198]">
                          Audit event
                        </p>
                      </div>
                    </div>
                    <div className="sm:text-right">
                      <p className="text-[10px] font-bold uppercase tracking-wider text-[#718078]">
                        Recorded at
                      </p>
                      <p className="mt-1 text-xs text-[#c2d0c7]">
                        {formatDate(entry.created_at)}
                      </p>
                    </div>
                  </div>

                  <div className="grid gap-3 sm:grid-cols-2">
                    <div className="rounded-xl border border-[#263b2e] bg-[#080e0b] p-3">
                      <p className="text-[10px] font-bold uppercase tracking-wider text-[#718078]">
                        Actor
                      </p>
                      <p className="mt-2 break-all text-sm font-medium text-[#e5eee8]">
                        {entry.actor_email || "System"}
                      </p>
                      <p className="mt-1 break-all text-[11px] text-[#718078]">
                        Actor ID: {entry.actor || "System"}
                      </p>
                    </div>

                    <div className="rounded-xl border border-[#263b2e] bg-[#080e0b] p-3">
                      <p className="text-[10px] font-bold uppercase tracking-wider text-[#718078]">
                        Target
                      </p>
                      <p className="mt-2 break-all text-sm font-medium text-[#e5eee8]">
                        {entry.target_type}
                      </p>
                      <p className="mt-1 break-all text-[11px] text-[#91a198]">
                        ID: {entry.target_id}
                      </p>
                    </div>

                    <div className="rounded-xl border border-[#263b2e] bg-[#080e0b] p-3 sm:col-span-2">
                      <p className="text-[10px] font-bold uppercase tracking-wider text-[#718078]">
                        Source IP address
                      </p>
                      <p className="mt-2 break-all font-mono text-sm text-[#c2d0c7]">
                        {entry.ip_address || "Not recorded"}
                      </p>
                    </div>
                  </div>

                  {hasMetadata && (
                    <div className="border-t border-[#263b2e] pt-3">
                      <button
                        type="button"
                        onClick={() => toggleMetadata(entry.id)}
                        className="flex w-full items-center justify-between rounded-xl border border-[#28533d] bg-[#102219] px-4 py-3 text-left text-xs font-bold text-[#00d084] transition hover:border-[#00d084] hover:bg-[#143021]"
                      >
                        <span>
                          {isExpanded ? "Hide metadata" : "View metadata"}
                        </span>
                        <span className="text-base">
                          {isExpanded ? "−" : "+"}
                        </span>
                      </button>
                      {isExpanded && (
                        <pre className="mt-3 max-h-80 overflow-auto rounded-xl border border-[#263b2e] bg-[#070c09] p-4 text-xs leading-5 text-[#a9c5b5]">
                          {JSON.stringify(entry.metadata, null, 2)}
                        </pre>
                      )}
                    </div>
                  )}
                </div>
              </Card>
            );
          })}
        </div>
      ) : (
        <EmptyState
          title="No audit log entries yet"
          description="Administrative and system activities will appear here."
        />
      )}
    </div>
  );
}
