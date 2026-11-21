import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";

import { api, ApiError } from "@/lib/api";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { Card, ErrorBanner } from "@/components/ui/Misc";
import { useAuth } from "@/hooks/useAuth";
import { changePasswordSchema, type ChangePasswordFormValues } from "@/schemas/auth";

export function ProfilePage() {
  const { user, logout } = useAuth();
  const [serverError, setServerError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<ChangePasswordFormValues>({ resolver: zodResolver(changePasswordSchema) });

  const onSubmit = async (values: ChangePasswordFormValues) => {
    setServerError(null);
    setSuccess(false);
    try {
      await api.post("/auth/change-password/", values);
      setSuccess(true);
      reset();
    } catch (err) {
      setServerError(err instanceof ApiError ? err.message : "Couldn't change your password.");
    }
  };

  return (
    <div className="flex flex-col gap-6">
      <h1 className="text-xl font-semibold text-ink-900">Profile</h1>

      <Card>
        <dl className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          <div>
            <dt className="text-xs uppercase text-ink-400">Name</dt>
            <dd className="text-sm text-ink-900">{user?.full_name}</dd>
          </div>
          <div>
            <dt className="text-xs uppercase text-ink-400">Email</dt>
            <dd className="text-sm text-ink-900">{user?.email}</dd>
          </div>
          <div>
            <dt className="text-xs uppercase text-ink-400">Referral code</dt>
            <dd className="font-mono text-sm text-ink-900">{user?.referral_code}</dd>
          </div>
          <div>
            <dt className="text-xs uppercase text-ink-400">Member since</dt>
            <dd className="text-sm text-ink-900">
              {user?.date_joined ? new Date(user.date_joined).toLocaleDateString() : "—"}
            </dd>
          </div>
        </dl>
      </Card>

      <Card>
        <p className="mb-3 font-medium text-ink-900">Change password</p>
        <form onSubmit={handleSubmit(onSubmit)} className="flex flex-col gap-3">
          {serverError && <ErrorBanner message={serverError} />}
          {success && <p className="text-sm text-brand-700">Password changed. Your other sessions were logged out.</p>}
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

      <Button variant="secondary" onClick={() => logout()}>
        Log out
      </Button>
    </div>
  );
}
