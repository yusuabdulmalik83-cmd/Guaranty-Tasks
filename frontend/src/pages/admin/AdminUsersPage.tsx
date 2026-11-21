import { useState } from "react";

import { Badge, Card, Spinner, statusTone } from "@/components/ui/Misc";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { Select } from "@/components/ui/FormControls";
import { useAssignRole, useAdminUsers, useReactivateUser, useSuspendUser } from "@/hooks/useAdmin";
import { useAuth } from "@/hooks/useAuth";
import type { AdminRole } from "@/types";

const ROLE_OPTIONS: Exclude<AdminRole, null>[] = ["SUPER_ADMIN", "ADMIN", "MODERATOR", "FINANCE", "SUPPORT"];

export function AdminUsersPage() {
  const { user: currentUser } = useAuth();
  const [search, setSearch] = useState("");
  const { data, isLoading } = useAdminUsers(search);
  const suspendUser = useSuspendUser();
  const reactivateUser = useReactivateUser();
  const assignRole = useAssignRole();
  const isSuperAdmin = currentUser?.admin_role === "SUPER_ADMIN";

  const onSuspend = (userId: string) => {
    const reason = window.prompt("Reason for suspension:");
    if (reason) suspendUser.mutate({ userId, reason });
  };

  return (
    <div className="flex flex-col gap-4">
      <h1 className="text-xl font-semibold text-ink-900">Users</h1>
      <Input placeholder="Search by email, name, or referral code" value={search} onChange={(e) => setSearch(e.target.value)} />

      {isLoading ? (
        <Spinner />
      ) : (
        <div className="flex flex-col gap-2">
          {data?.results.map((u) => (
            <Card key={u.id}>
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <p className="font-medium text-ink-900">{u.full_name}</p>
                  <p className="text-sm text-ink-500">{u.email}</p>
                  <div className="mt-1 flex gap-2">
                    <Badge tone={statusTone(u.status)}>{u.status}</Badge>
                    {u.admin_role && <Badge tone="info">{u.admin_role}</Badge>}
                    <Badge tone={statusTone(u.risk_level)}>{u.risk_level}</Badge>
                  </div>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  {u.status === "SUSPENDED" ? (
                    <Button variant="secondary" onClick={() => reactivateUser.mutate(u.id)}>
                      Reactivate
                    </Button>
                  ) : (
                    <Button variant="danger" onClick={() => onSuspend(u.id)} disabled={u.id === currentUser?.id}>
                      Suspend
                    </Button>
                  )}
                  {isSuperAdmin && u.id !== currentUser?.id && (
                    <Select
                      value={u.admin_role ?? ""}
                      onChange={(e) =>
                        assignRole.mutate({ userId: u.id, adminRole: e.target.value || null })
                      }
                    >
                      <option value="">No role</option>
                      {ROLE_OPTIONS.map((role) => (
                        <option key={role} value={role}>
                          {role}
                        </option>
                      ))}
                    </Select>
                  )}
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
