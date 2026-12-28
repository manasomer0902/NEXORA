
import { Navigate, useLocation } from "react-router-dom";

export default function ProtectedRoute({ user, loading, children }) {
  const location = useLocation();

  if (loading) {
    return (
      <main className="account-page">
        <div className="account-loading">Checking your account...</div>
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

  return children;
}
