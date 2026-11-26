import { useQuery } from "@tanstack/react-query";
import { studentsApi } from "../../api/endpoints";
import { Card, Empty, ErrorState, PageHeader, Spinner } from "../../components/ui";

export default function StudentYearResult() {
  const q = useQuery({ queryKey: ["my-year-result"], queryFn: studentsApi.myYearResult });
  if (q.isLoading) return <Spinner />;
  if (q.isError) return <ErrorState message="Could not load result." />;
  if (!q.data) return (<div className="p-6"><PageHeader title="End-of-Year Result" /><Empty label="No result published yet." /></div>);
  const r = q.data;
  return (
    <div className="p-6">
      <PageHeader title="End-of-Year Result" />
      <Card title={r.status === "passed" ? "Passed ✅" : "Failed ❌"}>
        <div className="grid grid-cols-2 gap-3 text-sm md:grid-cols-4">
          <div><div className="text-gray-500">S1</div><div className="font-semibold">{r.s1_average ?? "—"}</div></div>
          <div><div className="text-gray-500">S2</div><div className="font-semibold">{r.s2_average ?? "—"}</div></div>
          <div><div className="text-gray-500">Year average</div><div className="font-semibold">{r.year_average}</div></div>
          <div><div className="text-gray-500">Next class</div><div className="font-semibold">{r.class_name ?? "—"}</div></div>
        </div>
        <div className="mt-2 text-xs text-gray-400">Level: {r.level_name ?? "—"} · decided {new Date(r.decided_at).toLocaleString()}</div>
      </Card>
    </div>
  );
}
