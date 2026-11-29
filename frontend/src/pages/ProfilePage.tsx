import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";

import { api, ApiError } from "@/lib/api";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { Card, ErrorBanner } from "@/components/ui/Misc";
import { useAuth } from "@/hooks/useAuth";
import {
  changePasswordSchema,
  type ChangePasswordFormValues,
} from "@/schemas/auth";

export function ProfilePage() {
  const { user, logout } = useAuth();
  const [serverError, setServerError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<ChangePasswordFormValues>({
    resolver: zodResolver(changePasswordSchema),
  });

  const onSubmit = async (values: ChangePasswordFormValues) => {
    setServerError(null);
    setSuccess(false);

    try {
      await api.post("/auth/change-password/", values);
      setSuccess(true);
      reset();
    } catch (err) {
      setServerError(
        err instanceof ApiError
          ? err.message
          : "Couldn't change your password."
      );
    }
  };

  return (
    <div className="flex flex-col gap-6">
      <div>
        <p className="text-xs font-semibold uppercase tracking-[0.2em] text-[#00d084]">
          Account settings
        </p>
        <h1 className="mt-1 text-2xl font-bold tracking-tight text-white">
          My Profile
        </h1>
        <p className="mt-1 text-sm text-[#91a198]">
          Manage your personal information and account security.
        </p>
      </div>

      <Card className="relative overflow-hidden">
        <div className="pointer-events-none absolute -right-10 -top-10 h-36 w-36 rounded-full bg-[#00d084]/10 blur-3xl" />

        <div className="relative">
          <div className="flex items-center gap-4 border-b border-[#294534] pb-5">
            <div className="flex h-14 w-14 items-center justify-center rounded-2xl border border-[#00d084]/30 bg-[#00d084]/10 text-2xl font-bold text-[#00d084]">
              {user?.full_name?.charAt(0)?.toUpperCase() || "U"}
            </div>

            <div className="min-w-0">
              <h2 className="truncate text-lg font-bold text-white">
                {user?.full_name || "User"}
              </h2>
              <p className="truncate text-sm text-[#91a198]">
                {user?.email || "—"}
              </p>
              <span className="mt-2 inline-flex rounded-full border border-[#00d084]/20 bg-[#00d084]/10 px-2.5 py-1 text-xs font-semibold text-[#00d084]">
                Member account
              </span>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-5 pt-5 sm:grid-cols-2">
            <div>
              <dt className="text-xs font-medium uppercase tracking-wider text-[#91a198]">
                Full name
              </dt>
              <dd className="mt-1 break-words text-sm font-medium text-white">
                {user?.full_name || "—"}
              </dd>
            </div>

            <div>
              <dt className="text-xs font-medium uppercase tracking-wider text-[#91a198]">
                Email address
              </dt>
              <dd className="mt-1 break-all text-sm font-medium text-white">
                {user?.email || "—"}
              </dd>
            </div>

            <div>
              <dt className="text-xs font-medium uppercase tracking-wider text-[#91a198]">
                Referral code
              </dt>
              <dd className="mt-1 break-all font-mono text-sm font-semibold text-[#e8bd55]">
                {user?.referral_code || "—"}
              </dd>
            </div>

            <div>
              <dt className="text-xs font-medium uppercase tracking-wider text-[#91a198]">
                Member since
              </dt>
              <dd className="mt-1 text-sm font-medium text-white">
                {user?.date_joined
                  ? new Date(user.date_joined).toLocaleDateString()
                  : "—"}
              </dd>
            </div>
          </div>
        </div>
      </Card>

      <Card>
        <div className="mb-5 flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl border border-[#00d084]/20 bg-[#00d084]/10 text-[#00d084]">
            <svg
              xmlns="http://www.w3.org/2000/svg"
              width="21"
              height="21"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.8"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <rect x="3" y="11" width="18" height="11" rx="2" />
              <path d="M7 11V7a5 5 0 0 1 10 0v4" />
            </svg>
          </div>

          <div>
            <h2 className="font-bold text-white">Change password</h2>
            <p className="text-xs text-[#91a198]">
              Keep your account secure with a strong password.
            </p>
          </div>
        </div>

        <form
          onSubmit={handleSubmit(onSubmit)}
          className="flex flex-col gap-4"
        >
          {serverError && <ErrorBanner message={serverError} />}

          {success && (
            <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-400">
              Password changed successfully. Your other sessions were logged out.
            </div>
          )}

          <Input
            label="Current password"
            type="password"
            error={errors.old_password?.message}
            {...register("old_password")}
          />

          <Input
            label="New password"
            type="password"
            error={errors.new_password?.message}
            {...register("new_password")}
          />

          <Input
            label="Confirm new password"
            type="password"
            error={errors.confirm_new_password?.message}
            {...register("confirm_new_password")}
          />

          <Button type="submit" isLoading={isSubmitting}>
            Change password
          </Button>
        </form>
      </Card>

      <Card className="border-red-500/20">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h2 className="font-bold text-white">Sign out</h2>
            <p className="mt-1 text-xs text-[#91a198]">
              Log out of your GUARANTY TASKS account.
            </p>
          </div>

          <Button
            variant="secondary"
            onClick={() => logout()}
            className="border border-red-500/30 text-red-400 hover:bg-red-500/10"
          >
            Log out
          </Button>
        </div>
      </Card>
    </div>
  );
}
