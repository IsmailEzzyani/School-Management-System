import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { classesApi, subjectsApi, teachersApi } from "../../api/endpoints";
import { Card, Empty, ErrorState, PageHeader, Spinner } from "../../components/ui";

export default function TeacherDashboard() {
  const me = useQuery({ queryKey: ["teacher-me"], queryFn: teachersApi.me });
  const classes = useQuery({ queryKey: ["classes"], queryFn: () => classesApi.list() });
  const subjects = useQuery({ queryKey: ["subjects"], queryFn: subjectsApi.list });
  const tid = me.data?.id;
  const assignments = useQuery({ queryKey: ["assignments", tid], queryFn: () => teachersApi.assignments(tid!), enabled: !!tid });

  if (me.isLoading) return <Spinner />;
  if (me.isError) return <ErrorState message="Could not load profile." />;

  const myClasses = (assignments.data ?? []).map((a) => a.class_id);
  const myClassObjs = (classes.data ?? []).filter((c) => myClasses.includes(c.id));

  return (
    <div className="p-6">
      <PageHeader title={`Welcome, ${me.data?.full_name ?? ""}`} subtitle={`Teacher · ${me.data?.teacher_code ?? ""}`} />
      <Card title="My classes & subjects">
        {myClassObjs.length === 0 ? <Empty label="No classes assigned." /> : (
          <ul className="divide-y">
            {myClassObjs.map((c) => {
              const subs = (assignments.data ?? []).filter((a) => a.class_id === c.id).map((a) => subjects.data?.find((s) => s.id === a.subject_id)?.name).filter(Boolean);
              return (
                <li key={c.id} className="flex items-center justify-between py-2">
                  <Link to={`/teacher/classes/${c.id}`} className="font-medium text-blue-600 underline">{c.name}</Link>
                  <span className="text-sm text-gray-600">{subs.join(", ")}</span>
                </li>
              );
            })}
          </ul>
        )}
      </Card>
    </div>
  );
}
