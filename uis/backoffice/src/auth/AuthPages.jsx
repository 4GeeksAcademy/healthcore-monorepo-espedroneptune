import { useState } from "react";
import { apiJson } from "./api.js";
import { useAuth } from "./AuthContext.jsx";

function AuthFrame({ title, subtitle, children }) {
  return <main className="auth-page"><section className="auth-card" aria-labelledby="auth-title"><a className="brand auth-brand" href="/" aria-label="HealthCore home"><span className="brand-mark" aria-hidden="true">HC</span><span className="brand-copy"><strong>HealthCore</strong><small>OPERATIONS</small></span></a><p className="eyebrow">HEALTHCORE DIGITAL</p><h1 id="auth-title">{title}</h1><p className="auth-intro">{subtitle}</p>{children}</section></main>;
}

function ErrorSummary({ children }) {
  return children ? <p role="alert" className="auth-error">{children}</p> : null;
}

export function LoginPage({ navigate }) {
  const { login } = useAuth();
  const [values, setValues] = useState({ email: "", password: "" });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function submit(event) {
    event.preventDefault();
    setError("");
    if (!/^\S+@\S+\.\S+$/.test(values.email.trim())) { setError("Enter a valid email address."); return; }
    if (!values.password) { setError("Enter your password."); return; }
    setLoading(true);
    try {
      await login(values.email.trim(), values.password);
      navigate("/");
    } catch {
      setError("Unable to sign in. Check your credentials and try again.");
    } finally { setLoading(false); }
  }

  return <AuthFrame title="Sign in" subtitle="Use your HealthCore account to access operations tools.">
    <form className="auth-form" onSubmit={submit} noValidate>
      <ErrorSummary>{error}</ErrorSummary>
      <label htmlFor="login-email">Email</label><input id="login-email" type="email" autoComplete="email" required value={values.email} onChange={(event) => setValues({ ...values, email: event.target.value })} />
      <label htmlFor="login-password">Password</label><input id="login-password" type="password" autoComplete="current-password" required value={values.password} onChange={(event) => setValues({ ...values, password: event.target.value })} />
      <p className="auth-inline-link"><a href="/forgot-password" onClick={(event) => { event.preventDefault(); navigate("/forgot-password"); }}>Forgot your password?</a></p>
      <button className="supplier-submit auth-submit" type="submit" disabled={loading}>{loading ? "Signing in…" : "Sign in"}</button>
    </form>
    <p className="auth-switch">New to HealthCore? <a href="/register" onClick={(event) => { event.preventDefault(); navigate("/register"); }}>Create an account</a></p>
  </AuthFrame>;
}

export function ForgotPasswordPage({ navigate }) {
  const [email, setEmail] = useState("");
  const [loading, setLoading] = useState(false);
  const [submitted, setSubmitted] = useState(false);
  const [error, setError] = useState("");

  async function submit(event) {
    event.preventDefault();
    setError("");
    if (!/^\S+@\S+\.\S+$/.test(email.trim())) {
      setError("Enter a valid email address.");
      return;
    }
    setLoading(true);
    try {
      await apiJson("/auth/forgot-password", "POST", { email: email.trim() }, { publicRequest: true });
      setSubmitted(true);
    } catch {
      // Keep the public response generic, including provider/network failures.
      setError("We could not process that request right now. Please try again shortly.");
    } finally {
      setLoading(false);
    }
  }

  return <AuthFrame title="Reset your password" subtitle="Enter your account email and we’ll send instructions if it’s registered.">
    {submitted ? <p role="status" className="auth-success">If that email address is registered, you will receive a password reset link shortly.</p> : <form className="auth-form" onSubmit={submit} noValidate>
      <ErrorSummary>{error}</ErrorSummary>
      <label htmlFor="forgot-email">Email</label><input id="forgot-email" type="email" autoComplete="email" required value={email} onChange={(event) => setEmail(event.target.value)} />
      <button className="supplier-submit auth-submit" type="submit" disabled={loading}>{loading ? "Sending…" : "Send reset link"}</button>
    </form>}
    <p className="auth-switch"><a href="/login" onClick={(event) => { event.preventDefault(); navigate("/login"); }}>Back to sign in</a></p>
  </AuthFrame>;
}

export function ResetPasswordPage({ navigate, token }) {
  const [password, setPassword] = useState("");
  const [confirmation, setConfirmation] = useState("");
  const [loading, setLoading] = useState(false);
  const [success, setSuccess] = useState(false);
  const [error, setError] = useState(token ? "" : "This password reset link is missing its token.");

  async function submit(event) {
    event.preventDefault();
    setError("");
    if (!token) { setError("This password reset link is missing its token."); return; }
    if (password.length < 8 || password.length > 128) { setError("Password must be between 8 and 128 characters."); return; }
    if (password !== confirmation) { setError("The passwords do not match."); return; }
    setLoading(true);
    try {
      await apiJson("/auth/reset-password", "POST", { token, new_password: password }, { publicRequest: true });
      setSuccess(true);
      window.setTimeout(() => navigate("/login"), 1800);
    } catch {
      setError("This reset link is invalid, expired, or already used. Request a new one to continue.");
    } finally { setLoading(false); }
  }

  return <AuthFrame title="Choose a new password" subtitle="Reset links expire after a short time and can only be used once.">
    {success ? <p role="status" className="auth-success">Your password was updated. Redirecting you to sign in…</p> : <>
      <form className="auth-form" onSubmit={submit} noValidate>
        <ErrorSummary>{error}</ErrorSummary>
        <label htmlFor="reset-password">New password</label><input id="reset-password" type="password" autoComplete="new-password" minLength="8" maxLength="128" required value={password} onChange={(event) => setPassword(event.target.value)} />
        <label htmlFor="reset-confirm">Confirm new password</label><input id="reset-confirm" type="password" autoComplete="new-password" maxLength="128" required value={confirmation} onChange={(event) => setConfirmation(event.target.value)} />
        <button className="supplier-submit auth-submit" type="submit" disabled={loading || !token}>{loading ? "Updating…" : "Update password"}</button>
      </form>
      {error && <p className="auth-switch"><a href="/forgot-password" onClick={(event) => { event.preventDefault(); navigate("/forgot-password"); }}>Request a new reset link</a></p>}
    </>}
  </AuthFrame>;
}

export function ChangePasswordPage() {
  const [values, setValues] = useState({ current_password: "", new_password: "", confirm_password: "" });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  async function submit(event) {
    event.preventDefault();
    setError("");
    setMessage("");
    if (!values.current_password || !values.new_password || !values.confirm_password) { setError("Complete all password fields."); return; }
    if (values.new_password.length < 8 || values.new_password.length > 128) { setError("Password must be between 8 and 128 characters."); return; }
    if (values.new_password !== values.confirm_password) { setError("The new passwords do not match."); return; }
    setLoading(true);
    try {
      await apiJson("/auth/change-password", "POST", { current_password: values.current_password, new_password: values.new_password });
      setValues({ current_password: "", new_password: "", confirm_password: "" });
      setMessage("Your password has been changed successfully.");
    } catch (cause) {
      setError(cause.status === 400 ? "Your current password is incorrect, or the new password is invalid." : cause.message || "Could not change your password.");
    } finally { setLoading(false); }
  }

  return <main className="supplier-container profile-container">
    <header className="supplier-header"><p className="eyebrow">ACCOUNT</p><h1>Change password</h1><p>Choose a new password for your HealthCore account.</p></header>
    {error && <ErrorSummary>{error}</ErrorSummary>}{message && <p role="status" className="auth-success">{message}</p>}
    <form className="supplier-form profile-form" onSubmit={submit} noValidate>
      <label htmlFor="current-password">Current password<input id="current-password" type="password" autoComplete="current-password" maxLength="128" required value={values.current_password} onChange={(event) => setValues({ ...values, current_password: event.target.value })} /></label>
      <label htmlFor="new-password">New password<input id="new-password" type="password" autoComplete="new-password" minLength="8" maxLength="128" required value={values.new_password} onChange={(event) => setValues({ ...values, new_password: event.target.value })} /></label>
      <label htmlFor="confirm-password">Confirm new password<input id="confirm-password" type="password" autoComplete="new-password" maxLength="128" required value={values.confirm_password} onChange={(event) => setValues({ ...values, confirm_password: event.target.value })} /></label>
      <button className="supplier-submit" type="submit" disabled={loading}>{loading ? "Updating…" : "Change password"}</button>
    </form>
  </main>;
}

export function RegisterPage({ navigate }) {
  const { register, login } = useAuth();
  const [values, setValues] = useState({ email: "", password: "", name: "", phone: "", address: "" });
  const [errors, setErrors] = useState({});
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  function validate() {
    const next = {};
    if (!/^\S+@\S+\.\S+$/.test(values.email.trim())) next.email = "Enter a valid email address.";
    if (values.password.length < 8 || values.password.length > 128) next.password = "Password must be between 8 and 128 characters.";
    if (values.name.length > 200) next.name = "Name must be 200 characters or fewer.";
    if (values.phone.length > 40) next.phone = "Phone must be 40 characters or fewer.";
    if (values.address.length > 500) next.address = "Address must be 500 characters or fewer.";
    setErrors(next);
    return Object.keys(next).length === 0;
  }

  async function submit(event) {
    event.preventDefault();
    setError("");
    if (!validate()) return;
    setLoading(true);
    try {
      await register({ email: values.email.trim(), password: values.password, name: values.name.trim(), phone: values.phone.trim(), address: values.address.trim() });
    } catch (cause) {
      setError(cause.status === 409 ? "An account with this email already exists. Sign in or use another email." : "We could not create your account. Check your details and try again.");
      setLoading(false);
      return;
    }
    try {
      await login(values.email.trim(), values.password);
      navigate("/");
    } catch (cause) {
      setError("Your account was created, but automatic sign-in failed. Please sign in manually.");
    } finally { setLoading(false); }
  }

  function update(field, value) {
    setValues((current) => ({ ...current, [field]: value }));
    setErrors((current) => ({ ...current, [field]: "" }));
  }
  const fieldError = (field) => errors[field] ? <span className="field-error" id={`register-${field}-error`}>{errors[field]}</span> : null;

  return <AuthFrame title="Create account" subtitle="Register for access to HealthCore operations tools.">
    <form className="auth-form" onSubmit={submit} noValidate>
      <ErrorSummary>{error}</ErrorSummary>
      <label htmlFor="register-email">Email</label><input id="register-email" type="email" autoComplete="email" required aria-invalid={Boolean(errors.email)} aria-describedby={errors.email ? "register-email-error" : undefined} value={values.email} onChange={(event) => update("email", event.target.value)} />{fieldError("email")}
      <label htmlFor="register-password">Password</label><input id="register-password" type="password" autoComplete="new-password" required aria-invalid={Boolean(errors.password)} aria-describedby={errors.password ? "register-password-error" : "password-hint"} value={values.password} onChange={(event) => update("password", event.target.value)} /><small id="password-hint" className="auth-hint">At least 8 characters.</small>{fieldError("password")}
      <label htmlFor="register-name">Name <span>(optional)</span></label><input id="register-name" autoComplete="name" maxLength="200" aria-invalid={Boolean(errors.name)} aria-describedby={errors.name ? "register-name-error" : undefined} value={values.name} onChange={(event) => update("name", event.target.value)} />{fieldError("name")}
      <label htmlFor="register-phone">Phone <span>(optional)</span></label><input id="register-phone" type="tel" autoComplete="tel" maxLength="40" aria-invalid={Boolean(errors.phone)} aria-describedby={errors.phone ? "register-phone-error" : undefined} value={values.phone} onChange={(event) => update("phone", event.target.value)} />{fieldError("phone")}
      <label htmlFor="register-address">Address <span>(optional)</span></label><textarea id="register-address" autoComplete="street-address" maxLength="500" rows="2" aria-invalid={Boolean(errors.address)} aria-describedby={errors.address ? "register-address-error" : undefined} value={values.address} onChange={(event) => update("address", event.target.value)} />{fieldError("address")}
      <button className="supplier-submit auth-submit" type="submit" disabled={loading}>{loading ? "Creating account…" : "Create account"}</button>
    </form>
    <p className="auth-switch">Already registered? <a href="/login" onClick={(event) => { event.preventDefault(); navigate("/login"); }}>Sign in</a></p>
  </AuthFrame>;
}

export function ProfilePage() {
  const { user: authAccount } = useAuth();
  const account = authAccount;
  const [values, setValues] = useState({ name: authAccount?.profile?.name || "", phone: authAccount?.profile?.phone || "", address: authAccount?.profile?.address || "" });
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [errors, setErrors] = useState({});

  async function submit(event) {
    event.preventDefault();
    const next = {};
    if (values.name.length > 200) next.name = "Name must be 200 characters or fewer.";
    if (values.phone.length > 40) next.phone = "Phone must be 40 characters or fewer.";
    if (values.address.length > 500) next.address = "Address must be 500 characters or fewer.";
    setErrors(next);
    if (Object.keys(next).length) return;
    setSaving(true); setError(""); setMessage("");
    try {
      const updated = await apiJson("/profiles/me", "PUT", { name: values.name.trim(), phone: values.phone.trim(), address: values.address.trim() });
      if (!updated || typeof updated !== "object" || Array.isArray(updated)) throw new Error("Unexpected profile response");
      setValues({ name: updated.name || "", phone: updated.phone || "", address: updated.address || "" });
      setMessage("Profile saved successfully.");
    } catch (cause) { setError(cause.status === 403 ? "You do not have permission to update this profile." : "Could not save your profile. Please try again."); }
    finally { setSaving(false); }
  }

  return <main className="supplier-container profile-container">
    <header className="supplier-header"><p className="eyebrow">ACCOUNT</p><h1>Profile settings</h1><p>Review and update your contact information.</p></header>
    {error && <ErrorSummary>{error}</ErrorSummary>}{message && <p role="status" className="supplier-success">{message}</p>}
      <form className="supplier-form profile-form" onSubmit={submit}>
        <label htmlFor="profile-email">Email</label><input id="profile-email" type="email" value={account?.email || ""} readOnly aria-describedby="email-readonly" /><small id="email-readonly" className="auth-hint">Email is managed by your account.</small>
        {[["name", "Name", "text", 200], ["phone", "Phone", "tel", 40], ["address", "Address", "text", 500]].map(([field, label, type, max]) => <label key={field} htmlFor={`profile-${field}`}>{label}<input id={`profile-${field}`} type={type} maxLength={max} aria-invalid={Boolean(errors[field])} aria-describedby={errors[field] ? `profile-${field}-error` : undefined} value={values[field]} onChange={(event) => { setValues({ ...values, [field]: event.target.value }); setErrors({ ...errors, [field]: "" }); }} />{errors[field] && <span className="field-error" id={`profile-${field}-error`}>{errors[field]}</span>}</label>)}
        <button className="supplier-submit" type="submit" disabled={saving}>{saving ? "Saving…" : "Save profile"}</button>
      </form>
  </main>;
}
