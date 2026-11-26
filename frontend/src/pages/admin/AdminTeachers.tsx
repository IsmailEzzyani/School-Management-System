import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { classesApi, subjectsApi, teachersApi } from "../../api/endpoints";
import { Button, Card, Empty, ErrorState, Field, PageHeader, Spinner, inputClass } from "../../components/ui";

export default function AdminTeachers() {
  const qc = useQueryClient();
  const teachers = useQuery({ queryKey: ["teachers"], queryFn: () => teachersApi.list({ page_size: 100 }) });
  const classes = useQuery({ queryKey: ["classes"], queryFn: () => classesApi.list() });
  const subjects = useQuery({ queryKey: ["subjects"], queryFn: subjectsApi.list });

  const [adding, setAdding] = useState(false);
  const [form, setForm] = useState({ full_name: "", email: "", phone: "" });
  const [created, setCreated] = useState<{ teacher_code: string; temp_password: string } | null>(null);
  const [err, setErr] = useState<string | null>(null);

  // assignment editor per teacher
  const [assignTeacher, setAssignTeacher] = useState<number | null>(null);
  const [aClass, setAClass] = useState<number | "">("");
  const [aSubject, setASubject] = useState<number | "">("");

  async function addTeacher() {
    setErr(null);
    try {
      const res = await teachersApi.create(form);
      setCreated({ teacher_code: res.teacher_code, temp_password: res.temp_password });
      setForm({ full_name: "", email: "", phone: "" }); setAdding(false);
      qc.invalidateQueries({ queryKey: ["teachers"] });
    } catch { setErr("Could not add teacher."); }
  }
  async function remove(id: number) { await teachersApi.remove(id); qc.invalidateQueries({ queryKey: ["teachers"] }); }
  async function addAssignment() {
    if (!assignTeacher || aClass === "" || aSubject === "") return;
    await teachersApi.createAssignment({ teacher_id: assignTeacher, class_id: Number(aClass), subject_id: Number(aSubject) });
    setAClass(""); setASubject("");
  }

  return (
    <div className="p-6">
      <PageHeader title="Teachers" subtitle="Add (generates code + temp password) · edit · remove · assignments" action={<Button onClick={() => setAdding(!adding)}>{adding ? "Cancel" : "Add teacher"}</Button>} />

      {created ? <Card title="Teacher created"><p>Code: <span className="font-mono">{created.teacher_code}</span></p><p>Temp password: <span className="font-mono">{created.temp_password}</span></p><p className="text-xs text-gray-500">Must change on first login. <Button variant="secondary" onClick={() => setCreated(null)}>Dismiss</Button></p></Card> : null}

      {adding ? (
        <Card title="Add teacher">
          <Field label="Full name"><input className={inputClass} value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} /></Field>
          <Field label="Email"><input type="email" className={inputClass} value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} /></Field>
          <Field label="Phone"><input className={inputClass} value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} /></Field>
          {err ? <ErrorState message={err} /> : null}
          <Button onClick={addTeacher}>Save</Button>
        </Card>
      ) : null}

      {teachers.isLoading ? <Spinner /> : !teachers.data || teachers.data.items.length === 0 ? <Empty /> : (
        <Card title="Teachers">
          <table className="w-full text-sm"><thead><tr className="text-left text-gray-500"><th>Name</th><th>Code</th><th></th></tr></thead>
            <tbody>{teachers.data.items.map((t) => (<tr key={t.id} className="border-t"><td className="py-2">{t.full_name}</td><td className="font-mono">{t.teacher_code}</td><td><Button variant="secondary" onClick={() => setAssignTeacher(t.id)}>Assign</Button> <Button variant="danger" onClick={() => remove(t.id)}>Remove</Button></td></tr>))}</tbody>
          </table>
        </Card>
      )}

      {assignTeacher ? (
        <Card title={`Assignments for teacher #${assignTeacher}`}>
          <div className="flex flex-wrap items-end gap-2">
            <select className={`${inputClass} max-w-xs`} value={aClass} onChange={(e) => setAClass(e.target.value ? Number(e.target.value) : "")}><option value="">Class…</option>{(classes.data ?? []).map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}</select>
            <select className={`${inputClass} max-w-xs`} value={aSubject} onChange={(e) => setASubject(e.target.value ? Number(e.target.value) : "")}><option value="">Subject…</option>{(subjects.data ?? []).map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}</select>
            <Button onClick={addAssignment}>Add assignment</Button>
          </div>
        </Card>
      ) : null}
    </div>
  );
}
