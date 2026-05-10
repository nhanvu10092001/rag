import { Routes, Route, Navigate } from "react-router-dom";
import { AuthProvider } from "./context/AuthContext";
import { AppThemeProvider } from "./context/ThemeContext";
import ProtectedRoute from "./components/ProtectedRoute";
import DashboardLayout from "./layouts/DashboardLayout";
import ChatLayout from "./layouts/ChatLayout";
import SignIn from "./pages/SignIn";
import SignUp from "./pages/SignUp";
import Dashboard from "./pages/Dashboard";
import Accounts from "./pages/Accounts";
import Profile from "./pages/Profile";
import ChatbotApp from "./pages/ChatbotApp";
import ImageApp from "./pages/ImageApp";
import AdminDashboard from "./pages/AdminDashboard";

export default function App() {
  return (
    <AppThemeProvider>
      <AuthProvider>
        <Routes>
          {/* Public routes */}
          <Route path="/sign-in" element={<SignIn />} />
          <Route path="/sign-up" element={<SignUp />} />

          {/* Chatbot: standalone full-viewport layout */}
          <Route path="/chatbot" element={<ProtectedRoute><ChatLayout /></ProtectedRoute>}>
            <Route index element={<ChatbotApp />} />
          </Route>

          {/* Other protected routes: dashboard layout */}
          <Route path="/" element={<ProtectedRoute><DashboardLayout /></ProtectedRoute>}>
            <Route index element={<Navigate to="/dashboard" replace />} />
            <Route path="dashboard" element={<Dashboard />} />
            <Route path="accounts" element={<Accounts />} />
            <Route path="profile" element={<Profile />} />
            <Route path="image" element={<ImageApp />} />
            <Route path="admin" element={<AdminDashboard />} />
          </Route>

          {/* Fallback */}
          <Route path="*" element={<Navigate to="/dashboard" replace />} />
        </Routes>
      </AuthProvider>
    </AppThemeProvider>
  );
}
