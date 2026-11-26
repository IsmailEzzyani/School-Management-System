import { Link, NavLink, Outlet, useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { useAuth } from "../api/auth";
import { notificationsApi } from "../api/endpoints";
import { homeForRole } from "./ProtectedRoute";

export function Layout() {
  const { user, role, logout } = useAuth();
  const navigate = useNavigate();

  const { data: unread } = useQuery({
    queryKey: ["unread-count"],
    queryFn: notificationsApi.unreadCount,
    enabled: role === "student",
    refetchInterval: 30000,
  });

  async function onLogout() {
    await logout();
    navigate("/login");
  }

  const links = role ? NAV[role] : [];

  return (
    <div className="flex min-h-screen bg-gray-50">
      {/* Sidebar */}
      <aside className="w-60 shrink-0 bg-slate-900 text-slate-100">
        <div className="px-4 py-4 text-lg font-semibold">
          <Link to={role ? homeForRole(role) : "/"}>School MS</Link>
        </div>
        <nav className="flex flex-col gap-1 px-2 py-2">
          {links.map((l) => (
            <NavLink
              key={l.to}
              to={l.to}
              className={({ isActive }) =>
                `rounded px-3 py-2 text-sm ${isActive ? "bg-slate-700 text-white" : "text-slate-300 hover:bg-slate-800"}`
              }
            >
              <span className="flex items-center justify-between">
                {l.label}
                {l.notify && unread && unread.unread > 0 ? (
                  <span className="ml-2 rounded-full bg-red-500 px-2 text-xs text-white">{unread.unread}</span>
                ) : null}
              </span>
            </NavLink>
          ))}
        </nav>
        <div className="mt-auto px-4 py-4 text-xs text-slate-400">
          <div className="truncate">{user?.email}</div>
          <button onClick={onLogout} className="mt-2 rounded bg-slate-700 px-3 py-1 text-slate-100 hover:bg-slate-600">
            Logout
          </button>
        </div>
      </aside>

      {/* Content */}
      <main className="flex-1 overflow-auto">
        <Outlet />
      </main>
    </div>
  );
}

const NAV: Record<string, { to: string; label: string; notify?: boolean }[]> = {
  student: [
    { to: "/student/dashboard", label: "Dashboard" },
    { to: "/student/results", label: "My Results" },
    { to: "/student/program", label: "My Program" },
    { to: "/student/exams", label: "Exam Periods" },
    { to: "/student/notifications", label: "Notifications", notify: true },
    { to: "/student/feedback", label: "Teacher Feedback" },
    { to: "/student/year-result", label: "End-of-Year Result" },
  ],
  teacher: [
    { to: "/teacher/dashboard", label: "Dashboard" },
    { to: "/teacher/grades", label: "Grades" },
    { to: "/teacher/feedback", label: "Feedback" },
    { to: "/teacher/homework", label: "Homework" },
    { to: "/teacher/program", label: "Program" },
    { to: "/change-password", label: "Change Password" },
  ],
  admin: [
    { to: "/admin/dashboard", label: "Dashboard" },
    { to: "/admin/registrations", label: "Pending Registrations" },
    { to: "/admin/students", label: "Students" },
    { to: "/admin/teachers", label: "Teachers" },
    { to: "/admin/classes", label: "Classes" },
    { to: "/admin/levels", label: "Levels" },
    { to: "/admin/subjects", label: "Subjects" },
    { to: "/admin/programs", label: "Programs" },
    { to: "/admin/exams", label: "Exam Periods" },
    { to: "/admin/academic-year", label: "Academic Year" },
    { to: "/admin/promotion", label: "Promotion" },
  ],
};
