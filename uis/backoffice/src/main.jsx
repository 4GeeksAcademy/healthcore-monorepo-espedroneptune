import { StrictMode, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { AuthProvider, ProtectedRoute, useAuth } from "./auth/AuthContext.jsx";
import { ChangePasswordPage, ForgotPasswordPage, LoginPage, ProfilePage, RegisterPage, ResetPasswordPage } from "./auth/AuthPages.jsx";
import Dashboard from "./Dashboard.jsx";
import Suppliers from "./Suppliers.jsx";
import TalentPipeline from "./TalentPipeline.jsx";
import Incidents from "./Incidents.jsx";
import "./talent-pipeline/styles.css";
import "./styles.css";

const initialResetToken = window.location.pathname === "/reset-password"
  ? new URLSearchParams(window.location.search).get("token") || ""
  : "";
if (initialResetToken) window.history.replaceState({}, "", "/reset-password");

function App() {
  const [path, setPath] = useState(() => window.location.pathname);
  const { user, logout } = useAuth();
  useEffect(() => {
    const handlePopState = () => setPath(window.location.pathname);
    window.addEventListener("popstate", handlePopState);
    return () => window.removeEventListener("popstate", handlePopState);
  }, []);
  const navigate = (nextPath) => {
    window.history.pushState({}, "", nextPath);
    setPath(nextPath);
  };
  if (path === "/login") return <LoginPage navigate={navigate} />;
  if (path === "/register") return <RegisterPage navigate={navigate} />;
  if (path === "/forgot-password") return <ForgotPasswordPage navigate={navigate} />;
  if (path === "/reset-password") return <ResetPasswordPage navigate={navigate} token={initialResetToken} />;

  const protectedView = path === "/account/profile"
    ? <ProfilePage />
    : path === "/account/change-password"
      ? <ChangePasswordPage />
    : path.startsWith("/talent-pipeline")
      ? <TalentPipeline onBackoffice={() => navigate("/")} />
      : path === "/suppliers"
        ? <Suppliers onBack={() => navigate("/")} />
        : path === "/incidents"
          ? <Incidents onBack={() => navigate("/")} />
          : <Dashboard onSuppliers={() => navigate("/suppliers")} onTalentPipeline={() => navigate("/talent-pipeline")} onIncidents={() => navigate("/incidents")} />;

  return <ProtectedRoute><div className="protected-app">
    <div className="account-toolbar"><span>{user?.email}</span><a href="/account/profile" onClick={(event) => { event.preventDefault(); navigate("/account/profile"); }}>Profile</a><a href="/account/change-password" onClick={(event) => { event.preventDefault(); navigate("/account/change-password"); }}>Change password</a><button type="button" onClick={logout}>Log out</button></div>
    {protectedView}
  </div></ProtectedRoute>;
}

createRoot(document.getElementById("root")).render(<StrictMode><AuthProvider><App /></AuthProvider></StrictMode>);
