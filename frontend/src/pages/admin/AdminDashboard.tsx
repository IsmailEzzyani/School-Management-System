import { useQuery } from "@tanstack/react-query";
import { adminApi } from "../../api/endpoints";
import { Card, ErrorState, PageHeader, Spinner } from "../../components/ui";

interface Dash {
  students: number; teachers: number; classes: number; pending_registrations: number;
  current_academic_year: { id: number; label: string } | null;
}

export default function AdminDashboard() {
  const q = useQuery({ queryKey: ["admin-dashboard"], queryFn: adminApi.dashboard });
  if (q.isLoading) return <Spinner />;
  if (q.isError) return <ErrorState message="Could not load dashboard." />;
  const d = q.data as Dash;
  return (
    <div className="p-6">
      <PageHeader title="Admin Dashboard" />
      <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
        <Card title="Students"><div className="text-2xl font-bold">{d.students}</div></Card>
        <Card title="Teachers"><div className="text-2xl font-bold">{d.teachers}</div></Card>
        <Card title="Classes"><div className="text-2xl font-bold">{d.classes}</div></Card>
        <Card title="Pending registrations"><div className="text-2xl font-bold">{d.pending_registrations}</div></Card>
      </div>
      <Card title="Current academic year"><div className="text-lg font-semibold">{d.current_academic_year?.label ?? "—"}</div></Card>
    </div>
  );
}
