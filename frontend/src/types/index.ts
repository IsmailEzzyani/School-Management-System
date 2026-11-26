export type Role = "student" | "teacher" | "admin";
export type UserStatus = "pending" | "active" | "disabled";
export type Semester = "S1" | "S2";
export type EnrollmentResult = "pending" | "passed" | "failed";
export type NotificationType = "homework" | "grade" | "feedback" | "system" | "approval";

export interface UserPublic {
  id: number;
  role: Role;
  email: string;
  status: UserStatus;
  must_change_password: boolean;
}

export interface MeResponse {
  user: UserPublic;
  profile: Record<string, unknown> | null;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  role: Role;
  must_change_password: boolean;
}

export interface Level {
  id: number;
  name: string;
}

export interface AcademicYear {
  id: number;
  label: string;
  start_date: string;
  end_date: string;
  is_current: boolean;
  weight_s1: string;
  weight_s2: string;
  passing_mark: string;
}

export interface SchoolClass {
  id: number;
  name: string;
  level_id: number;
  capacity: number;
  academic_year_id: number;
}

export interface Subject {
  id: number;
  name: string;
  coefficient: string;
}

export interface Student {
  id: number;
  user_id: number;
  student_code: string;
  full_name: string;
  age: number;
  phone: string;
  level_id: number | null;
  current_class_id: number | null;
  academic_year_id: number | null;
}

export interface StudentDetail extends Student {
  email: string;
  status: UserStatus;
  level_name: string | null;
  class_name: string | null;
  academic_year_label: string | null;
}

export interface Teacher {
  id: number;
  user_id: number;
  teacher_code: string;
  full_name: string;
  phone: string | null;
}

export interface TeacherDetail extends Teacher {
  email: string;
  status: UserStatus;
}

export interface TeacherAssignment {
  id: number;
  teacher_id: number;
  class_id: number;
  subject_id: number;
}

export interface Grade {
  id: number;
  student_id: number;
  subject_id: number;
  class_id: number;
  teacher_id: number;
  semester: Semester;
  score: string;
  comment: string | null;
  created_at: string;
}

export interface Notification {
  id: number;
  student_id: number;
  type: NotificationType;
  message: string;
  related_id: number | null;
  is_read: boolean;
  created_at: string;
}

export interface Homework {
  id: number;
  teacher_id: number;
  class_id: number;
  subject_id: number;
  title: string;
  description: string | null;
  due_date: string;
}

export interface Program {
  id: number;
  class_id: number;
  semester: Semester;
  subject_id: number;
  description: string | null;
}

export interface ExamPeriod {
  id: number;
  class_id: number;
  semester: Semester;
  start_date: string;
  end_date: string;
  label: string;
}

export interface Feedback {
  id: number;
  teacher_id: number;
  student_id: number;
  text: string;
  created_at: string;
}

export interface Page<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface PendingRegistration {
  id: number;
  student_code: string;
  full_name: string;
  age: number;
  phone: string;
  email: string;
  created_at: string | null;
}

export interface PromotionPreviewItem {
  student_id: number;
  student_code: string;
  full_name: string;
  class_id: number | null;
  class_name: string | null;
  level_id: number | null;
  level_name: string | null;
  s1_average: string | null;
  s2_average: string | null;
  year_average: string | null;
  incomplete: boolean;
  projected_result: string;
  target_level_id: number | null;
  target_level_name: string | null;
}

export interface PromotionPreview {
  academic_year_id: number;
  academic_year_label: string;
  passing_mark: string;
  weight_s1: string;
  weight_s2: string;
  already_applied: boolean;
  items: PromotionPreviewItem[];
}

export interface YearResult {
  status: "passed" | "failed";
  year_average: string;
  s1_average: string | null;
  s2_average: string | null;
  class_name: string | null;
  level_name: string | null;
  decided_at: string;
}
