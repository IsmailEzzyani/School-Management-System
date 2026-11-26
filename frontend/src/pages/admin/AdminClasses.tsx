import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { classesApi, levelsApi, yearsApi } from "../../api/endpoints";
import { Button, Card, Empty, ErrorState, Field, PageHeader, Spinner, inputClass } from "../../components/ui";

export default function AdminClasses() {
  const qc = useQueryClient();
  const classes = useQuery({ queryKey: ["classes"], queryFn: () => classesApi.list() });
  const levels = useQuery({ queryKey: ["levels"], queryFn: levelsApi.list });
  const years = useQuery({ queryKey: ["years"], queryFn: yearsApi.list });

  const [form, setForm] = useState({ name: "", level_id: "" as number | "", capacity: 30, academic_year_id: "" as number | "" });
  const [err, setErr] = useState<string | null>(null);

  async function add() {
    setErr(null);
    if (!form.name || form.level_id === "" || form.academic_year_id === "") { setErr("Name, level, year required"); return; }
    try { await classesApi.create({ name: form.name, level_id: Number(form.level_id), capacity: form.capacity, academic_year_id: Number(form.academic_year_id) }); setForm({ name: "", level_id: "", capacity: 30, academic_year_id: "" }); qc.invalidateQueries({ queryKey: ["classes"] }); }
    catch { setErr("Could not add class."); }
  }
  async function remove(id: number) { await classesApi.remove(id); qc.invalidateQueries({ queryKey: ["classes"] }); }
  async function cap(id: number, capacity: number) { await classesApi.update(id, { capacity }); qc.invalidateQueries({ queryKey: ["classes"] }); }

  // Rule A assign
  const [assignLevel, setAssignLevel] = useState<number | "">("");
  async function assignAll() { if (assignLevel === "") return; await classesApi.assign({ level_id: Number(assignLevel) }); qc.invalidateQueries({ queryKey: ["classes"] }); }

  return (
    <div className="p-6">
      <PageHeader title="Classes" subtitle="CRUD · capacity · Rule-A alphabetical assignment" />
      <Card title="Add class">
        <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
          <Field label="Name"><input className={inputClass} value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="10-A" /></Field>
          <Field label="Level"><select className={inputClass} value={form.level_id} onChange={(e) => setForm({ ...form, level_id: e.target.value ? Number(e.target.value) : "" })}><option value="">—</option>{(levels.data ?? []).map((l) => <option key={l.id} value={l.id}>{l.name}</option>)}</select></Field>
          <Field label="Capacity"><input type="number" className={inputClass} value={form.capacity} onChange={(e) => setForm({ ...form, capacity: Number(e.target.value) })} /></Field>
          <Field label="Academic year"><select className={inputClass} value={form.academic_year_id} onChange={(e) => setForm({ ...form, academic_year_id: e.target.value ? Number(e.target.value) : "" })}><option value="">—</option>{(years.data ?? []).map((y) => <option key={y.id} value={y.id}>{y.label}</option>)}</select></Field>
        </div>
        {err ? <ErrorState message={err} /> : null}
        <Button onClick={add}>Add</Button>
      </Card>

      <Card title="Assign unassigned students (alphabetical, capacity-fill)">
        <select className={`${inputClass} mb-2 max-w-xs`} value={assignLevel} onChange={(e) => setAssignLevel(e.target.value ? Number(e.target.value) : "")}><option value="">Level…</option>{(levels.data ?? []).map((l) => <option key={l.id} value={l.id}>{l.name}</option>)}</select>
        <Button onClick={assignAll}>Assign unassigned</Button>
      </Card>

      {classes.isLoading ? <Spinner /> : !classes.data || classes.data.length === 0 ? <Empty /> : (
        <Card title="Classes">
          <table className="w-full text-sm"><thead><tr className="text-left text-gray-500"><th>Name</th><th>Level</th><th>Capacity</th><th>Year</th><th></th></tr></thead>
            <tbody>{classes.data.map((c) => (<tr key={c.id} className="border-t"><td className="py-2">{c.name}</td><td>{levels.data?.find((l) => l.id === c.level_id)?.name ?? c.level_id}</td><td><input type="number" className="w-20 rounded border px-2 py-1" defaultValue={c.capacity} onBlur={(e) => cap(c.id, Number(e.target.value))} /></td><td>{years.data?.find((y) => y.id === c.academic_year_id)?.label ?? c.academic_year_id}</td><td><Button variant="danger" onClick={() => remove(c.id)}>Remove</Button></td></tr>))}</tbody>
          </table>
        </Card>
      )}
    </div>
  );
}
