import { StrictMode, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { AuthProvider, ProtectedRoute, useAuth } from "./auth/AuthContext.jsx";
import { LoginPage, ProfilePage, RegisterPage } from "./auth/AuthPages.jsx";
import Dashboard from "./Dashboard.jsx";
import Suppliers from "./Suppliers.jsx";
import TalentPipeline from "./TalentPipeline.jsx";
import Incidents from "./Incidents.jsx";
import "./talent-pipeline/styles.css";
import "./styles.css";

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

  const protectedView = path === "/account/profile"
    ? <ProfilePage />
    : path.startsWith("/talent-pipeline")
      ? <TalentPipeline onBackoffice={() => navigate("/")} />
      : path === "/suppliers"
        ? <Suppliers onBack={() => navigate("/")} />
        : path === "/incidents"
          ? <Incidents onBack={() => navigate("/")} />
          : <Dashboard onSuppliers={() => navigate("/suppliers")} onTalentPipeline={() => navigate("/talent-pipeline")} onIncidents={() => navigate("/incidents")} />;

  return <ProtectedRoute><div className="protected-app">
    <div className="account-toolbar"><span>{user?.email}</span><a href="/account/profile" onClick={(event) => { event.preventDefault(); navigate("/account/profile"); }}>Profile</a><button type="button" onClick={logout}>Log out</button></div>
    {protectedView}
  </div></ProtectedRoute>;
}

createRoot(document.getElementById("root")).render(<StrictMode><AuthProvider><App /></AuthProvider></StrictMode>);
