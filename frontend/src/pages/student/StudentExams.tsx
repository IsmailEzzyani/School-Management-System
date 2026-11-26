import { useQuery } from "@tanstack/react-query";
import { examsApi, studentsApi } from "../../api/endpoints";
import { Card, Empty, ErrorState, PageHeader, Spinner } from "../../components/ui";

export default function StudentExams() {
  const me = useQuery({ queryKey: ["student-me"], queryFn: studentsApi.me });
  const classId = me.data?.current_class_id ?? undefined;
  const exams = useQuery({ queryKey: ["exams", classId], queryFn: () => examsApi.list({ class_id: classId }), enabled: !!classId });

  if (me.isLoading) return <Spinner />;
  if (me.isError) return <ErrorState message="Could not load profile." />;

  return (
    <div className="p-6">
      <PageHeader title="Exam Periods" subtitle="Dates & labels for your class" />
      {!classId ? <Empty label="Not assigned to a class yet." /> : exams.isLoading ? <Spinner /> : !exams.data || exams.data.length === 0 ? <Empty label="No exam periods scheduled." /> : (
        <Card>
          <table className="w-full text-sm">
            <thead><tr className="text-left text-gray-500"><th>Label</th><th>Semester</th><th>Start</th><th>End</th></tr></thead>
            <tbody>
              {exams.data.map((e) => (
                <tr key={e.id} className="border-t"><td className="py-2">{e.label}</td><td>{e.semester}</td><td>{e.start_date}</td><td>{e.end_date}</td></tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
    </div>
  );
}
