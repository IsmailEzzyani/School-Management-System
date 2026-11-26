import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { subjectsApi } from "../../api/endpoints";
import { Button, Card, Empty, Field, PageHeader, Spinner, inputClass } from "../../components/ui";

export default function AdminSubjects() {
  const qc = useQueryClient();
  const subjects = useQuery({ queryKey: ["subjects"], queryFn: subjectsApi.list });
  const [name, setName] = useState("");
  const [coef, setCoefInput] = useState(1);

  async function add() { if (!name) return; await subjectsApi.create({ name, coefficient: coef }); setName(""); setCoefInput(1); qc.invalidateQueries({ queryKey: ["subjects"] }); }
  async function remove(id: number) { await subjectsApi.remove(id); qc.invalidateQueries({ queryKey: ["subjects"] }); }
  async function updateCoef(id: number, coefficient: number) { await subjectsApi.update(id, { coefficient }); qc.invalidateQueries({ queryKey: ["subjects"] }); }

  return (
    <div className="p-6">
      <PageHeader title="Subjects" subtitle="CRUD with coefficients" />
      <Card title="Add subject">
        <div className="flex gap-2"><Field label="Name"><input className={inputClass} value={name} onChange={(e) => setName(e.target.value)} /></Field><Field label="Coefficient"><input type="number" step="0.5" className={inputClass} value={coef} onChange={(e) => setCoefInput(Number(e.target.value))} /></Field></div>
        <Button onClick={add}>Add</Button>
      </Card>
      {subjects.isLoading ? <Spinner /> : !subjects.data || subjects.data.length === 0 ? <Empty /> : (
        <Card><table className="w-full text-sm"><thead><tr className="text-left text-gray-500"><th>Name</th><th>Coefficient</th><th></th></tr></thead>
          <tbody>{subjects.data.map((s) => (<tr key={s.id} className="border-t"><td className="py-2">{s.name}</td><td><input type="number" step="0.5" className="w-20 rounded border px-2 py-1" defaultValue={s.coefficient} onBlur={(e) => updateCoef(s.id, Number(e.target.value))} /></td><td><Button variant="danger" onClick={() => remove(s.id)}>Remove</Button></td></tr>))}</tbody>
        </table></Card>
      )}
    </div>
  );
}
