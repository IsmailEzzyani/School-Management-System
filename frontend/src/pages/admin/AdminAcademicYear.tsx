import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { yearsApi } from "../../api/endpoints";
import { Button, Card, Empty, ErrorState, Field, PageHeader, Spinner, inputClass } from "../../components/ui";

export default function AdminAcademicYear() {
  const qc = useQueryClient();
  const years = useQuery({ queryKey: ["years"], queryFn: yearsApi.list });

  const [form, setForm] = useState({ label: "", start_date: "", end_date: "", weight_s1: "0.4", weight_s2: "0.6", passing_mark: "10.0", is_current: false });
  const [err, setErr] = useState<string | null>(null);

  const w1 = Number(form.weight_s1), w2 = Number(form.weight_s2);
  const sumOk = Math.abs(w1 + w2 - 1) < 1e-9;

  async function add() {
    setErr(null);
    if (!sumOk) { setErr("weight_s1 + weight_s2 must equal 1."); return; }
    try { await yearsApi.create({ label: form.label, start_date: form.start_date, end_date: form.end_date, weight_s1: form.weight_s1, weight_s2: form.weight_s2, passing_mark: form.passing_mark, is_current: form.is_current }); setForm({ label: "", start_date: "", end_date: "", weight_s1: "0.4", weight_s2: "0.6", passing_mark: "10.0", is_current: false }); qc.invalidateQueries({ queryKey: ["years"] }); }
    catch (e) { setErr("Could not create year."); }
  }
  async function setCurrent(id: number) { await yearsApi.setCurrent(id); qc.invalidateQueries({ queryKey: ["years"] }); }
  async function saveWeights(id: number, weight_s1: string, weight_s2: string, passing_mark: string) {
    if (Math.abs(Number(weight_s1) + Number(weight_s2) - 1) > 1e-9) { setErr("weights must sum to 1"); return; }
    await yearsApi.update(id, { weight_s1, weight_s2, passing_mark }); qc.invalidateQueries({ queryKey: ["years"] });
  }

  return (
    <div className="p-6">
      <PageHeader title="Academic Year" subtitle="Create · set current · weights (sum to 1) · passing mark" />
      {err ? <ErrorState message={err} /> : null}
      <Card title="Create academic year">
        <div className="grid grid-cols-2 gap-3 md:grid-cols-3">
          <Field label="Label"><input className={inputClass} placeholder="2025-2026" value={form.label} onChange={(e) => setForm({ ...form, label: e.target.value })} /></Field>
          <Field label="Start"><input type="date" className={inputClass} value={form.start_date} onChange={(e) => setForm({ ...form, start_date: e.target.value })} /></Field>
          <Field label="End"><input type="date" className={inputClass} value={form.end_date} onChange={(e) => setForm({ ...form, end_date: e.target.value })} /></Field>
          <Field label="weight_s1"><input type="number" step="0.05" className={inputClass} value={form.weight_s1} onChange={(e) => setForm({ ...form, weight_s1: e.target.value })} /></Field>
          <Field label="weight_s2"><input type="number" step="0.05" className={inputClass} value={form.weight_s2} onChange={(e) => setForm({ ...form, weight_s2: e.target.value })} /></Field>
          <Field label="passing_mark"><input type="number" step="0.5" className={inputClass} value={form.passing_mark} onChange={(e) => setForm({ ...form, passing_mark: e.target.value })} /></Field>
        </div>
        {!sumOk ? <p className="text-sm text-red-600">weights must sum to 1 (currently {(w1 + w2).toFixed(2)})</p> : null}
        <Button onClick={add} disabled={!sumOk}>Create</Button>
      </Card>

      {years.isLoading ? <Spinner /> : !years.data || years.data.length === 0 ? <Empty /> : years.data.map((y) => (
        <YearEditor key={y.id} year={y} onSetCurrent={() => setCurrent(y.id)} onSave={(w1, w2, pm) => saveWeights(y.id, w1, w2, pm)} />
      ))}
    </div>
  );
}

function YearEditor({ year, onSetCurrent, onSave }: { year: import("../../types").AcademicYear; onSetCurrent: () => void; onSave: (w1: string, w2: string, pm: string) => void }) {
  const [w1, setW1] = useState(year.weight_s1);
  const [w2, setW2] = useState(year.weight_s2);
  const [pm, setPm] = useState(year.passing_mark);
  const sumOk = Math.abs(Number(w1) + Number(w2) - 1) < 1e-9;
  return (
    <Card title={year.label + (year.is_current ? " (current)" : "")} action={year.is_current ? null : <Button variant="secondary" onClick={onSetCurrent}>Set current</Button>}>
      <div className="text-xs text-gray-500">{year.start_date} → {year.end_date}</div>
      <div className="mt-2 grid grid-cols-3 gap-2">
        <Field label="weight_s1"><input type="number" step="0.05" className={inputClass} value={w1} onChange={(e) => setW1(e.target.value)} /></Field>
        <Field label="weight_s2"><input type="number" step="0.05" className={inputClass} value={w2} onChange={(e) => setW2(e.target.value)} /></Field>
        <Field label="passing_mark"><input type="number" step="0.5" className={inputClass} value={pm} onChange={(e) => setPm(e.target.value)} /></Field>
      </div>
      {!sumOk ? <p className="text-sm text-red-600">weights must sum to 1</p> : null}
      <Button onClick={() => onSave(w1, w2, pm)} disabled={!sumOk}>Save</Button>
    </Card>
  );
}
