import { Navigate, Outlet, useLocation } from "react-router-dom";
import { useAuth } from "../api/auth";
import type { Role } from "../types";

interface ProtectedRouteProps {
  roles?: Role[];
  children?: React.ReactNode;
}

export function ProtectedRoute({ roles, children }: ProtectedRouteProps) {
  const { user, loading } = useAuth();
  const location = useLocation();

  if (loading) return <FullPageLoader />;
  if (!user) return <Navigate to="/login" state={{ from: location }} replace />;
  if (roles && !roles.includes(user.role)) {
    return <Navigate to={homeForRole(user.role)} replace />;
  }
  // forced first-login password change for teachers
  if (user.must_change_password && location.pathname !== "/change-password") {
    return <Navigate to="/change-password" replace />;
  }
  return children ? <>{children}</> : <Outlet />;
}

export function homeForRole(role: Role): string {
  switch (role) {
    case "student":
      return "/student/dashboard";
    case "teacher":
      return "/teacher/dashboard";
    case "admin":
      return "/admin/dashboard";
  }
}

function FullPageLoader() {
  return <div className="flex h-screen items-center justify-center text-gray-500">Loading…</div>;
}
