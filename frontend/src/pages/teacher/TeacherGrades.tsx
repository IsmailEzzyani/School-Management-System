import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { classesApi, gradesApi, subjectsApi, teachersApi } from "../../api/endpoints";
import { Button, Card, Empty, ErrorState, Field, PageHeader, Spinner, inputClass } from "../../components/ui";
import type { Semester } from "../../types";

export default function TeacherGrades() {
  const qc = useQueryClient();
  const me = useQuery({ queryKey: ["teacher-me"], queryFn: teachersApi.me });
  const classes = useQuery({ queryKey: ["classes"], queryFn: () => classesApi.list() });
  const subjects = useQuery({ queryKey: ["subjects"], queryFn: subjectsApi.list });

  const tid = me.data?.id;
  const assignments = useQuery({ queryKey: ["assignments", tid], queryFn: () => teachersApi.assignments(tid!), enabled: !!tid });
  const myClassIds = (assignments.data ?? []).map((a) => a.class_id);
  const myClasses = (classes.data ?? []).filter((c) => myClassIds.length === 0 || myClassIds.includes(c.id));

  const [classId, setClassId] = useState<number | "">("");
  const [subjectId, setSubjectId] = useState<number | "">("");
  const [semester, setSemester] = useState<Semester>("S1");
  const [studentId, setStudentId] = useState<number | "">("");
  const [score, setScore] = useState("");
  const [comment, setComment] = useState("");
  const [err, setErr] = useState<string | null>(null);

  const roster = useQuery({ queryKey: ["roster", classId], queryFn: () => classesApi.roster(Number(classId)), enabled: classId !== "" });
  const grades = useQuery({
    queryKey: ["grades", classId, subjectId, semester],
    queryFn: () => gradesApi.list({ class_id: classId, subject_id: subjectId, semester }),
    enabled: classId !== "" && subjectId !== "",
  });

  async function addGrade() {
    setErr(null);
    if (classId === "" || subjectId === "" || studentId === "" || score === "") { setErr("Fill all fields"); return; }
    const n = Number(score);
    if (n < 0 || n > 20) { setErr("Score 0-20"); return; }
    try {
      await gradesApi.create({ student_id: Number(studentId), subject_id: Number(subjectId), class_id: Number(classId), semester, score: n, comment: comment || null });
      setScore(""); setComment("");
      qc.invalidateQueries({ queryKey: ["grades"] });
    } catch (e) { setErr("Could not add grade"); }
  }

  async function delGrade(id: number) { await gradesApi.remove(id); qc.invalidateQueries({ queryKey: ["grades"] }); }
  async function editScore(id: number, value: string) { const n = Number(value); if (n < 0 || n > 20) return; await gradesApi.update(id, { score: n }); qc.invalidateQueries({ queryKey: ["grades"] }); }

  if (me.isLoading) return <Spinner />;

  return (
    <div className="p-6">
      <PageHeader title="Grades" subtitle="Add / edit / delete per student per subject per semester (0–20)" />
      <Card title="Add grade">
        <div className="grid grid-cols-2 gap-3 md:grid-cols-5">
          <Field label="Class"><select className={inputClass} value={classId} onChange={(e) => setClassId(e.target.value ? Number(e.target.value) : "")}><option value="">—</option>{myClasses.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}</select></Field>
          <Field label="Subject"><select className={inputClass} value={subjectId} onChange={(e) => setSubjectId(e.target.value ? Number(e.target.value) : "")}><option value="">—</option>{(subjects.data ?? []).map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}</select></Field>
          <Field label="Semester"><select className={inputClass} value={semester} onChange={(e) => setSemester(e.target.value as Semester)}><option value="S1">S1</option><option value="S2">S2</option></select></Field>
          <Field label="Student"><select className={inputClass} value={studentId} onChange={(e) => setStudentId(e.target.value ? Number(e.target.value) : "")}><option value="">—</option>{(roster.data ?? []).map((s) => <option key={s.id} value={s.id}>{s.full_name}</option>)}</select></Field>
          <Field label="Score (0-20)"><input type="number" step="0.5" min={0} max={20} className={inputClass} value={score} onChange={(e) => setScore(e.target.value)} /></Field>
        </div>
        <Field label="Comment (optional)"><input className={inputClass} value={comment} onChange={(e) => setComment(e.target.value)} /></Field>
        {err ? <ErrorState message={err} /> : null}
        <Button onClick={addGrade}>Add grade</Button>
      </Card>

      {classId !== "" && subjectId !== "" ? (
        <Card title="Existing grades">
          {grades.isLoading ? <Spinner /> : !grades.data || grades.data.length === 0 ? <Empty /> : (
            <table className="w-full text-sm">
              <thead><tr className="text-left text-gray-500"><th>Student</th><th>Score</th><th>Comment</th><th></th></tr></thead>
              <tbody>
                {grades.data.map((g) => (
                  <tr key={g.id} className="border-t">
                    <td className="py-2">{(roster.data ?? []).find((s) => s.id === g.student_id)?.full_name ?? g.student_id}</td>
                    <td><input type="number" step="0.5" min={0} max={20} defaultValue={g.score} className="w-20 rounded border px-2 py-1" onBlur={(e) => editScore(g.id, e.target.value)} /></td><td>{g.comment ?? ""}</td>
                    <td><Button variant="danger" onClick={() => delGrade(g.id)}>Delete</Button></td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </Card>
      ) : null}
    </div>
  );
}
