import { useState } from "react";
import {
  ArrowRight,
  Eye,
  EyeOff,
  KeyRound,
  LockKeyhole,
  Mail,
} from "lucide-react";
import { useNavigate } from "react-router-dom";

import {
  getCurrentCustomer,
  loginAdmin,
} from "../../services/account";

import "./AdminLoginPage.css";

export default function AdminLoginPage({ onAuthenticated }) {
  const navigate = useNavigate();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(event) {
    event.preventDefault();

    if (loading) return;

    setLoading(true);
    setError("");

    try {
      await loginAdmin({
        email: email.trim(),
        password,
      });

      const response = await getCurrentCustomer();
      const user = response?.user || response;

      if (!user?.id || user.role !== "admin") {
        throw new Error("Administrator access could not be verified.");
      }

      await onAuthenticated(user);

      navigate("/admin", { replace: true });
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.message ||
          "Unable to sign in. Check your administrator credentials."
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="admin-login-page">
      <section className="admin-login-card">
        <a className="admin-login-brand" href="/">
          <span className="admin-login-brand-icon">N.</span>
          <span>
            NEXORA
            <small>ADMINISTRATION</small>
          </span>
        </a>

        <div className="admin-login-heading">
          <div className="admin-login-symbol">
            <KeyRound size={23} />
          </div>

          <span className="admin-login-eyebrow">
            RESTRICTED ACCESS
          </span>

          <h1>Administrator sign in.</h1>

          <p>
            Sign in with your private administrator credentials to
            access the NEXORA management workspace.
          </p>
        </div>

        <form onSubmit={handleSubmit} className="admin-login-form">
          <label htmlFor="admin-email">Administrator email</label>

          <div className="admin-login-input">
            <Mail size={17} />

            <input
              id="admin-email"
              type="email"
              autoComplete="username"
              required
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              placeholder="Administrator email"
            />
          </div>

          <label htmlFor="admin-password">Password</label>

          <div className="admin-login-input">
            <LockKeyhole size={17} />

            <input
              id="admin-password"
              type={showPassword ? "text" : "password"}
              autoComplete="current-password"
              required
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              placeholder="Enter your password"
            />

            <button
              type="button"
              onClick={() => setShowPassword((value) => !value)}
              aria-label={
                showPassword ? "Hide password" : "Show password"
              }
            >
              {showPassword ? <EyeOff size={17} /> : <Eye size={17} />}
            </button>
          </div>

          {error && (
            <p className="admin-login-error" role="alert">
              {error}
            </p>
          )}

          <button
            className="admin-login-submit"
            type="submit"
            disabled={loading}
          >
            {loading ? "Verifying access..." : "Access dashboard"}
            {!loading && <ArrowRight size={17} />}
          </button>
        </form>

        <div className="admin-login-security">
          <LockKeyhole size={14} />
          <span>Private administrator access</span>
        </div>

        <a className="admin-login-back" href="/">
          Return to NEXORA storefront
        </a>
      </section>
    </main>
  );
}
