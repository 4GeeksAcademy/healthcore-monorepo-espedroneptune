import { StrictMode, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import Dashboard from "./Dashboard.jsx";
import Suppliers from "./Suppliers.jsx";
import TalentPipeline from "./TalentPipeline.jsx";
import Incidents from "./Incidents.jsx";
import "./talent-pipeline/styles.css";
import "./styles.css";

function App() {
  const [section, setSection] = useState(() => window.location.pathname.startsWith("/talent-pipeline") ? "talent" : "dashboard");
  useEffect(() => {
    const handlePopState = () => setSection(window.location.pathname.startsWith("/talent-pipeline") ? "talent" : "dashboard");
    window.addEventListener("popstate", handlePopState);
    return () => window.removeEventListener("popstate", handlePopState);
  }, []);
  const showDashboard = () => {
    window.history.pushState({}, "", "/");
    setSection("dashboard");
  };
  const showTalentPipeline = () => {
    window.history.pushState({ backofficeTalentPipeline: true }, "", "/talent-pipeline");
    setSection("talent");
  };
  return section === "suppliers"
    ? <Suppliers onBack={showDashboard} />
    : section === "talent"
      ? <TalentPipeline onBackoffice={showDashboard} />
      : <Dashboard onSuppliers={() => setSection("suppliers")} onTalentPipeline={showTalentPipeline} />;
}

createRoot(document.getElementById("root")).render(<StrictMode><App /></StrictMode>);
