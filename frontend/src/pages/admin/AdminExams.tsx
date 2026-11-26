import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { classesApi, examsApi } from "../../api/endpoints";
import { Button, Card, Empty, Field, PageHeader, Spinner, inputClass } from "../../components/ui";
import type { Semester } from "../../types";

export default function AdminExams() {
  const qc = useQueryClient();
  const classes = useQuery({ queryKey: ["classes"], queryFn: () => classesApi.list() });
  const [classId, setClassId] = useState<number | "">("");
  const exams = useQuery({ queryKey: ["exams-admin", classId], queryFn: () => examsApi.list({ class_id: Number(classId) }), enabled: classId !== "" });

  const [form, setForm] = useState({ semester: "S1" as Semester, start_date: "", end_date: "", label: "" });
  async function add() {
    if (classId === "" || !form.start_date || !form.end_date || !form.label) return;
    await examsApi.create({ class_id: Number(classId), semester: form.semester, start_date: form.start_date, end_date: form.end_date, label: form.label });
    setForm({ semester: "S1", start_date: "", end_date: "", label: "" }); qc.invalidateQueries({ queryKey: ["exams-admin"] });
  }
  async function remove(id: number) { await examsApi.remove(id); qc.invalidateQueries({ queryKey: ["exams-admin"] }); }

  return (
    <div className="p-6">
      <PageHeader title="Exam Periods" subtitle="Per class per semester" />
      <Card>
        <Field label="Class"><select className={inputClass} value={classId} onChange={(e) => setClassId(e.target.value ? Number(e.target.value) : "")}><option value="">—</option>{(classes.data ?? []).map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}</select></Field>
        {classId !== "" ? (
          <>
            <Card title="Add exam period">
              <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
                <Field label="Semester"><select className={inputClass} value={form.semester} onChange={(e) => setForm({ ...form, semester: e.target.value as Semester })}><option value="S1">S1</option><option value="S2">S2</option></select></Field>
                <Field label="Start"><input type="date" className={inputClass} value={form.start_date} onChange={(e) => setForm({ ...form, start_date: e.target.value })} /></Field>
                <Field label="End"><input type="date" className={inputClass} value={form.end_date} onChange={(e) => setForm({ ...form, end_date: e.target.value })} /></Field>
                <Field label="Label"><input className={inputClass} value={form.label} onChange={(e) => setForm({ ...form, label: e.target.value })} /></Field>
              </div>
              <Button onClick={add}>Add</Button>
            </Card>
            {exams.isLoading ? <Spinner /> : !exams.data || exams.data.length === 0 ? <Empty /> : (
              <table className="w-full text-sm"><thead><tr className="text-left text-gray-500"><th>Label</th><th>Semester</th><th>Start</th><th>End</th><th></th></tr></thead>
                <tbody>{exams.data.map((e) => (<tr key={e.id} className="border-t"><td className="py-2">{e.label}</td><td>{e.semester}</td><td>{e.start_date}</td><td>{e.end_date}</td><td><Button variant="danger" onClick={() => remove(e.id)}>Remove</Button></td></tr>))}</tbody>
              </table>
            )}
          </>
        ) : null}
      </Card>
    </div>
  );
}
