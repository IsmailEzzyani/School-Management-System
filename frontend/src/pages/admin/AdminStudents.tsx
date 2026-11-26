import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { classesApi, levelsApi, studentsApi, yearsApi } from "../../api/endpoints";
import { Button, Card, Empty, ErrorState, Field, PageHeader, Spinner, inputClass } from "../../components/ui";

export default function AdminStudents() {
  const qc = useQueryClient();
  const [search, setSearch] = useState("");
  const [levelFilter, setLevelFilter] = useState<number | "">("");
  const [classFilter, setClassFilter] = useState<number | "">("");
  const [page, setPage] = useState(1);

  const levels = useQuery({ queryKey: ["levels"], queryFn: levelsApi.list });
  const classes = useQuery({ queryKey: ["classes"], queryFn: () => classesApi.list() });
  const years = useQuery({ queryKey: ["years"], queryFn: yearsApi.list });

  const q = useQuery({
    queryKey: ["admin-students", search, levelFilter, classFilter, page],
    queryFn: () => studentsApi.list({ page, page_size: 20, search: search || undefined, level_id: levelFilter === "" ? undefined : levelFilter, class_id: classFilter === "" ? undefined : classFilter }),
  });

  const [adding, setAdding] = useState(false);
  const [form, setForm] = useState({ full_name: "", age: "", phone: "", email: "", level_id: "" as number | "", current_class_id: "" as number | "", password: "" });
  const [err, setErr] = useState<string | null>(null);

  async function add() {
    setErr(null);
    try {
      await studentsApi.create({ full_name: form.full_name, age: Number(form.age), phone: form.phone, email: form.email, level_id: form.level_id === "" ? null : Number(form.level_id), current_class_id: form.current_class_id === "" ? null : Number(form.current_class_id), password: form.password || undefined });
      setAdding(false); setForm({ full_name: "", age: "", phone: "", email: "", level_id: "", current_class_id: "", password: "" });
      qc.invalidateQueries({ queryKey: ["admin-students"] });
    } catch (e) { setErr("Could not add student."); }
  }
  async function assign(id: number, classId: number | null) { await studentsApi.assignClass(id, classId); qc.invalidateQueries({ queryKey: ["admin-students"] }); }
  async function setLevel(id: number, levelId: number | null) { await studentsApi.update(id, { level_id: levelId }); qc.invalidateQueries({ queryKey: ["admin-students"] }); }
  async function remove(id: number) { await studentsApi.remove(id); qc.invalidateQueries({ queryKey: ["admin-students"] }); }

  return (
    <div className="p-6">
      <PageHeader title="Students" subtitle="Search / filter · add · edit · soft remove · manual class assignment" action={<Button onClick={() => setAdding(!adding)}>{adding ? "Cancel" : "Add student"}</Button>} />

      {adding ? (
        <Card title="Add student">
          <div className="grid grid-cols-2 gap-3 md:grid-cols-3">
            <Field label="Full name"><input className={inputClass} value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} /></Field>
            <Field label="Age"><input type="number" className={inputClass} value={form.age} onChange={(e) => setForm({ ...form, age: e.target.value })} /></Field>
            <Field label="Phone"><input className={inputClass} value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} /></Field>
            <Field label="Email"><input type="email" className={inputClass} value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} /></Field>
            <Field label="Password"><input type="password" className={inputClass} value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} /></Field>
            <Field label="Level"><select className={inputClass} value={form.level_id} onChange={(e) => setForm({ ...form, level_id: e.target.value ? Number(e.target.value) : "" })}><option value="">—</option>{(levels.data ?? []).map((l) => <option key={l.id} value={l.id}>{l.name}</option>)}</select></Field>
            <Field label="Class"><select className={inputClass} value={form.current_class_id} onChange={(e) => setForm({ ...form, current_class_id: e.target.value ? Number(e.target.value) : "" })}><option value="">—</option>{(classes.data ?? []).map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}</select></Field>
          </div>
          {err ? <ErrorState message={err} /> : null}
          <Button onClick={add}>Save</Button>
        </Card>
      ) : null}

      <Card>
        <div className="mb-3 flex flex-wrap gap-2">
          <input className={`${inputClass} max-w-xs`} placeholder="Search name / code / email" value={search} onChange={(e) => { setSearch(e.target.value); setPage(1); }} />
          <select className={`${inputClass} max-w-xs`} value={levelFilter} onChange={(e) => { setLevelFilter(e.target.value ? Number(e.target.value) : ""); setPage(1); }}><option value="">All levels</option>{(levels.data ?? []).map((l) => <option key={l.id} value={l.id}>{l.name}</option>)}</select>
          <select className={`${inputClass} max-w-xs`} value={classFilter} onChange={(e) => { setClassFilter(e.target.value ? Number(e.target.value) : ""); setPage(1); }}><option value="">All classes</option>{(classes.data ?? []).map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}</select>
        </div>
        {q.isLoading ? <Spinner /> : q.isError ? <ErrorState message="Could not load students." /> : !q.data || q.data.items.length === 0 ? <Empty /> : (
          <>
            <table className="w-full text-sm">
              <thead><tr className="text-left text-gray-500"><th>Name</th><th>Code</th><th>Level</th><th>Class</th><th>Year</th><th></th></tr></thead>
              <tbody>
                {q.data.items.map((s) => (
                  <tr key={s.id} className="border-t">
                    <td className="py-2">{s.full_name}</td><td className="font-mono">{s.student_code}</td>
                    <td>
                      <select className="rounded border px-1 py-1 text-xs" value={s.level_id ?? ""} onChange={(e) => setLevel(s.id, e.target.value ? Number(e.target.value) : null)}>
                        <option value="">—</option>{(levels.data ?? []).map((l) => <option key={l.id} value={l.id}>{l.name}</option>)}
                      </select>
                    </td>
                    <td>
                      <select className="rounded border px-1 py-1 text-xs" value={s.current_class_id ?? ""} onChange={(e) => assign(s.id, e.target.value ? Number(e.target.value) : null)}>
                        <option value="">Unassigned</option>{(classes.data ?? []).map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
                      </select>
                    </td>
                    <td>{years.data?.find((y) => y.id === s.academic_year_id)?.label ?? "—"}</td>
                    <td><Button variant="danger" onClick={() => remove(s.id)}>Remove</Button></td>
                  </tr>
                ))}
              </tbody>
            </table>
            <div className="mt-3 flex items-center gap-2 text-sm">
              <Button variant="secondary" disabled={page <= 1} onClick={() => setPage(page - 1)}>Prev</Button>
              <span>Page {q.data.page} / {q.data.pages}</span>
              <Button variant="secondary" disabled={page >= q.data.pages} onClick={() => setPage(page + 1)}>Next</Button>
            </div>
          </>
        )}
      </Card>
    </div>
  );
}
