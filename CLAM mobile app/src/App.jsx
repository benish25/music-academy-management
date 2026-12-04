import React, { useEffect } from "react";
import { BrowserRouter, Navigate, Route, Routes, useLocation, useNavigate } from "react-router-dom";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { registerBackButton } from "./utils/mobile";
import { ToastProvider } from "./components/Toast";
import ProtectedRoute from "./components/ProtectedRoute";
import LoginPage from "./pages/LoginPage";
import AdminDashboard from "./pages/AdminDashboard";
import ManagerDashboard from "./pages/ManagerDashboard";
import StaffDashboard from "./pages/StaffDashboard";
import StaffManagementPage from "./pages/StaffManagementPage";
import StaffProfilePage from "./pages/StaffProfilePage";
import StudentsPage from "./pages/StudentsPage";
import StudentProfilePage from "./pages/StudentProfilePage";
import SchedulesPage from "./pages/SchedulesPage";
import AttendancePage from "./pages/AttendancePage";
import EntryExitPage from "./pages/EntryExitPage";
import ReportsPage from "./pages/ReportsPage";
import NotificationsPage from "./pages/NotificationsPage";
import SettingsPage from "./pages/SettingsPage";

function BackButtonListener() {
  const navigate = useNavigate();
  const location = useLocation();
  useEffect(() => {
    return registerBackButton(navigate, () => location.pathname);
  }, [navigate, location.pathname]);
  return null;
}

function HomeRedirect() {
  const { user, loading } = useAuth();
  if (loading) return null;
  if (!user) return <Navigate to="/login" replace />;
  return (
    <Navigate
      to={
        user.role === "MAIN_ADMIN"
          ? "/admin/dashboard"
          : user.role === "MANAGER"
          ? "/manager/dashboard"
          : "/staff/dashboard"
      }
      replace
    />
  );
}

export default function App() {
  return (
    <AuthProvider>
      <ToastProvider>
        <BrowserRouter>
          <BackButtonListener />
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route path="/" element={<HomeRedirect />} />

            <Route
              path="/admin/dashboard"
              element={
                <ProtectedRoute allowedRoles={["MAIN_ADMIN"]}>
                  <AdminDashboard />
                </ProtectedRoute>
              }
            />
            <Route
              path="/manager/dashboard"
              element={
                <ProtectedRoute allowedRoles={["MANAGER", "MAIN_ADMIN"]}>
                  <ManagerDashboard />
                </ProtectedRoute>
              }
            />
            <Route
              path="/staff-management"
              element={
                <ProtectedRoute allowedRoles={["MAIN_ADMIN", "MANAGER"]}>
                  <StaffManagementPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/staff-management/:id"
              element={
                <ProtectedRoute allowedRoles={["MAIN_ADMIN", "MANAGER"]}>
                  <StaffProfilePage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/reports"
              element={
                <ProtectedRoute allowedRoles={["MAIN_ADMIN", "MANAGER"]}>
                  <ReportsPage />
                </ProtectedRoute>
              }
            />

            <Route
              path="/staff/dashboard"
              element={
                <ProtectedRoute allowedRoles={["STAFF", "MAIN_ADMIN", "MANAGER"]}>
                  <StaffDashboard />
                </ProtectedRoute>
              }
            />
            <Route
              path="/students"
              element={
                <ProtectedRoute allowedRoles={["MAIN_ADMIN", "MANAGER", "STAFF"]}>
                  <StudentsPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/students/:id"
              element={
                <ProtectedRoute allowedRoles={["MAIN_ADMIN", "MANAGER", "STAFF"]}>
                  <StudentProfilePage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/schedules"
              element={
                <ProtectedRoute allowedRoles={["MAIN_ADMIN", "MANAGER", "STAFF"]}>
                  <SchedulesPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/attendance"
              element={
                <ProtectedRoute allowedRoles={["MAIN_ADMIN", "MANAGER", "STAFF"]}>
                  <AttendancePage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/entry-exit"
              element={
                <ProtectedRoute allowedRoles={["MAIN_ADMIN", "MANAGER", "STAFF"]}>
                  <EntryExitPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/notifications"
              element={
                <ProtectedRoute allowedRoles={["MAIN_ADMIN", "MANAGER", "STAFF"]}>
                  <NotificationsPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/settings"
              element={
                <ProtectedRoute allowedRoles={["MAIN_ADMIN", "MANAGER", "STAFF"]}>
                  <SettingsPage />
                </ProtectedRoute>
              }
            />

            <Route path="*" element={<HomeRedirect />} />
          </Routes>
        </BrowserRouter>
      </ToastProvider>
    </AuthProvider>
  );
}
