import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { programsApi, studentsApi, subjectsApi } from "../../api/endpoints";
import { Card, Empty, ErrorState, PageHeader, Spinner } from "../../components/ui";
import type { Semester } from "../../types";

export default function StudentProgram() {
  const me = useQuery({ queryKey: ["student-me"], queryFn: studentsApi.me });
  const subjects = useQuery({ queryKey: ["subjects"], queryFn: subjectsApi.list });
  const [semester, setSemester] = useState<Semester>("S1");
  const classId = me.data?.current_class_id ?? undefined;
  const programs = useQuery({
    queryKey: ["programs", classId, semester],
    queryFn: () => programsApi.list({ class_id: classId, semester }),
    enabled: !!classId,
  });

  if (me.isLoading) return <Spinner />;
  if (me.isError) return <ErrorState message="Could not load profile." />;

  return (
    <div className="p-6">
      <PageHeader title="My Program" subtitle="Semester program for your class" />
      <div className="mb-3 flex gap-2">
        {(["S1", "S2"] as Semester[]).map((s) => (
          <button key={s} onClick={() => setSemester(s)} className={`rounded px-3 py-1 text-sm ${semester === s ? "bg-slate-900 text-white" : "border"}`}>{s}</button>
        ))}
      </div>
      {!classId ? <Empty label="Not assigned to a class yet." /> : programs.isLoading ? <Spinner /> : !programs.data || programs.data.length === 0 ? <Empty label="No program published." /> : (
        <Card>
          <table className="w-full text-sm">
            <thead><tr className="text-left text-gray-500"><th>Subject</th><th>Description</th></tr></thead>
            <tbody>
              {programs.data.map((p) => (
                <tr key={p.id} className="border-t"><td className="py-2">{subjects.data?.find((s) => s.id === p.subject_id)?.name ?? p.subject_id}</td><td>{p.description ?? ""}</td></tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
    </div>
  );
}
