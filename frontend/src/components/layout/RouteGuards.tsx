import type { ReactNode } from "react";
import { Navigate, useLocation } from "react-router-dom";

import { useAuth } from "@/hooks/useAuth";
import { Spinner } from "@/components/ui/Misc";
import type { AdminRole } from "@/types";

export function ProtectedRoute({ children }: { children: ReactNode }) {
  const { isAuthenticated, isLoading } = useAuth();
  const location = useLocation();

  if (isLoading) {
    return (
      <div className="flex h-screen items-center justify-center">
        <Spinner />
      </div>
    );
  }
  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }
  return <>{children}</>;
}

/**
 * Gates a route on the user having *any* admin role. This mirrors the
 * backend's base IsAdminUser gate — like that gate, it's not the actual
 * security boundary (the API enforces every specific role requirement
 * itself), just the UI-side reflection of it so a non-admin never sees an
 * admin shell they can't use anyway.
 */
export function AdminRoute({
  children,
  loginPath = "/login",
  unauthorizedTo = "/dashboard",
}: {
  children: ReactNode;
  loginPath?: string;
  unauthorizedTo?: string;
}) {
  const { user, isAuthenticated, isLoading } = useAuth();
  const location = useLocation();

  if (isLoading) {
    return (
      <div className="flex h-screen items-center justify-center">
        <Spinner />
      </div>
    );
  }
  if (!isAuthenticated) {
    return <Navigate to={loginPath} state={{ from: location }} replace />;
  }
  if (!user?.admin_role) return <Navigate to={unauthorizedTo} replace />;
  return <>{children}</>;
}

/** Gates a specific admin page on one of a set of roles, SUPER_ADMIN always
 * implicitly included — mirrors apps.core.permissions.require_admin_roles
 * on the backend. Only hides/shows UI; the API is what actually enforces this.
 */
export function requireRole(userRole: AdminRole, allowed: Exclude<AdminRole, null>[]): boolean {
  if (!userRole) return false;
  return userRole === "SUPER_ADMIN" || allowed.includes(userRole);
}
