import type { ReactNode } from "react";

export function Card({ title, children, action }: { title?: string; children: ReactNode; action?: ReactNode }) {
  return (
    <div className="mb-4 rounded-lg border border-gray-200 bg-white p-4 shadow-sm">
      {(title || action) && (
        <div className="mb-3 flex items-center justify-between">
          {title ? <h2 className="text-lg font-semibold">{title}</h2> : <span />}
          {action}
        </div>
      )}
      {children}
    </div>
  );
}

export function Button({
  children,
  onClick,
  type = "button",
  variant = "primary",
  disabled,
  className = "",
}: {
  children: ReactNode;
  onClick?: () => void;
  type?: "button" | "submit";
  variant?: "primary" | "danger" | "secondary";
  disabled?: boolean;
  className?: string;
}) {
  const base = "rounded px-3 py-2 text-sm font-medium transition disabled:opacity-50";
  const styles =
    variant === "danger"
      ? "bg-red-600 text-white hover:bg-red-700"
      : variant === "secondary"
      ? "border border-gray-300 bg-white text-gray-800 hover:bg-gray-100"
      : "bg-slate-900 text-white hover:bg-slate-700";
  return (
    <button type={type} onClick={onClick} disabled={disabled} className={`${base} ${styles} ${className}`}>
      {children}
    </button>
  );
}

export function PageHeader({ title, subtitle, action }: { title: string; subtitle?: string; action?: ReactNode }) {
  return (
    <div className="mb-4 flex items-start justify-between">
      <div>
        <h1 className="text-2xl font-bold">{title}</h1>
        {subtitle ? <p className="text-sm text-gray-500">{subtitle}</p> : null}
      </div>
      {action}
    </div>
  );
}

export function Spinner({ label = "Loading…" }: { label?: string }) {
  return <div className="p-6 text-gray-500">{label}</div>;
}

export function Empty({ label = "Nothing here yet." }: { label?: string }) {
  return <div className="rounded border border-dashed border-gray-300 p-6 text-center text-gray-500">{label}</div>;
}

export function ErrorState({ message }: { message: string }) {
  return <div className="rounded border border-red-300 bg-red-50 p-4 text-red-700">{message}</div>;
}

export function Field({ label, error, children }: { label: string; error?: string; children: ReactNode }) {
  return (
    <label className="mb-3 block text-sm">
      <span className="mb-1 block font-medium text-gray-700">{label}</span>
      {children}
      {error ? <span className="mt-1 block text-red-600">{error}</span> : null}
    </label>
  );
}

export const inputClass =
  "w-full rounded border border-gray-300 px-3 py-2 text-sm focus:border-slate-500 focus:outline-none";
