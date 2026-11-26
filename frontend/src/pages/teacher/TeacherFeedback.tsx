import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { classesApi, feedbackApi, teachersApi } from "../../api/endpoints";
import { Button, Card, ErrorState, Field, PageHeader, Spinner, inputClass } from "../../components/ui";

export default function TeacherFeedback() {
  const qc = useQueryClient();
  const me = useQuery({ queryKey: ["teacher-me"], queryFn: teachersApi.me });
  const classes = useQuery({ queryKey: ["classes"], queryFn: () => classesApi.list() });
  const [classId, setClassId] = useState<number | "">("");
  const [studentId, setStudentId] = useState<number | "">("");
  const [text, setText] = useState("");
  const [err, setErr] = useState<string | null>(null);

  const roster = useQuery({ queryKey: ["roster", classId], queryFn: () => classesApi.roster(Number(classId)), enabled: classId !== "" });
  const given = useQuery({ queryKey: ["feedback-mine"], queryFn: feedbackApi.mine, enabled: !!me.data });

  async function submit() {
    setErr(null);
    if (studentId === "" || !text.trim()) { setErr("Pick a student and write feedback"); return; }
    try { await feedbackApi.create({ student_id: Number(studentId), text }); setText(""); qc.invalidateQueries({ queryKey: ["feedback-mine"] }); }
    catch { setErr("Could not send feedback"); }
  }

  if (me.isLoading) return <Spinner />;

  return (
    <div className="p-6">
      <PageHeader title="Feedback" subtitle="Private short text to any of your students" />
      <Card title="Send feedback">
        <Field label="Class"><select className={inputClass} value={classId} onChange={(e) => { setClassId(e.target.value ? Number(e.target.value) : ""); setStudentId(""); }}><option value="">—</option>{(classes.data ?? []).map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}</select></Field>
        <Field label="Student"><select className={inputClass} value={studentId} onChange={(e) => setStudentId(e.target.value ? Number(e.target.value) : "")}><option value="">—</option>{(roster.data ?? []).map((s) => <option key={s.id} value={s.id}>{s.full_name}</option>)}</select></Field>
        <Field label="Feedback"><textarea className={inputClass} rows={3} value={text} onChange={(e) => setText(e.target.value)} /></Field>
        {err ? <ErrorState message={err} /> : null}
        <Button onClick={submit}>Send</Button>
      </Card>
      <Card title="Feedback you've given">
        <ul className="divide-y text-sm">
          {(given.data ?? []).map((f) => (<li key={f.id} className="py-2">{f.text}<div className="text-xs text-gray-400">{new Date(f.created_at).toLocaleString()}</div></li>))}
        </ul>
      </Card>
    </div>
  );
}
