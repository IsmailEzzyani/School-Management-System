import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { notificationsApi } from "../../api/endpoints";
import { Button, Card, Empty, ErrorState, PageHeader, Spinner } from "../../components/ui";

export default function StudentNotifications() {
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["notifications"], queryFn: () => notificationsApi.list({ page: 1, page_size: 50 }) });

  async function markRead(id: number) {
    await notificationsApi.markRead(id);
    qc.invalidateQueries({ queryKey: ["notifications"] });
    qc.invalidateQueries({ queryKey: ["unread-count"] });
  }
  async function markAll() {
    await notificationsApi.markAllRead();
    qc.invalidateQueries({ queryKey: ["notifications"] });
    qc.invalidateQueries({ queryKey: ["unread-count"] });
  }

  if (q.isLoading) return <Spinner />;
  if (q.isError) return <ErrorState message="Could not load notifications." />;
  const items = q.data?.items ?? [];
  const unread = items.filter((n) => !n.is_read).length;

  return (
    <div className="p-6">
      <PageHeader title="Notifications" subtitle={`${unread} unread`} action={<Button variant="secondary" onClick={markAll}>Mark all read</Button>} />
      {items.length === 0 ? <Empty /> : (
        <Card>
          <ul className="divide-y">
            {items.map((n) => (
              <li key={n.id} className={`flex items-start justify-between py-3 ${n.is_read ? "opacity-60" : ""}`}>
                <div>
                  <div className="flex items-center gap-2">
                    <span className="rounded bg-slate-200 px-2 py-0.5 text-xs">{n.type}</span>
                    {!n.is_read ? <span className="h-2 w-2 rounded-full bg-red-500" /> : null}
                  </div>
                  <div className="mt-1 text-sm">{n.message}</div>
                  {n.type === "homework" && n.related_id ? <Link to={`/student/homework/${n.related_id}`} className="text-xs text-blue-600 underline">homework detail</Link> : null}
                  <div className="text-xs text-gray-400">{new Date(n.created_at).toLocaleString()}</div>
                </div>
                {!n.is_read ? <Button variant="secondary" onClick={() => markRead(n.id)}>Mark read</Button> : null}
              </li>
            ))}
          </ul>
        </Card>
      )}
    </div>
  );
}
