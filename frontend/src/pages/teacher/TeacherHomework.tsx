import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { classesApi, homeworkApi, subjectsApi, teachersApi } from "../../api/endpoints";
import { Button, Card, Empty, ErrorState, Field, PageHeader, Spinner, inputClass } from "../../components/ui";

export default function TeacherHomework() {
  const qc = useQueryClient();
  const me = useQuery({ queryKey: ["teacher-me"], queryFn: teachersApi.me });
  const classes = useQuery({ queryKey: ["classes"], queryFn: () => classesApi.list() });
  const subjects = useQuery({ queryKey: ["subjects"], queryFn: subjectsApi.list });
  const tid = me.data?.id;
  const list = useQuery({ queryKey: ["homework-mine", tid], queryFn: () => homeworkApi.list({ mine: true }), enabled: !!tid });

  const [classId, setClassId] = useState<number | "">("");
  const [subjectId, setSubjectId] = useState<number | "">("");
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [due, setDue] = useState("");
  const [err, setErr] = useState<string | null>(null);

  async function create() {
    setErr(null);
    if (classId === "" || subjectId === "" || !title || !due) { setErr("Fill required fields"); return; }
    try {
      await homeworkApi.create({ class_id: Number(classId), subject_id: Number(subjectId), title, description: description || null, due_date: due });
      setTitle(""); setDescription(""); setDue("");
      qc.invalidateQueries({ queryKey: ["homework-mine"] });
    } catch { setErr("Could not create homework"); }
  }

  async function remove(id: number) { await homeworkApi.remove(id); qc.invalidateQueries({ queryKey: ["homework-mine"] }); }

  if (me.isLoading) return <Spinner />;

  return (
    <div className="p-6">
      <PageHeader title="Homework" subtitle="Posting homework notifies every student in the class" />
      <Card title="Create homework">
        <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
          <Field label="Class"><select className={inputClass} value={classId} onChange={(e) => setClassId(e.target.value ? Number(e.target.value) : "")}><option value="">—</option>{(classes.data ?? []).map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}</select></Field>
          <Field label="Subject"><select className={inputClass} value={subjectId} onChange={(e) => setSubjectId(e.target.value ? Number(e.target.value) : "")}><option value="">—</option>{(subjects.data ?? []).map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}</select></Field>
          <Field label="Title"><input className={inputClass} value={title} onChange={(e) => setTitle(e.target.value)} /></Field>
          <Field label="Due date"><input type="date" className={inputClass} value={due} onChange={(e) => setDue(e.target.value)} /></Field>
        </div>
        <Field label="Description"><textarea className={inputClass} rows={2} value={description} onChange={(e) => setDescription(e.target.value)} /></Field>
        {err ? <ErrorState message={err} /> : null}
        <Button onClick={create}>Create</Button>
      </Card>
      <Card title="My homework">
        {!list.data || list.data.length === 0 ? <Empty /> : (
          <table className="w-full text-sm"><thead><tr className="text-left text-gray-500"><th>Title</th><th>Class</th><th>Due</th><th></th></tr></thead>
            <tbody>{list.data.map((h) => (<tr key={h.id} className="border-t"><td className="py-2">{h.title}</td><td>{(classes.data ?? []).find((c) => c.id === h.class_id)?.name ?? h.class_id}</td><td>{h.due_date}</td><td><Button variant="danger" onClick={() => remove(h.id)}>Delete</Button></td></tr>))}</tbody>
          </table>
        )}
      </Card>
    </div>
  );
}
