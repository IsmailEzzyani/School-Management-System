import { useQuery } from "@tanstack/react-query";
import { useParams } from "react-router-dom";
import { classesApi } from "../../api/endpoints";
import { Card, Empty, ErrorState, PageHeader, Spinner } from "../../components/ui";

export default function TeacherClassDetail() {
  const { id } = useParams();
  const classId = Number(id);
  const cls = useQuery({ queryKey: ["class", classId], queryFn: () => classesApi.get(classId) });
  const roster = useQuery({ queryKey: ["roster", classId], queryFn: () => classesApi.roster(classId) });

  if (cls.isLoading) return <Spinner />;
  if (cls.isError) return <ErrorState message="Could not load class." />;

  return (
    <div className="p-6">
      <PageHeader title={`Class ${cls.data?.name ?? ""}`} subtitle="Student roster" />
      {roster.isLoading ? <Spinner /> : !roster.data || roster.data.length === 0 ? <Empty label="No students." /> : (
        <Card>
          <table className="w-full text-sm">
            <thead><tr className="text-left text-gray-500"><th>Name</th><th>Code</th></tr></thead>
            <tbody>{roster.data.map((s) => (<tr key={s.id} className="border-t"><td className="py-2">{s.full_name}</td><td className="font-mono">{s.student_code}</td></tr>))}</tbody>
          </table>
        </Card>
      )}
    </div>
  );
}
