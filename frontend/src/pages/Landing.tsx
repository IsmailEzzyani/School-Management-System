import { Link } from "react-router-dom";

export default function Landing() {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-slate-50 p-6">
      <h1 className="mb-2 text-3xl font-bold">School Management System</h1>
      <p className="mb-6 text-gray-600">Single-school · Students, Teachers, Admin</p>
      <div className="flex gap-3">
        <Link to="/login" className="rounded bg-slate-900 px-4 py-2 text-white hover:bg-slate-700">Login</Link>
        <Link to="/register" className="rounded border border-slate-900 px-4 py-2 text-slate-900 hover:bg-slate-100">Register as student</Link>
      </div>
    </div>
  );
}
