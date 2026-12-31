
import { useEffect, useState } from "react";
import { Navigate, Route, Routes } from "react-router-dom";

import { getCurrentCustomer } from "../../services/account";
import AdminProtectedRoute from "./AdminProtectedRoute";
import AdminLayout from "./AdminLayout";
import AdminDashboardPage from "../../pages/admin/AdminDashboardPage";

export default function AdminSession() {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;

    getCurrentCustomer()
      .then((response) => {
        if (active) {
          setUser(response?.user || response || null);
        }
      })
      .catch(() => {
        if (active) setUser(null);
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, []);

  return (
    <AdminProtectedRoute user={user} loading={loading}>
      <Routes>
        <Route element={<AdminLayout user={user} />}>
          <Route index element={<AdminDashboardPage />} />
          <Route path="*" element={<Navigate to="/admin" replace />} />
        </Route>
      </Routes>
    </AdminProtectedRoute>
  );
}
