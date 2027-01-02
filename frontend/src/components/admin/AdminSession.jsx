import { useCallback, useEffect, useState } from "react";
import {
  Navigate,
  Route,
  Routes,
  useLocation,
} from "react-router-dom";

import { getCurrentCustomer } from "../../services/account";
import AdminProtectedRoute from "./AdminProtectedRoute";
import AdminLayout from "./AdminLayout";
import AdminDashboardPage from "../../pages/admin/AdminDashboardPage";
import AdminLoginPage from "../../pages/admin/AdminLoginPage";

export default function AdminSession() {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  const location = useLocation();
  const isLoginPage = location.pathname === "/admin/login";

  const refreshAdmin = useCallback(async () => {
    const response = await getCurrentCustomer();
    const currentUser = response?.user || response;

    if (!currentUser?.id || currentUser.role !== "admin") {
      throw new Error("Administrator access could not be verified.");
    }

    setUser(currentUser);
    return currentUser;
  }, []);

  useEffect(() => {
    let active = true;

    async function loadSession() {
      try {
        const response = await getCurrentCustomer();
        const currentUser = response?.user || response;

        if (active) {
          setUser(
            currentUser?.role === "admin" ? currentUser : null
          );
        }
      } catch {
        if (active) {
          setUser(null);
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    loadSession();

    return () => {
      active = false;
    };
  }, []);

  if (loading) {
    return (
      <main className="admin-auth-loading">
        <div className="admin-loading-mark">N.</div>
        <p>Verifying administrator access...</p>
      </main>
    );
  }

  if (isLoginPage) {
    if (user?.role === "admin") {
      return <Navigate to="/admin" replace />;
    }

    return (
      <AdminLoginPage
        onAuthenticated={refreshAdmin}
      />
    );
  }

  return (
    <AdminProtectedRoute user={user} loading={loading}>
      <Routes>
        <Route element={<AdminLayout user={user} />}>
          <Route index element={<AdminDashboardPage />} />
          <Route
            path="*"
            element={<Navigate to="/admin" replace />}
          />
        </Route>
      </Routes>
    </AdminProtectedRoute>
  );
}
