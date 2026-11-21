import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { useNavigate } from "react-router-dom";

import { api, ApiError } from "@/lib/api";
import { AuthLayout } from "@/components/layout/AuthLayout";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { ErrorBanner } from "@/components/ui/Misc";
import {
  forgotPasswordSchema,
  resetPasswordSchema,
  type ForgotPasswordFormValues,
  type ResetPasswordFormValues,
} from "@/schemas/auth";

export function ForgotPasswordPage() {
  const navigate = useNavigate();
  const [message, setMessage] = useState<string | null>(null);
  const [serverError, setServerError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    getValues,
    formState: { errors, isSubmitting },
  } = useForm<ForgotPasswordFormValues>({ resolver: zodResolver(forgotPasswordSchema) });

  const onSubmit = async (values: ForgotPasswordFormValues) => {
    setServerError(null);
    try {
      const data = await api.post<{ message: string }>("/auth/forgot-password/", values);
      setMessage(data.message);
    } catch (err) {
      setServerError(err instanceof ApiError ? err.message : "Something went wrong.");
    }
  };

  return (
    <AuthLayout title="Forgot your password?" subtitle="We'll send you a reset code.">
      <form onSubmit={handleSubmit(onSubmit)} className="flex flex-col gap-4">
        {serverError && <ErrorBanner message={serverError} />}
        {message && <p className="text-sm text-brand-700">{message}</p>}
        <Input label="Email" type="email" error={errors.email?.message} {...register("email")} />
        <Button type="submit" isLoading={isSubmitting} className="w-full">
          Send reset code
        </Button>
        {message && (
          <Button
            type="button"
            variant="secondary"
            className="w-full"
            onClick={() => navigate("/reset-password", { state: { email: getValues("email") } })}
          >
            I have a code
          </Button>
        )}
      </form>
    </AuthLayout>
  );
}

export function ResetPasswordPage() {
  const navigate = useNavigate();
  const [serverError, setServerError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<ResetPasswordFormValues>({ resolver: zodResolver(resetPasswordSchema) });

  const onSubmit = async (values: ResetPasswordFormValues) => {
    setServerError(null);
    try {
      await api.post("/auth/reset-password/", values);
      setSuccess(true);
      setTimeout(() => navigate("/login"), 1500);
    } catch (err) {
      setServerError(err instanceof ApiError ? err.message : "Something went wrong.");
    }
  };

  return (
    <AuthLayout title="Reset your password" subtitle="Enter the code from your email and a new password.">
      <form onSubmit={handleSubmit(onSubmit)} className="flex flex-col gap-4">
        {serverError && <ErrorBanner message={serverError} />}
        {success && <p className="text-sm text-brand-700">Password reset — redirecting to login…</p>}
        <Input label="Email" type="email" error={errors.email?.message} {...register("email")} />
        <Input label="Reset code" inputMode="numeric" maxLength={6} error={errors.code?.message} {...register("code")} />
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
        <Button type="submit" isLoading={isSubmitting} className="w-full">
          Reset password
        </Button>
      </form>
    </AuthLayout>
  );
}
