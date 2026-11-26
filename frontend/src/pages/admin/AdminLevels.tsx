import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { levelsApi } from "../../api/endpoints";
import { Button, Card, Empty, Field, PageHeader, Spinner, inputClass } from "../../components/ui";

export default function AdminLevels() {
  const qc = useQueryClient();
  const levels = useQuery({ queryKey: ["levels"], queryFn: levelsApi.list });
  const [name, setName] = useState("");

  async function add() { if (!name) return; await levelsApi.create(name); setName(""); qc.invalidateQueries({ queryKey: ["levels"] }); }
  async function remove(id: number) { await levelsApi.remove(id); qc.invalidateQueries({ queryKey: ["levels"] }); }

  return (
    <div className="p-6">
      <PageHeader title="Levels" subtitle="CRUD" />
      <Card title="Add level"><Field label="Name"><input className={inputClass} value={name} onChange={(e) => setName(e.target.value)} placeholder="Year 1" /></Field><Button onClick={add}>Add</Button></Card>
      {levels.isLoading ? <Spinner /> : !levels.data || levels.data.length === 0 ? <Empty /> : (
        <Card><ul className="divide-y text-sm">{levels.data.map((l) => (<li key={l.id} className="flex justify-between py-2">{l.name}<Button variant="danger" onClick={() => remove(l.id)}>Remove</Button></li>))}</ul></Card>
      )}
    </div>
  );
}
