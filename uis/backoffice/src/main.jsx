import { StrictMode, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import Dashboard from "./Dashboard.jsx";
import Suppliers from "./Suppliers.jsx";
import TalentPipeline from "./TalentPipeline.jsx";
import Incidents from "./Incidents.jsx";
import "../../talent-pipeline-tracker/src/styles.css";
import "./styles.css";

function App() {
  const [section, setSection] = useState(() => window.location.pathname.startsWith("/talent-pipeline") ? "talent" : window.location.pathname.startsWith("/incidents") ? "incidents" : "dashboard");
  useEffect(() => {
    const handlePopState = () => setSection(window.location.pathname.startsWith("/talent-pipeline") ? "talent" : window.location.pathname.startsWith("/incidents") ? "incidents" : "dashboard");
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
  const showIncidents = () => {
    window.history.pushState({ backofficeIncidents: true }, "", "/incidents");
    setSection("incidents");
  };
  return section === "suppliers"
    ? <Suppliers onBack={showDashboard} />
      : section === "incidents"
        ? <Incidents onBack={showDashboard} />
      : section === "talent"
      ? <TalentPipeline onBackoffice={showDashboard} />
      : <Dashboard onSuppliers={() => setSection("suppliers")} onTalentPipeline={showTalentPipeline} onIncidents={showIncidents} />;
}

createRoot(document.getElementById("root")).render(<StrictMode><App /></StrictMode>);
