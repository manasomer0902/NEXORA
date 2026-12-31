
import { Navigate, useLocation } from "react-router-dom";

export default function AdminProtectedRoute({
  user,
  loading,
  children,
}) {
  const location = useLocation();

  if (loading) {
    return (
      <main className="admin-auth-loading">
        <div className="admin-loading-mark">N.</div>
        <p>Verifying administrator access...</p>
      </main>
    );
  }

  if (!user) {
    return (
      <Navigate
        to="/login"
        replace
        state={{ from: location }}
      />
    );
  }

  if (user.role !== "admin") {
    return <Navigate to="/" replace />;
  }

  return children;
}
