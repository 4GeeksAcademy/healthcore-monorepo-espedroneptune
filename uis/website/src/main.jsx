import React, { useEffect } from "react";
import { createRoot } from "react-dom/client";
import parse from "html-react-parser";
import landingMarkup from "./templates/landing.html?raw";
import applicationMarkup from "./templates/application.html?raw";
import "./css/input.css";
import { initializeMain } from "./js/main.js";
import { initializeValidation } from "./js/validation.js";

const isApplication = window.location.pathname.endsWith("application.html");

function PageTemplate({ markup }) {
  useEffect(() => {
    initializeMain();
    initializeValidation();
  }, []);

  return <>{parse(markup)}</>;
}

function App() {
  return <PageTemplate markup={isApplication ? applicationMarkup : landingMarkup} />;
}

createRoot(document.getElementById("root")).render(<App />);
