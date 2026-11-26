import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { classesApi, programsApi, subjectsApi } from "../../api/endpoints";
import { Button, Card, Empty, Field, PageHeader, Spinner, inputClass } from "../../components/ui";
import type { Semester } from "../../types";

export default function AdminPrograms() {
  const qc = useQueryClient();
  const classes = useQuery({ queryKey: ["classes"], queryFn: () => classesApi.list() });
  const subjects = useQuery({ queryKey: ["subjects"], queryFn: subjectsApi.list });
  const [classId, setClassId] = useState<number | "">("");
  const programs = useQuery({ queryKey: ["programs-admin", classId], queryFn: () => programsApi.list({ class_id: Number(classId) }), enabled: classId !== "" });

  const [form, setForm] = useState({ semester: "S1" as Semester, subject_id: "" as number | "", description: "" });
  async function add() {
    if (classId === "" || form.subject_id === "") return;
    await programsApi.create({ class_id: Number(classId), semester: form.semester, subject_id: Number(form.subject_id), description: form.description || null });
    setForm({ semester: "S1", subject_id: "", description: "" }); qc.invalidateQueries({ queryKey: ["programs-admin"] });
  }
  async function remove(id: number) { await programsApi.remove(id); qc.invalidateQueries({ queryKey: ["programs-admin"] }); }

  return (
    <div className="p-6">
      <PageHeader title="Programs" subtitle="Per class per semester" />
      <Card>
        <Field label="Class"><select className={inputClass} value={classId} onChange={(e) => setClassId(e.target.value ? Number(e.target.value) : "")}><option value="">—</option>{(classes.data ?? []).map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}</select></Field>
        {classId !== "" ? (
          <>
            <Card title="Add program">
              <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
                <Field label="Semester"><select className={inputClass} value={form.semester} onChange={(e) => setForm({ ...form, semester: e.target.value as Semester })}><option value="S1">S1</option><option value="S2">S2</option></select></Field>
                <Field label="Subject"><select className={inputClass} value={form.subject_id} onChange={(e) => setForm({ ...form, subject_id: e.target.value ? Number(e.target.value) : "" })}><option value="">—</option>{(subjects.data ?? []).map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}</select></Field>
                <Field label="Description"><input className={inputClass} value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} /></Field>
              </div>
              <Button onClick={add}>Add</Button>
            </Card>
            {programs.isLoading ? <Spinner /> : !programs.data || programs.data.length === 0 ? <Empty /> : (
              <table className="w-full text-sm"><thead><tr className="text-left text-gray-500"><th>Semester</th><th>Subject</th><th>Description</th><th></th></tr></thead>
                <tbody>{programs.data.map((p) => (<tr key={p.id} className="border-t"><td className="py-2">{p.semester}</td><td>{subjects.data?.find((s) => s.id === p.subject_id)?.name ?? p.subject_id}</td><td>{p.description ?? ""}</td><td><Button variant="danger" onClick={() => remove(p.id)}>Remove</Button></td></tr>))}</tbody>
              </table>
            )}
          </>
        ) : null}
      </Card>
    </div>
  );
}
