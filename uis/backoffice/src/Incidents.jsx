import { useRef, useState } from "react";

const REASON_LABELS = {
  invalid_clinic_id: "Invalid or missing clinic ID",
  country_clinic_mismatch: "Country/clinic mismatch",
  invalid_category: "Invalid or missing category",
  invalid_description: "Empty or too-short description",
  invalid_patient_id: "Missing or invalid patient ID",
  closed_without_score: "Closed case without score",
  score_out_of_range: "Satisfaction score out of range",
  invalid_status: "Invalid or missing status",
};
const formatPercent = (count, total) => `${total ? ((count / total) * 100).toFixed(1) : "0.0"}%`;

function Breakdown({ title, values, denominator }) {
  const entries = Object.entries(values || {});
  return <section className="report-section incident-breakdown"><div className="section-heading"><div><p className="section-kicker">ANALYSIS</p><h2>{title}</h2></div></div>
    {entries.length ? <div className="incident-list">{entries.map(([label, count]) => <div className="incident-row" key={label}><span>{label.replaceAll("_", " ")}</span><strong>{count}<small> · {formatPercent(count, denominator)}</small></strong></div>)}</div> : <p className="search-note">No records to display.</p>}
  </section>;
}

export default function Incidents({ onBack }) {
  const fileInput = useRef(null);
  const [file, setFile] = useState(null);
  const [dragging, setDragging] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [results, setResults] = useState(null);

  function chooseFile(candidate) {
    setError("");
    if (!candidate) return;
    if (!candidate.name.toLowerCase().endsWith(".csv")) {
      setFile(null);
      setError("Choose a file with the .csv extension.");
      return;
    }
    setFile(candidate);
  }

  async function analyze(event) {
    event.preventDefault();
    if (!file) {
      setError("Select a CSV file before analyzing.");
      return;
    }
    setLoading(true);
    setError("");
    try {
      const form = new FormData();
      form.append("file", file);
      const response = await fetch("/api/incidents/analyze", { method: "POST", body: form, credentials: "same-origin" });
      let data;
      try { data = await response.json(); } catch { data = {}; }
      if (!response.ok) throw new Error(data.detail || "Analysis failed. Check the CSV structure and try again.");
      setResults(data);
      setFile(null);
      if (fileInput.current) fileInput.current.value = "";
    } catch (cause) {
      setError(cause.message || "The API could not be reached.");
    } finally {
      setLoading(false);
    }
  }

  async function exportResults() {
    setError("");
    try {
      const response = await fetch("/api/incidents/results/export", { credentials: "same-origin" });
      if (!response.ok) {
        let message = "Could not download analysis results.";
        try { message = (await response.json()).detail || message; } catch { /* keep safe default */ }
        throw new Error(message);
      }
      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = "incident-analysis-results.csv";
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
    } catch (cause) {
      setError(cause.message || "The export could not be downloaded.");
    }
  }

  function resetAnalysis() {
    setResults(null);
    setError("");
    setFile(null);
    if (fileInput.current) fileInput.current.value = "";
  }

  const metricCards = results ? [
    ["TOTAL RECORDS", results.total_records], ["VALID RECORDS", results.valid_records], ["INVALID RECORDS", results.invalid_records],
  ] : [];

  return <div className="app-shell">
    <aside className="sidebar" aria-label="HealthCore incident analysis">
      <a className="brand" href="/" onClick={(event) => { event.preventDefault(); onBack(); }} aria-label="Back to HealthCore operations"><span className="brand-mark" aria-hidden="true">HC</span><span className="brand-copy"><strong>HealthCore</strong><small>OPERATIONS</small></span></a>
      <div className="sidebar-label">WORKSPACE</div>
      <nav className="view-nav" aria-label="Incident analysis"><button className="view-tab is-active" type="button" aria-current="page"><span className="nav-index">07</span>Incident Analysis</button><button className="view-tab" type="button" onClick={onBack}><span className="nav-index">←</span>Operations</button></nav>
      <div className="sidebar-foot"><span className="status-dot" aria-hidden="true" /><span>Private analysis</span><span className="env-tag">LOCAL</span></div>
    </aside>
    <main id="main-content" className="main-content incident-main">
      <header className="topbar"><div className="crumb"><span>HealthCore Digital</span><span className="crumb-slash">/</span><strong>Incident Analysis</strong></div><div className="topbar-right"><span className="sample-label"><span className="sample-dot" aria-hidden="true" />Aggregate results only</span></div></header>
      <section className="page-heading"><div><p className="eyebrow">PATIENT EXPERIENCE · PRIVATE CSV ANALYSIS</p><h1>Incident Analysis</h1><p className="page-subtitle">Upload a CSV to calculate quality and satisfaction metrics. Patient details are never included in results or exports.</p></div></section>
      <section className="report-section incident-upload-section" aria-labelledby="upload-title">
        <div className="section-heading"><div><p className="section-kicker">CSV UPLOAD</p><h2 id="upload-title">Choose an incident report</h2></div></div>
        <form onSubmit={analyze}>
          <div className={`incident-dropzone ${dragging ? "is-dragging" : ""}`} onDragOver={(event) => { event.preventDefault(); setDragging(true); }} onDragLeave={() => setDragging(false)} onDrop={(event) => { event.preventDefault(); setDragging(false); chooseFile(event.dataTransfer.files?.[0]); }}>
            <p><strong>Drag and drop a CSV here</strong><br />or choose a file from your computer</p>
            <input ref={fileInput} className="sr-only" type="file" accept=".csv,text/csv" aria-label="Choose incident CSV file" onChange={(event) => chooseFile(event.target.files?.[0])} />
            <button type="button" className="supplier-action" onClick={() => fileInput.current?.click()}>Browse CSV</button>
            {file && <p className="incident-filename" aria-live="polite">CSV selected and ready to analyze.</p>}
          </div>
          <div className="incident-actions"><button className="supplier-submit" type="submit" disabled={!file || loading}>{loading ? "Analyzing…" : "Analyze CSV"}</button>{results && <><button className="supplier-action" type="button" onClick={exportResults}>Export Results</button><button className="supplier-action" type="button" onClick={resetAnalysis}>Clear analysis</button></>}</div>
        </form>
        {error && <div role="alert" className="supplier-alert incident-error"><span>{error}</span>{results && <button type="button" onClick={exportResults}>Retry export</button>}</div>}
        {loading && <p role="status" className="search-note">Processing the file securely…</p>}
      </section>
      {!results && <section className="incident-empty report-section"><p className="section-kicker">READY WHEN YOU ARE</p><h2>Analysis results will appear here</h2><p>Upload a CSV to see record counts, breakdowns, and satisfaction scores.</p></section>}
      {results && <div className="incident-results" aria-live="polite">
        <section className="metric-grid incident-metrics" aria-label="Record totals">{metricCards.map(([label, value]) => <article className="metric" key={label}><div className="metric-top"><span>{label}</span></div><div className="metric-value">{value}</div><div className="metric-bottom"><span>{label === "VALID RECORDS" ? formatPercent(value, results.total_records) : label === "INVALID RECORDS" ? formatPercent(value, results.total_records) : "CSV rows processed"}</span></div></article>)}</section>
        <div className="incident-grid"><Breakdown title="By category" values={results.by_category} denominator={results.valid_records} /><Breakdown title="By status" values={results.by_status} denominator={results.valid_records} /><Breakdown title="By country" values={results.by_country} denominator={results.valid_records} /></div>
        <div className="incident-grid">
          <section className="report-section incident-breakdown"><div className="section-heading"><div><p className="section-kicker">DATA QUALITY</p><h2>Invalid record reasons</h2></div></div>{Object.entries(results.invalid_reasons || {}).length ? <div className="incident-list">{Object.entries(results.invalid_reasons).map(([key, count]) => <div className="incident-row" key={key}><span>{REASON_LABELS[key] || key.replaceAll("_", " ")}</span><strong>{count}<small> · {formatPercent(count, results.total_records)}</small></strong></div>)}</div> : <p className="text-good">No invalid records.</p>}</section>
          <section className="report-section incident-breakdown"><div className="section-heading"><div><p className="section-kicker">PATIENT EXPERIENCE</p><h2>Satisfaction index</h2></div></div><p className="incident-average">{results.average_satisfaction == null ? "N/A" : Number(results.average_satisfaction).toFixed(2)}<small> / 5.00 average</small></p><p className="search-note">Scored closed cases: {results.scored_closed_cases} of {results.closed_cases}</p><div className="incident-list">{[1, 2, 3, 4, 5].map((score) => <div className="incident-row" key={score}><span>Score {score}</span><strong>{results.satisfaction_distribution?.[score] ?? 0}</strong></div>)}</div></section>
        </div>
      </div>}
      <footer className="page-footer"><span>HEALTHCORE DIGITAL</span><span>Patient-level data is never displayed, exported, or stored by this page</span></footer>
    </main>
  </div>;
}
