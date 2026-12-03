import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { useLocation, useNavigate, type Location } from "react-router-dom";
import { ApiError, api } from "@/lib/api";
import type { Me } from "@/types";
import { useAuth } from "@/hooks/useAuth";
import { loginSchema, type LoginFormValues } from "@/schemas/auth";

export function AdminLoginPage() {
  const { login, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [serverError, setServerError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginFormValues>({ resolver: zodResolver(loginSchema) });

  const onSubmit = async (values: LoginFormValues) => {
    setServerError(null);

    try {
      await login(values.email, values.password);
      const me = await api.get<Me>("/me/");

      if (!me.admin_role) {
        await logout();
        setServerError("This account does not have administrator access.");
        return;
      }

      const from = (location.state as { from?: Location })?.from?.pathname;
      navigate(from?.startsWith("/admin/") ? from : "/admin/dashboard", {
        replace: true,
      });
    } catch (err) {
      setServerError(
        err instanceof ApiError
          ? err.message
          : "Something went wrong. Please try again."
      );
    }
  };

  return (
    <main className="flex min-h-screen items-center justify-center bg-[#070b09] px-4 py-10 text-white">
      <div className="w-full max-w-md">
        <div className="mb-8 text-center">
          <div className="mx-auto mb-4 flex h-16 w-16 items-center justify-center rounded-2xl border border-[#00d084]/30 bg-gradient-to-br from-[#00e99a] to-[#075d40] text-3xl font-black text-[#04110b] shadow-[0_0_35px_rgba(0,208,132,0.15)]">
            G
          </div>
          <h1 className="text-2xl font-black tracking-[0.16em]">GUARANTY</h1>
          <p className="mt-2 text-[10px] font-extrabold tracking-[0.35em] text-[#e8bd55]">
            ADMIN CONTROL CENTER
          </p>
        </div>

        <div className="rounded-3xl border border-white/[0.08] bg-[#0a100d] p-7 shadow-2xl sm:p-9">
          <h2 className="text-xl font-extrabold">Administrator Login</h2>
          <p className="mb-7 mt-2 text-sm text-[#82948a]">
            Sign in with your authorized administrator account.
          </p>

          {serverError && (
            <div className="mb-5 rounded-xl border border-red-500/20 bg-red-500/10 px-4 py-3 text-sm text-red-300">
              {serverError}
            </div>
          )}

          <form onSubmit={handleSubmit(onSubmit)} className="flex flex-col gap-5">
            <div>
              <label className="mb-2 block text-xs font-semibold text-[#b6c4bb]">
                Email
              </label>
              <input
                type="email"
                autoComplete="username"
                placeholder="admin@example.com"
                {...register("email")}
                className="w-full rounded-xl border border-white/10 bg-[#070b09] px-4 py-3 text-sm text-white outline-none transition placeholder:text-[#607067] focus:border-[#00d084]/60 focus:ring-2 focus:ring-[#00d084]/10"
              />
              {errors.email && (
                <p className="mt-1.5 text-xs text-red-400">{errors.email.message}</p>
              )}
            </div>

            <div>
              <label className="mb-2 block text-xs font-semibold text-[#b6c4bb]">
                Password
              </label>
              <input
                type="password"
                autoComplete="current-password"
                placeholder="Enter your password"
                {...register("password")}
                className="w-full rounded-xl border border-white/10 bg-[#070b09] px-4 py-3 text-sm text-white outline-none transition placeholder:text-[#607067] focus:border-[#00d084]/60 focus:ring-2 focus:ring-[#00d084]/10"
              />
              {errors.password && (
                <p className="mt-1.5 text-xs text-red-400">{errors.password.message}</p>
              )}
            </div>

            <button
              type="submit"
              disabled={isSubmitting}
              className="mt-2 w-full rounded-xl bg-gradient-to-r from-[#00d084] to-[#00a96d] px-5 py-3.5 text-sm font-black text-[#04110b] shadow-lg shadow-[#00d084]/10 transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {isSubmitting ? "Signing in..." : "Access Admin Panel"}
            </button>
          </form>

          <div className="mt-7 border-t border-white/[0.07] pt-5 text-center">
            <p className="text-[10px] font-semibold tracking-wider text-[#64746a]">
              RESTRICTED ADMINISTRATOR ACCESS
            </p>
          </div>
        </div>
      </div>
    </main>
  );
}
