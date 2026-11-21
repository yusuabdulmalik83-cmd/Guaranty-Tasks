import { Card, EmptyState, Spinner } from "@/components/ui/Misc";
import { useAdminAuditLogs } from "@/hooks/useAdmin";

export function AdminAuditLogPage() {
  const { data, isLoading } = useAdminAuditLogs();

  return (
    <div className="flex flex-col gap-4">
      <h1 className="text-xl font-semibold text-ink-900">Audit Logs</h1>

      {isLoading ? (
        <Spinner />
      ) : data && data.results.length > 0 ? (
        <div className="flex flex-col gap-2">
          {data.results.map((entry) => (
            <Card key={entry.id}>
              <div className="flex items-center justify-between">
                <p className="font-mono text-sm font-medium text-ink-900">{entry.action}</p>
                <p className="text-xs text-ink-400">{new Date(entry.created_at).toLocaleString()}</p>
              </div>
              <p className="text-sm text-ink-500">
                {entry.actor_email ?? "System"} → {entry.target_type} {entry.target_id}
              </p>
              {Object.keys(entry.metadata).length > 0 && (
                <pre className="mt-2 overflow-x-auto rounded bg-ink-50 p-2 text-xs text-ink-600">
                  {JSON.stringify(entry.metadata, null, 2)}
                </pre>
              )}
            </Card>
          ))}
        </div>
      ) : (
        <EmptyState title="No audit log entries yet" />
      )}
    </div>
  );
}
