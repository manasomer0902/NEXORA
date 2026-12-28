
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowRight, Eye, EyeOff, LockKeyhole, Mail, UserRound } from "lucide-react";
import { registerCustomer } from "../services/account";
import "./AccountPages.css";

export default function RegisterPage({ onLogin }) {
  const navigate = useNavigate();

  const [form, setForm] = useState({
    full_name: "",
    email: "",
    password: "",
    confirmPassword: "",
  });

  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  function updateField(event) {
    setForm((current) => ({
      ...current,
      [event.target.name]: event.target.value,
    }));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");

    if (form.password.length < 8) {
      setError("Password must contain at least 8 characters.");
      return;
    }

    if (form.password !== form.confirmPassword) {
      setError("Your passwords do not match.");
      return;
    }

    setLoading(true);

    try {
      await registerCustomer({
        full_name: form.full_name.trim(),
        email: form.email.trim(),
        password: form.password,
      });

      // Registration does not assume the customer is automatically authenticated.
      await onLogin();
      navigate("/account", { replace: true });
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          "Unable to create your account. Please try again."
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="account-page auth-page">
      <section className="auth-card">
        <span className="account-eyebrow">JOIN NEXORA</span>
        <h1>Create your account.</h1>
        <p className="auth-intro">
          A more personal way to shop and manage your orders.
        </p>

        <form onSubmit={handleSubmit} className="account-form">
          <label htmlFor="register-name">Full name</label>
          <div className="account-input-wrap">
            <UserRound size={17} />
            <input
              id="register-name"
              name="full_name"
              autoComplete="name"
              required
              value={form.full_name}
              onChange={updateField}
              placeholder="Your full name"
            />
          </div>

          <label htmlFor="register-email">Email address</label>
          <div className="account-input-wrap">
            <Mail size={17} />
            <input
              id="register-email"
              name="email"
              type="email"
              autoComplete="email"
              required
              value={form.email}
              onChange={updateField}
              placeholder="you@example.com"
            />
          </div>

          <label htmlFor="register-password">Password</label>
          <div className="account-input-wrap">
            <LockKeyhole size={17} />
            <input
              id="register-password"
              name="password"
              type={showPassword ? "text" : "password"}
              autoComplete="new-password"
              minLength={8}
              required
              value={form.password}
              onChange={updateField}
              placeholder="At least 8 characters"
            />
            <button
              type="button"
              onClick={() => setShowPassword((value) => !value)}
              aria-label={showPassword ? "Hide password" : "Show password"}
            >
              {showPassword ? <EyeOff size={17} /> : <Eye size={17} />}
            </button>
          </div>

          <label htmlFor="register-confirm">Confirm password</label>
          <div className="account-input-wrap">
            <LockKeyhole size={17} />
            <input
              id="register-confirm"
              name="confirmPassword"
              type="password"
              autoComplete="new-password"
              required
              value={form.confirmPassword}
              onChange={updateField}
              placeholder="Repeat your password"
            />
          </div>

          {error && <p className="account-error" role="alert">{error}</p>}

          <button
            className="account-submit-button"
            type="submit"
            disabled={loading}
          >
            {loading ? "Creating account..." : "Create account"}
            {!loading && <ArrowRight size={17} />}
          </button>
        </form>

        <p className="auth-switch">
          Already have an account? <Link to="/login">Sign in</Link>
        </p>
      </section>
    </main>
  );
}
