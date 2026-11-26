import { api } from "./client";
import type {
  AcademicYear,
  ExamPeriod,
  Feedback,
  Grade,
  Homework,
  Level,
  MeResponse,
  Notification,
  Page,
  PendingRegistration,
  Program,
  PromotionPreview,
  SchoolClass,
  Student,
  StudentDetail,
  Subject,
  Teacher,
  TeacherAssignment,
  TeacherDetail,
  TokenResponse,
  YearResult,
} from "../types";

const v1 = ""; // baseURL already includes /api/v1

// ---------------- Auth ----------------
export const authApi = {
  registerStep1: (data: { full_name: string; age: number; phone: string; email: string }) =>
    api.post<{ student_code: string; message: string }>(`${v1}/auth/register/student/step1`, data).then((r) => r.data),
  registerStep2: (data: { student_code: string; password: string; confirm_password: string }) =>
    api.post(`${v1}/auth/register/student/step2`, data).then((r) => r.data),
  login: (identifier: string, password: string) =>
    api.post<TokenResponse>(`${v1}/auth/login`, { identifier, password }).then((r) => r.data),
  refresh: (refresh_token: string) =>
    api.post<TokenResponse>(`${v1}/auth/refresh`, { refresh_token }).then((r) => r.data),
  logout: (refresh_token?: string) => api.post(`${v1}/auth/logout`, { refresh_token }).then((r) => r.data),
  changePassword: (data: { current_password?: string; new_password: string; confirm_password?: string }) =>
    api.post(`${v1}/auth/change-password`, data).then((r) => r.data),
  me: () => api.get<MeResponse>(`${v1}/auth/me`).then((r) => r.data),
};

// ---------------- Reference data ----------------
export const levelsApi = {
  list: () => api.get<Level[]>(`${v1}/levels`).then((r) => r.data),
  create: (name: string) => api.post<Level>(`${v1}/levels`, { name }).then((r) => r.data),
  update: (id: number, name: string) => api.patch<Level>(`${v1}/levels/${id}`, { name }).then((r) => r.data),
  remove: (id: number) => api.delete(`${v1}/levels/${id}`).then((r) => r.data),
};

export const subjectsApi = {
  list: () => api.get<Subject[]>(`${v1}/subjects`).then((r) => r.data),
  create: (data: { name: string; coefficient: number }) => api.post<Subject>(`${v1}/subjects`, data).then((r) => r.data),
  update: (id: number, data: { name?: string; coefficient?: number | string }) => api.patch<Subject>(`${v1}/subjects/${id}`, data).then((r) => r.data),
  remove: (id: number) => api.delete(`${v1}/subjects/${id}`).then((r) => r.data),
};

export const yearsApi = {
  list: () => api.get<AcademicYear[]>(`${v1}/academic-years`).then((r) => r.data),
  current: () => api.get<AcademicYear | null>(`${v1}/academic-years/current`).then((r) => r.data),
  create: (data: Partial<AcademicYear>) => api.post<AcademicYear>(`${v1}/academic-years`, data).then((r) => r.data),
  update: (id: number, data: Partial<AcademicYear>) => api.patch<AcademicYear>(`${v1}/academic-years/${id}`, data).then((r) => r.data),
  setCurrent: (id: number) => api.post<AcademicYear>(`${v1}/academic-years/${id}/set-current`).then((r) => r.data),
};

export const classesApi = {
  list: (params?: { level_id?: number; academic_year_id?: number }) =>
    api.get<SchoolClass[]>(`${v1}/classes`, { params }).then((r) => r.data),
  get: (id: number) => api.get<SchoolClass>(`${v1}/classes/${id}`).then((r) => r.data),
  create: (data: Partial<SchoolClass>) => api.post<SchoolClass>(`${v1}/classes`, data).then((r) => r.data),
  update: (id: number, data: Partial<SchoolClass>) => api.patch<SchoolClass>(`${v1}/classes/${id}`, data).then((r) => r.data),
  remove: (id: number) => api.delete(`${v1}/classes/${id}`).then((r) => r.data),
  roster: (id: number) => api.get<{ id: number; student_code: string; full_name: string }[]>(`${v1}/classes/${id}/roster`).then((r) => r.data),
  assign: (data: { level_id: number; academic_year_id?: number; student_ids?: number[] }) =>
    api.post(`${v1}/classes/assign`, data).then((r) => r.data),
};

// ---------------- Students ----------------
export const studentsApi = {
  list: (params: Record<string, unknown>) => api.get<Page<Student>>(`${v1}/students`, { params }).then((r) => r.data),
  get: (id: number) => api.get<StudentDetail>(`${v1}/students/${id}`).then((r) => r.data),
  me: () => api.get<StudentDetail>(`${v1}/students/me`).then((r) => r.data),
  myResults: () => api.get(`${v1}/students/me/results`).then((r) => r.data),
  myYearResult: () => api.get<YearResult | null>(`${v1}/students/me/year-result`).then((r) => r.data),
  myFeedback: () => api.get<Feedback[]>(`${v1}/students/me/feedback`).then((r) => r.data),
  create: (data: Partial<Student> & { email: string; password?: string }) => api.post<StudentDetail>(`${v1}/students`, data).then((r) => r.data),
  update: (id: number, data: Partial<Student>) => api.patch<StudentDetail>(`${v1}/students/${id}`, data).then((r) => r.data),
  assignClass: (id: number, current_class_id: number | null) => api.post<StudentDetail>(`${v1}/students/${id}/assign-class`, { current_class_id }).then((r) => r.data),
  remove: (id: number) => api.delete(`${v1}/students/${id}`).then((r) => r.data),
};

// ---------------- Teachers ----------------
export const teachersApi = {
  list: (params?: { page?: number; page_size?: number; search?: string }) => api.get<Page<Teacher>>(`${v1}/teachers`, { params }).then((r) => r.data),
  get: (id: number) => api.get<TeacherDetail>(`${v1}/teachers/${id}`).then((r) => r.data),
  me: () => api.get<TeacherDetail>(`${v1}/teachers/me`).then((r) => r.data),
  create: (data: { full_name: string; email: string; phone?: string; temp_password?: string }) =>
    api.post<TeacherDetail & { temp_password: string }>(`${v1}/teachers`, data).then((r) => r.data),
  update: (id: number, data: Partial<Teacher>) => api.patch<TeacherDetail>(`${v1}/teachers/${id}`, data).then((r) => r.data),
  remove: (id: number) => api.delete(`${v1}/teachers/${id}`).then((r) => r.data),
  assignments: (id: number) => api.get<TeacherAssignment[]>(`${v1}/teachers/${id}/assignments`).then((r) => r.data),
  createAssignment: (data: { teacher_id: number; class_id: number; subject_id: number }) =>
    api.post<TeacherAssignment>(`${v1}/teachers/assignments`, data).then((r) => r.data),
  deleteAssignment: (id: number) => api.delete(`${v1}/teachers/assignments/${id}`).then((r) => r.data),
};

// ---------------- Grades ----------------
export const gradesApi = {
  list: (params?: Record<string, unknown>) => api.get<Grade[]>(`${v1}/grades`, { params }).then((r) => r.data),
  create: (data: { student_id: number; subject_id: number; class_id: number; semester: string; score: number; comment?: string | null }) =>
    api.post<Grade>(`${v1}/grades`, data).then((r) => r.data),
  update: (id: number, data: { score?: number | string; comment?: string | null; semester?: string; subject_id?: number }) =>
    api.patch<Grade>(`${v1}/grades/${id}`, data).then((r) => r.data),
  remove: (id: number) => api.delete(`${v1}/grades/${id}`).then((r) => r.data),
};

// ---------------- Homework ----------------
export const homeworkApi = {
  list: (params?: { class_id?: number; mine?: boolean }) => api.get<Homework[]>(`${v1}/homework`, { params }).then((r) => r.data),
  get: (id: number) => api.get<Homework>(`${v1}/homework/${id}`).then((r) => r.data),
  create: (data: Partial<Homework>) => api.post<Homework>(`${v1}/homework`, data).then((r) => r.data),
  update: (id: number, data: Partial<Homework>) => api.patch<Homework>(`${v1}/homework/${id}`, data).then((r) => r.data),
  remove: (id: number) => api.delete(`${v1}/homework/${id}`).then((r) => r.data),
};

// ---------------- Feedback ----------------
export const feedbackApi = {
  create: (data: { student_id: number; text: string }) => api.post<Feedback>(`${v1}/feedback`, data).then((r) => r.data),
  forStudent: (id: number) => api.get<Feedback[]>(`${v1}/feedback/student/${id}`).then((r) => r.data),
  mine: () => api.get<Feedback[]>(`${v1}/feedback/teacher/mine`).then((r) => r.data),
  myFeedback: () => api.get<Feedback[]>(`${v1}/students/me/feedback`).then((r) => r.data),
};

// ---------------- Notifications ----------------
export const notificationsApi = {
  list: (params?: { page?: number; page_size?: number; unread_only?: boolean }) =>
    api.get<Page<Notification>>(`${v1}/notifications`, { params }).then((r) => r.data),
  unreadCount: () => api.get<{ unread: number }>(`${v1}/notifications/unread-count`).then((r) => r.data),
  markRead: (id: number) => api.post<Notification>(`${v1}/notifications/${id}/read`).then((r) => r.data),
  markAllRead: () => api.post(`${v1}/notifications/read-all`).then((r) => r.data),
  broadcast: (data: { class_id: number; message: string; type?: string }) => api.post(`${v1}/notifications/broadcast`, data).then((r) => r.data),
};

// ---------------- Programs / Exams ----------------
export const programsApi = {
  list: (params?: { class_id?: number; semester?: string }) => api.get<Program[]>(`${v1}/programs`, { params }).then((r) => r.data),
  create: (data: Partial<Program>) => api.post<Program>(`${v1}/programs`, data).then((r) => r.data),
  update: (id: number, data: Partial<Program>) => api.patch<Program>(`${v1}/programs/${id}`, data).then((r) => r.data),
  remove: (id: number) => api.delete(`${v1}/programs/${id}`).then((r) => r.data),
};

export const examsApi = {
  list: (params?: { class_id?: number; semester?: string }) => api.get<ExamPeriod[]>(`${v1}/exam-periods`, { params }).then((r) => r.data),
  create: (data: Partial<ExamPeriod>) => api.post<ExamPeriod>(`${v1}/exam-periods`, data).then((r) => r.data),
  update: (id: number, data: Partial<ExamPeriod>) => api.patch<ExamPeriod>(`${v1}/exam-periods/${id}`, data).then((r) => r.data),
  remove: (id: number) => api.delete(`${v1}/exam-periods/${id}`).then((r) => r.data),
};

// ---------------- Admin ----------------
export const adminApi = {
  dashboard: () => api.get(`${v1}/admin/dashboard`).then((r) => r.data),
  pendingRegistrations: () => api.get<PendingRegistration[]>(`${v1}/admin/registrations`).then((r) => r.data),
  pendingCount: () => api.get<{ pending: number }>(`${v1}/admin/registrations/count`).then((r) => r.data),
  approve: (id: number, data: { level_id: number; academic_year_id?: number; current_class_id?: number }) =>
    api.post(`${v1}/admin/registrations/${id}/approve`, data).then((r) => r.data),
  reject: (id: number, reason: string) => api.post(`${v1}/admin/registrations/${id}/reject`, { reason }).then((r) => r.data),
  promotionPreview: (academic_year_id: number) => api.get<PromotionPreview>(`${v1}/admin/promotion/preview`, { params: { academic_year_id } }).then((r) => r.data),
  promotionApply: (data: { academic_year_id: number; target_academic_year_id: number; overrides?: { student_id: number; result: string }[]; include_incomplete?: boolean }) =>
    api.post(`${v1}/admin/promotion/apply`, data).then((r) => r.data),
};
