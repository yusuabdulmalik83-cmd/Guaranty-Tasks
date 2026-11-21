import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { useLocation, useNavigate } from "react-router-dom";

import { api, ApiError, tokenStorage } from "@/lib/api";
import { AuthLayout } from "@/components/layout/AuthLayout";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { ErrorBanner } from "@/components/ui/Misc";
import { useAuth } from "@/hooks/useAuth";
import { verifyEmailSchema, type VerifyEmailFormValues } from "@/schemas/auth";

interface VerifyResponse {
  access: string;
  refresh: string;
}

export function VerifyEmailPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const { refreshMe } = useAuth();
  const emailFromState = (location.state as { email?: string })?.email || "";
  const [serverError, setServerError] = useState<string | null>(null);
  const [resendMessage, setResendMessage] = useState<string | null>(null);
  const [isResending, setIsResending] = useState(false);

  const {
    register,
    handleSubmit,
    getValues,
    formState: { errors, isSubmitting },
  } = useForm<VerifyEmailFormValues>({
    resolver: zodResolver(verifyEmailSchema),
    defaultValues: { email: emailFromState, otp: "" },
  });

  const onSubmit = async (values: VerifyEmailFormValues) => {
    setServerError(null);
    try {
      const data = await api.post<VerifyResponse>("/auth/verify-email/", values);
      tokenStorage.set(data.access, data.refresh);
      await refreshMe();
      navigate("/dashboard", { replace: true });
    } catch (err) {
      setServerError(err instanceof ApiError ? err.message : "Something went wrong.");
    }
  };

  const onResend = async () => {
    const email = getValues("email");
    if (!email) {
      setServerError("Enter your email above first.");
      return;
    }
    setIsResending(true);
    setResendMessage(null);
    try {
      const data = await api.post<{ message: string }>("/auth/resend-otp/", { email });
      setResendMessage(data.message);
    } catch (err) {
      setServerError(err instanceof ApiError ? err.message : "Something went wrong.");
    } finally {
      setIsResending(false);
    }
  };

  return (
    <AuthLayout title="Verify your email" subtitle="Enter the 6-digit code we sent you.">
      <form onSubmit={handleSubmit(onSubmit)} className="flex flex-col gap-4">
        {serverError && <ErrorBanner message={serverError} />}
        {resendMessage && <p className="text-sm text-brand-700">{resendMessage}</p>}
        <Input label="Email" type="email" error={errors.email?.message} {...register("email")} />
        <Input
          label="Verification code"
          inputMode="numeric"
          maxLength={6}
          placeholder="000000"
          error={errors.otp?.message}
          {...register("otp")}
        />
        <Button type="submit" isLoading={isSubmitting} className="w-full">
          Verify
        </Button>
        <Button type="button" variant="ghost" isLoading={isResending} onClick={onResend} className="w-full">
          Resend code
        </Button>
      </form>
    </AuthLayout>
  );
}
