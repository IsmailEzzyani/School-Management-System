import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { adminApi, yearsApi } from "../../api/endpoints";
import { Button, Card, Empty, ErrorState, PageHeader, Spinner } from "../../components/ui";

export default function AdminPromotion() {
  const qc = useQueryClient();
  const years = useQuery({ queryKey: ["years"], queryFn: yearsApi.list });
  const [sourceId, setSourceId] = useState<number | "">("");
  const [targetId, setTargetId] = useState<number | "">("");
  const [overrides, setOverrides] = useState<Record<number, string>>({});
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  const preview = useQuery({ queryKey: ["promotion-preview", sourceId], queryFn: () => adminApi.promotionPreview(Number(sourceId)), enabled: sourceId !== "" });

  async function apply() {
    setErr(null); setMsg(null);
    if (sourceId === "" || targetId === "") { setErr("Pick source and target academic years."); return; }
    try {
      const ov = Object.entries(overrides).map(([k, v]) => ({ student_id: Number(k), result: v }));
      const res = await adminApi.promotionApply({ academic_year_id: Number(sourceId), target_academic_year_id: Number(targetId), overrides: ov });
      setMsg(`Applied. Promoted ${res.promoted}, repeated ${res.repeated}, skipped incomplete ${res.skipped_incomplete}.`);
      qc.invalidateQueries({ queryKey: ["promotion-preview"] }); qc.invalidateQueries({ queryKey: ["years"] });
    } catch (e) { setErr(typeof e === "object" && e && "response" in e ? JSON.stringify((e as { response?: { data?: unknown } }).response?.data) : "Apply failed."); }
  }

  return (
    <div className="p-6">
      <PageHeader title="Promotion" subtitle="Preview → confirm → apply (Rule C)" />
      <Card>
        <div className="flex flex-wrap gap-2">
          <select className="rounded border px-2 py-1 text-sm" value={sourceId} onChange={(e) => setSourceId(e.target.value ? Number(e.target.value) : "")}><option value="">Source year…</option>{(years.data ?? []).map((y) => <option key={y.id} value={y.id}>{y.label}</option>)}</select>
          <select className="rounded border px-2 py-1 text-sm" value={targetId} onChange={(e) => setTargetId(e.target.value ? Number(e.target.value) : "")}><option value="">Target year…</option>{(years.data ?? []).map((y) => <option key={y.id} value={y.id}>{y.label}</option>)}</select>
          <Button onClick={apply} disabled={sourceId === "" || targetId === ""}>Confirm & apply</Button>
        </div>
      </Card>

      {err ? <ErrorState message={err} /> : null}
      {msg ? <Card><p className="text-green-700">{msg}</p></Card> : null}

      {sourceId !== "" ? (
        preview.isLoading ? <Spinner /> : preview.isError ? <ErrorState message="Could not compute preview." /> : !preview.data ? <Empty /> : (
          <Card title={`Preview · ${preview.data.academic_year_label} · pass mark ${preview.data.passing_mark} · weights ${preview.data.weight_s1}/${preview.data.weight_s2}`}>
            {preview.data.already_applied ? <p className="mb-2 text-amber-700">Promotion already applied for this year.</p> : null}
            {preview.data.items.length === 0 ? <Empty label="No students." /> : (
              <table className="w-full text-sm">
                <thead><tr className="text-left text-gray-500"><th>Student</th><th>Class</th><th>S1</th><th>S2</th><th>Year</th><th>Projected</th><th>Target level</th><th>Override</th></tr></thead>
                <tbody>
                  {preview.data.items.map((i) => (
                    <tr key={i.student_id} className="border-t">
                      <td className="py-2">{i.full_name}<div className="font-mono text-xs">{i.student_code}</div></td>
                      <td>{i.class_name ?? "—"}</td><td>{i.s1_average ?? "—"}</td><td>{i.s2_average ?? "—"}</td><td>{i.year_average ?? "—"}</td>
                      <td>{i.incomplete ? <span className="text-amber-600">incomplete</span> : i.projected_result}</td>
                      <td>{i.target_level_name ?? "—"}</td>
                      <td>
                        <select className="rounded border px-1 py-1 text-xs" value={overrides[i.student_id] ?? ""} onChange={(e) => setOverrides({ ...overrides, [i.student_id]: e.target.value })}>
                          <option value="">—</option><option value="passed">passed</option><option value="failed">failed</option>
                        </select>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </Card>
        )
      ) : null}
    </div>
  );
}
