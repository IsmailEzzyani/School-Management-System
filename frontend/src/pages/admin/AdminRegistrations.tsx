import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { adminApi, levelsApi } from "../../api/endpoints";
import { Button, Card, Empty, ErrorState, PageHeader, Spinner } from "../../components/ui";

export default function AdminRegistrations() {
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["pending-registrations"], queryFn: adminApi.pendingRegistrations });
  const levels = useQuery({ queryKey: ["levels"], queryFn: levelsApi.list });
  const [selectedLevel, setSelectedLevel] = useState<Record<number, number | "">>({});
  const [rejectReason, setRejectReason] = useState<Record<number, string>>({});
  const [err, setErr] = useState<string | null>(null);

  async function approve(id: number) {
    setErr(null);
    const level_id = selectedLevel[id];
    if (level_id === "" || level_id === undefined) { setErr("Select a Level to approve."); return; }
    try { await adminApi.approve(id, { level_id: Number(level_id) }); qc.invalidateQueries({ queryKey: ["pending-registrations"] }); qc.invalidateQueries({ queryKey: ["admin-dashboard"] }); }
    catch (e) { setErr("Could not approve."); }
  }
  async function reject(id: number) {
    const reason = rejectReason[id] || "Rejected";
    await adminApi.reject(id, reason); qc.invalidateQueries({ queryKey: ["pending-registrations"] });
  }

  if (q.isLoading) return <Spinner />;
  if (q.isError) return <ErrorState message="Could not load registrations." />;
  const items = q.data ?? [];

  return (
    <div className="p-6">
      <PageHeader title="Pending Registrations" subtitle="Approve (must pick a Level) or reject with a reason" />
      {err ? <ErrorState message={err} /> : null}
      {items.length === 0 ? <Empty label="No pending registrations." /> : items.map((r) => (
        <Card key={r.id} title={r.full_name}>
          <div className="mb-2 text-sm text-gray-600">
            <div className="font-mono">{r.student_code}</div>
            <div>{r.email} · {r.phone} · age {r.age}</div>
          </div>
          <div className="flex flex-wrap items-end gap-2">
            <label className="text-sm">Level (admin decision)
              <select className="ml-2 rounded border px-2 py-1" value={selectedLevel[r.id] ?? ""} onChange={(e) => setSelectedLevel({ ...selectedLevel, [r.id]: e.target.value ? Number(e.target.value) : "" })}>
                <option value="">Select level…</option>
                {(levels.data ?? []).map((l) => <option key={l.id} value={l.id}>{l.name}</option>)}
              </select>
            </label>
            <Button onClick={() => approve(r.id)}>Approve</Button>
            <input className="rounded border px-2 py-1 text-sm" placeholder="Reject reason" value={rejectReason[r.id] ?? ""} onChange={(e) => setRejectReason({ ...rejectReason, [r.id]: e.target.value })} />
            <Button variant="danger" onClick={() => reject(r.id)}>Reject</Button>
          </div>
        </Card>
      ))}
    </div>
  );
}
