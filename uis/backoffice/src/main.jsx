import { StrictMode, useState } from "react";
import { createRoot } from "react-dom/client";
import Dashboard from "./Dashboard.jsx";
import Suppliers from "./Suppliers.jsx";
import "./styles.css";

function App() {
  const [section, setSection] = useState("dashboard");
  return section === "suppliers"
    ? <Suppliers onBack={() => setSection("dashboard")} />
    : <Dashboard onSuppliers={() => setSection("suppliers")} />;
}

createRoot(document.getElementById("root")).render(<StrictMode><App /></StrictMode>);
