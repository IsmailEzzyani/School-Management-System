import { Route, Routes } from "react-router-dom";
import { Layout } from "./components/Layout";
import { ProtectedRoute } from "./components/ProtectedRoute";

import Landing from "./pages/Landing";
import Login from "./pages/Login";
import Register from "./pages/Register";
import RegisterCreatePassword from "./pages/RegisterCreatePassword";
import ChangePassword from "./pages/ChangePassword";

import StudentDashboard from "./pages/student/StudentDashboard";
import StudentResults from "./pages/student/StudentResults";
import StudentProgram from "./pages/student/StudentProgram";
import StudentExams from "./pages/student/StudentExams";
import StudentNotifications from "./pages/student/StudentNotifications";
import StudentFeedback from "./pages/student/StudentFeedback";
import StudentYearResult from "./pages/student/StudentYearResult";
import StudentHomeworkDetail from "./pages/student/StudentHomeworkDetail";

import TeacherDashboard from "./pages/teacher/TeacherDashboard";
import TeacherClassDetail from "./pages/teacher/TeacherClassDetail";
import TeacherGrades from "./pages/teacher/TeacherGrades";
import TeacherFeedback from "./pages/teacher/TeacherFeedback";
import TeacherHomework from "./pages/teacher/TeacherHomework";
import TeacherProgram from "./pages/teacher/TeacherProgram";

import AdminDashboard from "./pages/admin/AdminDashboard";
import AdminRegistrations from "./pages/admin/AdminRegistrations";
import AdminStudents from "./pages/admin/AdminStudents";
import AdminTeachers from "./pages/admin/AdminTeachers";
import AdminClasses from "./pages/admin/AdminClasses";
import AdminLevels from "./pages/admin/AdminLevels";
import AdminSubjects from "./pages/admin/AdminSubjects";
import AdminPrograms from "./pages/admin/AdminPrograms";
import AdminExams from "./pages/admin/AdminExams";
import AdminAcademicYear from "./pages/admin/AdminAcademicYear";
import AdminPromotion from "./pages/admin/AdminPromotion";

export default function App() {
  return (
    <Routes>
      {/* Public */}
      <Route path="/" element={<Landing />} />
      <Route path="/register" element={<Register />} />
      <Route path="/register/create-password" element={<RegisterCreatePassword />} />
      <Route path="/login" element={<Login />} />

      {/* Change password (any authenticated role; forced when must_change_password) */}
      <Route element={<ProtectedRoute />}>
        <Route path="/change-password" element={<ChangePassword />} />
      </Route>

      {/* Shared layout + role guards */}
      <Route element={<ProtectedRoute roles={["student"]}><Layout /></ProtectedRoute>}>
        <Route path="/student/dashboard" element={<StudentDashboard />} />
        <Route path="/student/results" element={<StudentResults />} />
        <Route path="/student/program" element={<StudentProgram />} />
        <Route path="/student/exams" element={<StudentExams />} />
        <Route path="/student/notifications" element={<StudentNotifications />} />
        <Route path="/student/homework/:id" element={<StudentHomeworkDetail />} />
        <Route path="/student/feedback" element={<StudentFeedback />} />
        <Route path="/student/year-result" element={<StudentYearResult />} />
      </Route>

      <Route element={<ProtectedRoute roles={["teacher"]}><Layout /></ProtectedRoute>}>
        <Route path="/teacher/dashboard" element={<TeacherDashboard />} />
        <Route path="/teacher/classes/:id" element={<TeacherClassDetail />} />
        <Route path="/teacher/grades" element={<TeacherGrades />} />
        <Route path="/teacher/feedback" element={<TeacherFeedback />} />
        <Route path="/teacher/homework" element={<TeacherHomework />} />
        <Route path="/teacher/program" element={<TeacherProgram />} />
      </Route>

      <Route element={<ProtectedRoute roles={["admin"]}><Layout /></ProtectedRoute>}>
        <Route path="/admin/dashboard" element={<AdminDashboard />} />
        <Route path="/admin/registrations" element={<AdminRegistrations />} />
        <Route path="/admin/students" element={<AdminStudents />} />
        <Route path="/admin/teachers" element={<AdminTeachers />} />
        <Route path="/admin/classes" element={<AdminClasses />} />
        <Route path="/admin/levels" element={<AdminLevels />} />
        <Route path="/admin/subjects" element={<AdminSubjects />} />
        <Route path="/admin/programs" element={<AdminPrograms />} />
        <Route path="/admin/exams" element={<AdminExams />} />
        <Route path="/admin/academic-year" element={<AdminAcademicYear />} />
        <Route path="/admin/promotion" element={<AdminPromotion />} />
      </Route>
    </Routes>
  );
}
