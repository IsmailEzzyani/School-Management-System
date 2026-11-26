import { useQuery } from "@tanstack/react-query";
import { useParams } from "react-router-dom";
import { homeworkApi, subjectsApi } from "../../api/endpoints";
import { Card, ErrorState, PageHeader, Spinner } from "../../components/ui";

export default function StudentHomeworkDetail() {
  const { id } = useParams();
  const hwId = Number(id);
  const hw = useQuery({ queryKey: ["homework", hwId], queryFn: () => homeworkApi.get(hwId) });
  const subjects = useQuery({ queryKey: ["subjects"], queryFn: subjectsApi.list });

  if (hw.isLoading) return <Spinner />;
  if (hw.isError || !hw.data) return <ErrorState message="Could not load homework." />;
  const h = hw.data;
  return (
    <div className="p-6">
      <PageHeader title={h.title} subtitle={`Homework · due ${h.due_date}`} />
      <Card title="Detail">
        <div className="mb-2 text-sm text-gray-600">Subject: {subjects.data?.find((s) => s.id === h.subject_id)?.name ?? h.subject_id}</div>
        <div className="whitespace-pre-wrap text-sm">{h.description ?? "No description."}</div>
      </Card>
    </div>
  );
}
