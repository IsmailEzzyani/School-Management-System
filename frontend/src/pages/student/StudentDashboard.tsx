import { useQuery } from "@tanstack/react-query";
import { useAuth } from "../../api/auth";
import { classesApi, levelsApi, notificationsApi, studentsApi, yearsApi } from "../../api/endpoints";
import { Card, Empty, ErrorState, PageHeader, Spinner } from "../../components/ui";

export default function StudentDashboard() {
  const { profile } = useAuth();
  const me = useQuery({ queryKey: ["student-me"], queryFn: studentsApi.me });
  const levels = useQuery({ queryKey: ["levels"], queryFn: levelsApi.list });
  const classes = useQuery({ queryKey: ["classes"], queryFn: () => classesApi.list() });
  const years = useQuery({ queryKey: ["years"], queryFn: yearsApi.list });
  const unread = useQuery({ queryKey: ["unread-count"], queryFn: notificationsApi.unreadCount });

  if (me.isLoading) return <Spinner />;
  if (me.isError) return <ErrorState message="Could not load your profile." />;
  const s = me.data!;
  const levelName = levels.data?.find((l) => l.id === s.level_id)?.name ?? "—";
  const className = classes.data?.find((c) => c.id === s.current_class_id)?.name ?? "Unassigned";
  const yearLabel = years.data?.find((y) => y.id === s.academic_year_id)?.label ?? "—";

  return (
    <div className="p-6">
      <PageHeader title={`Welcome, ${(profile as { full_name?: string } | null)?.full_name ?? s.full_name}`} subtitle="Student dashboard" />
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-4">
        <Card title="Class"><div className="text-xl font-semibold">{className}</div></Card>
        <Card title="Level"><div className="text-xl font-semibold">{levelName}</div></Card>
        <Card title="Current year"><div className="text-xl font-semibold">{yearLabel}</div></Card>
        <Card title="Unread notifications"><div className="text-xl font-semibold">{unread.data?.unread ?? 0}</div></Card>
      </div>
      <Card title="Student code"><div className="font-mono text-lg">{s.student_code}</div></Card>
      {!s.current_class_id ? <Empty label="You haven't been assigned to a class yet." /> : null}
    </div>
  );
}
