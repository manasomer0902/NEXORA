
import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { ArrowRight, Eye, EyeOff, LockKeyhole, Mail } from "lucide-react";
import { loginCustomer } from "../services/account";
import "./AccountPages.css";

export default function LoginPage({ onLogin }) {
  const navigate = useNavigate();
  const location = useLocation();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(event) {
    event.preventDefault();
    setLoading(true);
    setError("");

    try {
      await loginCustomer({ email: email.trim(), password });
      await onLogin();

      navigate(location.state?.from?.pathname || "/account", {
        replace: true,
      });
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          "Unable to sign in. Check your details and try again."
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="account-page auth-page">
      <section className="auth-card">
        <span className="account-eyebrow">WELCOME BACK</span>
        <h1>Sign in to NEXORA.</h1>
        <p className="auth-intro">
          Access your orders, saved addresses and personal details.
        </p>

        <form onSubmit={handleSubmit} className="account-form">
          <label htmlFor="login-email">Email address</label>
          <div className="account-input-wrap">
            <Mail size={17} />
            <input
              id="login-email"
              type="email"
              autoComplete="email"
              required
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              placeholder="you@example.com"
            />
          </div>

          <label htmlFor="login-password">Password</label>
          <div className="account-input-wrap">
            <LockKeyhole size={17} />
            <input
              id="login-password"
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
              aria-label={showPassword ? "Hide password" : "Show password"}
            >
              {showPassword ? <EyeOff size={17} /> : <Eye size={17} />}
            </button>
          </div>

          {error && <p className="account-error" role="alert">{error}</p>}

          <button
            className="account-submit-button"
            type="submit"
            disabled={loading}
          >
            {loading ? "Signing in..." : "Sign in"}
            {!loading && <ArrowRight size={17} />}
          </button>
        </form>

        <p className="auth-switch">
          New to NEXORA? <Link to="/register">Create an account</Link>
        </p>
      </section>
    </main>
  );
}
