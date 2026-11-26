import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { classesApi, programsApi, subjectsApi, teachersApi } from "../../api/endpoints";
import { Card, Empty, PageHeader, Spinner } from "../../components/ui";
import type { Semester } from "../../types";

export default function TeacherProgram() {
  const me = useQuery({ queryKey: ["teacher-me"], queryFn: teachersApi.me });
  const classes = useQuery({ queryKey: ["classes"], queryFn: () => classesApi.list() });
  const subjects = useQuery({ queryKey: ["subjects"], queryFn: subjectsApi.list });
  const [classId, setClassId] = useState<number | "">("");
  const [semester, setSemester] = useState<Semester>("S1");
  const programs = useQuery({ queryKey: ["programs", classId, semester], queryFn: () => programsApi.list({ class_id: Number(classId), semester }), enabled: classId !== "" });

  if (me.isLoading) return <Spinner />;

  return (
    <div className="p-6">
      <PageHeader title="Program" subtitle="Read-only view for your classes" />
      <div className="mb-3 flex gap-2">
        <select className="rounded border px-3 py-1 text-sm" value={classId} onChange={(e) => setClassId(e.target.value ? Number(e.target.value) : "")}><option value="">Class…</option>{(classes.data ?? []).map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}</select>
        {(["S1", "S2"] as Semester[]).map((s) => (<button key={s} onClick={() => setSemester(s)} className={`rounded px-3 py-1 text-sm ${semester === s ? "bg-slate-900 text-white" : "border"}`}>{s}</button>))}
      </div>
      {classId === "" ? <Empty label="Pick a class." /> : !programs.data || programs.data.length === 0 ? <Empty label="No program." /> : (
        <Card><ul className="divide-y text-sm">{programs.data.map((p) => (<li key={p.id} className="py-2"><span className="font-medium">{subjects.data?.find((s) => s.id === p.subject_id)?.name ?? p.subject_id}</span> — {p.description ?? ""}</li>))}</ul></Card>
      )}
    </div>
  );
}
