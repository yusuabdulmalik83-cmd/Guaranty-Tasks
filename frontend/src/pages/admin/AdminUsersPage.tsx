import { useState } from "react";

import { Badge, Card, Spinner, statusTone } from "@/components/ui/Misc";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { Select } from "@/components/ui/FormControls";
import {
  useAssignRole,
  useAdminUsers,
  useReactivateUser,
  useSuspendUser,
} from "@/hooks/useAdmin";
import { useAuth } from "@/hooks/useAuth";
import type { AdminRole } from "@/types";

const ROLE_OPTIONS: Exclude<AdminRole, null>[] = [
  "SUPER_ADMIN",
  "ADMIN",
  "MODERATOR",
  "FINANCE",
  "SUPPORT",
];

function UserMetric({
  label,
  value,
  icon,
  tone,
}: {
  label: string;
  value: number;
  icon: string;
  tone: "emerald" | "gold" | "red";
}) {
  const styles = {
    emerald: "border-emerald-400/20 bg-emerald-400/10 text-emerald-400",
    gold: "border-amber-300/20 bg-amber-300/10 text-amber-300",
    red: "border-rose-400/20 bg-rose-400/10 text-rose-400",
  };

  return (
    <div className="rounded-2xl border border-white/[0.07] bg-[#101713] p-4 sm:p-5">
      <div className="flex items-center justify-between gap-2">
        <span className="text-[11px] font-medium text-[#91a198] sm:text-xs">
          {label}
        </span>
        <span className={`flex h-9 w-9 items-center justify-center rounded-xl border text-base ${styles[tone]}`}>
          {icon}
        </span>
      </div>
      <p className="mt-3 text-2xl font-black text-white sm:text-3xl">{value}</p>
      <div className="mt-3 h-1 w-full overflow-hidden rounded-full bg-white/[0.06]">
        <div className={`h-full w-1/2 rounded-full ${tone === "emerald" ? "bg-emerald-400" : tone === "gold" ? "bg-amber-300" : "bg-rose-400"}`} />
      </div>
    </div>
  );
}

export function AdminUsersPage() {
  const { user: currentUser } = useAuth();
  const [search, setSearch] = useState("");

  const { data, isLoading } = useAdminUsers(search);
  const suspendUser = useSuspendUser();
  const reactivateUser = useReactivateUser();
  const assignRole = useAssignRole();

  const isSuperAdmin = currentUser?.admin_role === "SUPER_ADMIN";
  const users = data?.results ?? [];

  const activeCount = users.filter((u) => u.status === "ACTIVE").length;
  const suspendedCount = users.filter((u) => u.status === "SUSPENDED").length;
  const verifiedCount = users.filter((u) => u.is_email_verified).length;

  const onSuspend = (userId: string) => {
    const reason = window.prompt("Reason for suspension:");
    if (reason) suspendUser.mutate({ userId, reason });
  };

  return (
    <div className="mx-auto flex w-full max-w-[1500px] flex-col gap-6 pb-8">
      <header className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <span className="h-1.5 w-1.5 rounded-full bg-emerald-400 shadow-[0_0_8px_#34d399]" />
            <p className="text-[10px] font-bold uppercase tracking-[0.22em] text-emerald-400">
              Administration / Users
            </p>
          </div>
          <h1 className="mt-2 text-2xl font-black tracking-tight text-white sm:text-3xl">
            User Management<span className="text-emerald-400">.</span>
          </h1>
          <p className="mt-1 text-xs text-[#849188] sm:text-sm">
            Manage accounts, administrator access and user security.
          </p>
        </div>
        <div className="flex items-center gap-2 rounded-xl border border-amber-300/20 bg-amber-300/[0.07] px-3 py-2.5">
          <span className="text-amber-300">✦</span>
          <span className="text-[10px] font-extrabold tracking-wider text-amber-200">
            USER CONTROL
          </span>
        </div>
      </header>

      <section className="relative overflow-hidden rounded-3xl border border-emerald-400/20 bg-[#0d2118] p-5 sm:p-7">
        <div className="pointer-events-none absolute -right-12 -top-20 h-64 w-64 rounded-full border-[35px] border-emerald-400/[0.05]" />
        <div className="relative flex flex-wrap items-center justify-between gap-5">
          <div>
            <p className="text-[10px] font-bold uppercase tracking-[0.2em] text-emerald-300/70">
              Platform directory
            </p>
            <h2 className="mt-2 text-3xl font-black text-white sm:text-4xl">
              {users.length}
            </h2>
            <p className="mt-1 text-xs text-emerald-100/55">
              Accounts in the current results
            </p>
          </div>
          <div className="rounded-2xl border border-white/10 bg-black/20 px-5 py-4">
            <p className="text-[10px] font-semibold tracking-wider text-emerald-100/50">
              ACCESS MANAGEMENT
            </p>
            <p className="mt-2 text-sm font-bold text-amber-200">SECURE CONTROL ✦</p>
          </div>
        </div>
      </section>

      <section className="grid grid-cols-2 gap-3 xl:grid-cols-4">
        <UserMetric label="Users found" value={users.length} icon="♙" tone="emerald" />
        <UserMetric label="Active accounts" value={activeCount} icon="✓" tone="emerald" />
        <UserMetric label="Suspended accounts" value={suspendedCount} icon="⊘" tone="red" />
        <UserMetric label="Email verified" value={verifiedCount} icon="✉" tone="gold" />
      </section>

      <section className="rounded-2xl border border-white/[0.07] bg-[#101713] p-4 sm:p-5">
        <div className="mb-3 flex items-center justify-between gap-3">
          <div>
            <h2 className="text-sm font-bold text-white">Find platform users</h2>
            <p className="mt-1 text-[11px] text-[#849188]">
              Search by name, email or referral code.
            </p>
          </div>
          <span className="text-lg text-emerald-400">⌕</span>
        </div>
        <Input
          placeholder="Search users..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
      </section>

      <section>
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-base font-bold text-white">Platform accounts</h2>
            <p className="mt-1 text-[11px] text-[#849188]">
              Account status, security profile and permissions
            </p>
          </div>
          <span className="rounded-lg border border-emerald-400/20 bg-emerald-400/[0.07] px-3 py-2 text-[10px] font-bold text-emerald-300">
            {users.length} RESULTS
          </span>
        </div>

        {isLoading ? (
          <div className="flex min-h-52 items-center justify-center rounded-2xl border border-white/[0.07] bg-[#101713]">
            <Spinner />
          </div>
        ) : users.length === 0 ? (
          <div className="rounded-2xl border border-white/[0.07] bg-[#101713] px-5 py-12 text-center">
            <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl border border-emerald-400/20 bg-emerald-400/10 text-2xl text-emerald-400">
              ⌕
            </div>
            <p className="mt-4 font-bold text-white">No users found</p>
            <p className="mt-1 text-xs text-[#849188]">
              Try another name, email or referral code.
            </p>
          </div>
        ) : (
          <div className="grid gap-3">
            {users.map((u) => (
              <article
                key={u.id}
                className="overflow-hidden rounded-2xl border border-white/[0.07] bg-[#101713] transition duration-200 hover:border-emerald-400/25"
              >
                <div className="p-4 sm:p-5">
                  <div className="flex flex-wrap items-start justify-between gap-4">
                    <div className="flex min-w-0 items-center gap-3">
                      <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl border border-emerald-400/20 bg-emerald-400/10 text-lg font-black text-emerald-400">
                        {(u.full_name || u.email || "U").charAt(0).toUpperCase()}
                      </div>
                      <div className="min-w-0">
                        <p className="break-words text-sm font-bold text-white sm:text-base">
                          {u.full_name || "Unnamed user"}
                        </p>
                        <p className="mt-1 break-all text-xs text-[#91a198]">
                          {u.email}
                        </p>
                        <p className="mt-1 text-[10px] text-[#68776e]">
                          ID: {u.id}
                        </p>
                      </div>
                    </div>
                    <div className="flex flex-wrap gap-2">
                      <Badge tone={statusTone(u.status)}>{u.status}</Badge>
                      {u.admin_role && (
                        <Badge tone="info">{u.admin_role}</Badge>
                      )}
                    </div>
                  </div>

                  <div className="mt-4 flex flex-wrap gap-2 border-t border-white/[0.06] pt-4">
                    <Badge tone={statusTone(u.risk_level)}>
                      Risk: {u.risk_level}
                    </Badge>
                    <Badge tone={u.is_email_verified ? "success" : "warning"}>
                      {u.is_email_verified ? "Email verified" : "Unverified"}
                    </Badge>
                  </div>

                  <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-3">
                    <div className="rounded-xl border border-white/[0.06] bg-black/20 p-3">
                      <p className="text-[10px] text-[#849188]">Risk score</p>
                      <p className="mt-1 text-lg font-bold text-white">{u.risk_score}</p>
                    </div>
                    <div className="rounded-xl border border-white/[0.06] bg-black/20 p-3">
                      <p className="text-[10px] text-[#849188]">Referral code</p>
                      <p className="mt-1 break-all text-xs font-bold text-emerald-400">
                        {u.referral_code || "N/A"}
                      </p>
                    </div>
                    <div className="col-span-2 rounded-xl border border-white/[0.06] bg-black/20 p-3 sm:col-span-1">
                      <p className="text-[10px] text-[#849188]">Joined platform</p>
                      <p className="mt-1 text-sm font-semibold text-white">
                        {u.date_joined
                          ? new Date(u.date_joined).toLocaleDateString()
                          : "N/A"}
                      </p>
                    </div>
                  </div>

                  <div className="mt-4 flex flex-col gap-3 border-t border-white/[0.07] pt-4 sm:flex-row sm:items-center sm:justify-between">
                    <div className="flex flex-wrap items-center gap-2">
                      {u.status === "SUSPENDED" ? (
                        <Button
                          variant="secondary"
                          onClick={() => reactivateUser.mutate(u.id)}
                        >
                          Reactivate account
                        </Button>
                      ) : (
                        <Button
                          variant="danger"
                          onClick={() => onSuspend(u.id)}
                          disabled={u.id === currentUser?.id}
                        >
                          Suspend account
                        </Button>
                      )}
                      {u.id === currentUser?.id && (
                        <span className="text-[10px] text-[#849188]">Your account</span>
                      )}
                    </div>

                    {isSuperAdmin && u.id !== currentUser?.id && (
                      <div className="w-full sm:max-w-[250px]">
                        <p className="mb-2 text-[10px] font-semibold uppercase tracking-wider text-amber-200/70">
                          Administrator role
                        </p>
                        <Select
                          value={u.admin_role ?? ""}
                          onChange={(e) =>
                            assignRole.mutate({
                              userId: u.id,
                              adminRole: e.target.value || null,
                            })
                          }
                        >
                          <option value="">No role</option>
                          {ROLE_OPTIONS.map((role) => (
                            <option key={role} value={role}>
                              {role}
                            </option>
                          ))}
                        </Select>
                      </div>
                    )}
                  </div>
                </div>
              </article>
            ))}
          </div>
        )}
      </section>

      <footer className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-amber-300/15 bg-[#111711] px-5 py-4">
        <div>
          <p className="text-xs font-bold text-white">
            GUARANTY TASKS <span className="text-amber-300">✦</span>
          </p>
          <p className="mt-1 text-[10px] text-[#78877e]">
            User access, account security and administration
          </p>
        </div>
        <span className="text-[9px] font-bold tracking-[0.15em] text-emerald-300">
          USER CONTROL CENTER
        </span>
      </footer>
    </div>
  );
}
