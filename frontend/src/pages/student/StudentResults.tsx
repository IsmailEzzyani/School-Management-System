import { useQuery } from "@tanstack/react-query";
import { studentsApi, subjectsApi } from "../../api/endpoints";
import { Card, Empty, ErrorState, PageHeader, Spinner } from "../../components/ui";

interface ResultsPayload {
  subjects: {
    subject_id: number;
    subject_name: string;
    coefficient: string;
    s1: { score: string; comment: string | null }[];
    s2: { score: string; comment: string | null }[];
    s1_average: string | null;
    s2_average: string | null;
  }[];
  s1_average: string | null;
  s2_average: string | null;
  year_average: string | null;
  weight_s1: string;
  weight_s2: string;
  passing_mark: string;
  incomplete: boolean;
  projection: string | null;
}

export default function StudentResults() {
  const results = useQuery({ queryKey: ["my-results"], queryFn: studentsApi.myResults });
  const subjects = useQuery({ queryKey: ["subjects"], queryFn: subjectsApi.list });

  if (results.isLoading) return <Spinner />;
  if (results.isError) return <ErrorState message="Could not load results." />;
  const data = results.data as ResultsPayload;

  return (
    <div className="p-6">
      <PageHeader title="My Results" subtitle="Grades per semester & subject (0–20)" />
      <div className="mb-4 grid grid-cols-2 gap-4 md:grid-cols-4">
        <Card title="S1 average"><div className="text-xl font-semibold">{data.s1_average ?? "—"}</div></Card>
        <Card title="S2 average"><div className="text-xl font-semibold">{data.s2_average ?? "—"}</div></Card>
        <Card title={`Year avg (${data.weight_s1}/${data.weight_s2})`}><div className="text-xl font-semibold">{data.year_average ?? "—"}</div></Card>
        <Card title="Projection">
          <div className={`text-xl font-semibold ${data.projection === "passed" ? "text-green-600" : data.projection === "failed" ? "text-red-600" : ""}`}>
            {data.projection ? data.projection : data.incomplete ? "incomplete" : "—"}
          </div>
          <div className="text-xs text-gray-500">pass mark {data.passing_mark}</div>
        </Card>
      </div>
      {data.subjects.length === 0 ? <Empty label="No grades recorded yet." /> : (
        <Card title="Per subject">
          <table className="w-full text-sm">
            <thead><tr className="text-left text-gray-500"><th>Subject</th><th>Coef</th><th>S1</th><th>S1 avg</th><th>S2</th><th>S2 avg</th></tr></thead>
            <tbody>
              {data.subjects.map((s) => (
                <tr key={s.subject_id} className="border-t">
                  <td className="py-2">{s.subject_name}</td>
                  <td>{s.coefficient}</td>
                  <td>{s.s1.map((g) => g.score).join(", ") || "—"}</td>
                  <td>{s.s1_average ?? "—"}</td>
                  <td>{s.s2.map((g) => g.score).join(", ") || "—"}</td>
                  <td>{s.s2_average ?? "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
      <div className="text-xs text-gray-400">Subjects tracked: {subjects.data?.length ?? 0}</div>
    </div>
  );
}
