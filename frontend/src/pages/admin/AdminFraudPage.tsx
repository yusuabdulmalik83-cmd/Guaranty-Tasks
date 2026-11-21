import { useState } from "react";

import { Badge, Card, EmptyState, Spinner } from "@/components/ui/Misc";
import { Button } from "@/components/ui/Button";
import { Select } from "@/components/ui/FormControls";
import { useAdminSecurityEvents, useResolveSecurityEvent } from "@/hooks/useAdmin";

export function AdminFraudPage() {
  const [resolved, setResolved] = useState("false");
  const { data, isLoading } = useAdminSecurityEvents(resolved);
  const resolveEvent = useResolveSecurityEvent();

  const onResolve = (eventId: string) => {
    const notes = window.prompt("Resolution notes (optional):") ?? "";
    resolveEvent.mutate({ eventId, notes });
  };

  return (
    <div className="flex flex-col gap-4">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold text-ink-900">Fraud & Security</h1>
        <Select value={resolved} onChange={(e) => setResolved(e.target.value)} className="w-48">
          <option value="false">Unresolved</option>
          <option value="true">Resolved</option>
          <option value="">All</option>
        </Select>
      </div>

      {isLoading ? (
        <Spinner />
      ) : data && data.results.length > 0 ? (
        <div className="flex flex-col gap-2">
          {data.results.map((event) => (
            <Card key={event.id}>
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <div className="flex items-center gap-2">
                    <Badge tone="warning">{event.event_type}</Badge>
                    <Badge tone={event.points_awarded >= 0 ? "danger" : "success"}>
                      {event.points_awarded >= 0 ? "+" : ""}
                      {event.points_awarded} pts
                    </Badge>
                  </div>
                  <p className="mt-1 text-sm text-ink-700">{event.description}</p>
                  <p className="text-xs text-ink-400">
                    {event.user_email ?? "No specific user"} · {new Date(event.created_at).toLocaleString()}
                  </p>
                </div>
                {!event.resolved && (
                  <Button variant="secondary" onClick={() => onResolve(event.id)}>
                    Resolve
                  </Button>
                )}
              </div>
            </Card>
          ))}
        </div>
      ) : (
        <EmptyState title="Nothing here" />
      )}
    </div>
  );
}
