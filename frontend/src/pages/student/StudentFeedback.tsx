import { useQuery } from "@tanstack/react-query";
import { studentsApi } from "../../api/endpoints";
import { Card, Empty, ErrorState, PageHeader, Spinner } from "../../components/ui";

export default function StudentFeedback() {
  const q = useQuery({ queryKey: ["my-feedback"], queryFn: studentsApi.myFeedback });
  if (q.isLoading) return <Spinner />;
  if (q.isError) return <ErrorState message="Could not load feedback." />;
  const items = q.data ?? [];
  return (
    <div className="p-6">
      <PageHeader title="Teacher Feedback" subtitle="Private comments received" />
      {items.length === 0 ? <Empty label="No feedback yet." /> : (
        <Card>
          <ul className="divide-y">
            {items.map((f) => (
              <li key={f.id} className="py-3"><div className="text-sm">{f.text}</div><div className="text-xs text-gray-400">{new Date(f.created_at).toLocaleString()}</div></li>
            ))}
          </ul>
        </Card>
      )}
    </div>
  );
}
