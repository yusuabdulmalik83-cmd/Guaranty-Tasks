import type { ReactNode } from "react";
import { Link } from "react-router-dom";

export function AuthLayout({ title, subtitle, children }: { title: string; subtitle?: string; children: ReactNode }) {
  return (
    <div className="flex min-h-screen items-center justify-center bg-ink-50 px-4 py-10">
      <div className="w-full max-w-sm">
        <div className="mb-6 text-center">
          <Link to="/" className="text-xl font-bold text-brand-700">
            Guaranty Tasks
          </Link>
        </div>
        <div className="rounded-2xl border border-ink-100 bg-white p-6 shadow-sm">
          <h1 className="mb-1 text-xl font-semibold text-ink-900">{title}</h1>
          {subtitle && <p className="mb-5 text-sm text-ink-500">{subtitle}</p>}
          {children}
        </div>
      </div>
    </div>
  );
}
