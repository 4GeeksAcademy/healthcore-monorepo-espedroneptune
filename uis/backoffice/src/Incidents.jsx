import { useCallback, useEffect, useMemo, useState } from "react";
import { apiJson, apiRequest } from "./auth/api.js";

const CATEGORIES = [
  ["clinical_equipment", "Clinical equipment"], ["it_system", "IT system"], ["billing_error", "Billing error"],
  ["compliance_breach", "Compliance breach"], ["patient_experience", "Patient experience"], ["staff_issue", "Staff issue"],
  ["facility_issue", "Facility issue"], ["referral_issue", "Referral issue"], ["other", "Other"],
];
const BRANCHES = [
  ["central", "Central — Austin Main Clinic"], ["austin_north", "Austin — North"], ["dallas_uptown", "Dallas Uptown"],
  ["houston_med_center", "Houston Medical Center"], ["san_antonio_west", "San Antonio West"], ["miami_brickell", "Miami Brickell"],
  ["miami_doral", "Miami Doral"], ["orlando_east", "Orlando East"], ["tampa_bay", "Tampa Bay"],
  ["atlanta_midtown", "Atlanta Midtown"], ["savannah", "Savannah"], ["london_city", "London City"],
  ["london_west", "London West End"], ["manchester_central", "Manchester Central"],
];
const ORIGINS = [["customer", "Customer"], ["branch", "Branch staff"], ["internal", "Internal"]];
const STATUSES = [["open", "Open"], ["in_progress", "In progress"], ["resolved", "Resolved"], ["discarded", "Discarded"]];
const nextStatuses = { open: ["in_progress", "discarded"], in_progress: ["resolved", "discarded"], resolved: [], discarded: [] };
const label = (values, key) => values.find(([value]) => value === key)?.[1] || key?.replaceAll("_", " ") || "—";
const formatDate = (value) => {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "Unavailable" : new Intl.DateTimeFormat("en-US", { dateStyle: "medium", timeStyle: "short" }).format(date);
};
const validRecords = (value) => Array.isArray(value) && value.every((item) => item && typeof item === "object" && !Array.isArray(item));
const validSummary = (value) => value && typeof value === "object" && !Array.isArray(value)
  && Number.isFinite(value.total_incidents)
  && value.by_status && typeof value.by_status === "object" && !Array.isArray(value.by_status)
  && value.by_category && typeof value.by_category === "object" && !Array.isArray(value.by_category)
  && value.by_country && typeof value.by_country === "object" && !Array.isArray(value.by_country);

function SelectField({ id, title, prompt, choices, value, onChange }) {
  return <label className="field-control" htmlFor={id}>{title}<select id={id} value={value} onChange={onChange}><option value="">{prompt}</option>{choices.map(([key, name]) => <option value={key} key={key}>{name}</option>)}</select></label>;
}

export default function Incidents({ onBack }) {
  const [items, setItems] = useState([]);
  const [summary, setSummary] = useState(null);
  const [filters, setFilters] = useState({ status: "", category: "", origin: "", branch: "", date_from: "", date_to: "" });
  const [loading, setLoading] = useState(true);
  const [summaryLoading, setSummaryLoading] = useState(true);
  const [error, setError] = useState("");
  const [summaryError, setSummaryError] = useState("");
  const [saving, setSaving] = useState(false);
  const [actionId, setActionId] = useState("");
  const [formMessage, setFormMessage] = useState("");
  const [formError, setFormError] = useState("");
  const [form, setForm] = useState({ title: "", description: "", category: "", origin: "", branch: "" });
  const [selected, setSelected] = useState(null);

  const loadIncidents = useCallback(async () => {
    setLoading(true); setError("");
    const query = new URLSearchParams(Object.entries(filters).filter(([, value]) => value));
    try {
      const result = await apiRequest(`/api/incidents${query.size ? `?${query}` : ""}`);
      if (!validRecords(result)) throw new Error("unexpected response");
      setItems(result);
    } catch { setError("Incidents could not be loaded. Check your connection and try again."); }
    finally { setLoading(false); }
  }, [filters]);

  const loadSummary = useCallback(async () => {
    setSummaryLoading(true); setSummaryError("");
    try {
      const result = await apiRequest("/api/incidents/summary");
      if (!validSummary(result)) throw new Error("unexpected response");
      setSummary(result);
    } catch { setSummaryError("The incident summary is unavailable. Please try again."); }
    finally { setSummaryLoading(false); }
  }, []);

  useEffect(() => { loadIncidents(); }, [loadIncidents]);
  useEffect(() => { loadSummary(); }, [loadSummary]);

  const setField = (field) => (event) => setForm((current) => ({ ...current, [field]: event.target.value }));
  async function createIncident(event) {
    event.preventDefault(); setFormError(""); setFormMessage(""); setSaving(true);
    try {
      await apiJson("/api/incidents", "POST", form);
      setForm({ title: "", description: "", category: "", origin: "", branch: "" });
      setFormMessage("Incident registered.");
      await Promise.all([loadIncidents(), loadSummary()]);
    } catch { setFormError("The incident could not be registered. Check your connection and try again."); }
    finally { setSaving(false); }
  }

  async function changeStatus(item, status) {
    setActionId(item.id); setError("");
    try {
      await apiJson(`/api/incidents/${encodeURIComponent(item.id)}/status`, "PATCH", { status });
      await Promise.all([loadIncidents(), loadSummary()]);
      if (selected?.id === item.id) setSelected(null);
    } catch { setError("The status could not be updated. Please try again."); }
    finally { setActionId(""); }
  }

  const summaryCards = useMemo(() => summary ? [
    ["TOTAL INCIDENTS", summary.total_incidents, "All recorded incidents"],
    ["OPEN", summary.by_status?.open || 0, "Pending assignment"],
    ["IN PROGRESS", summary.by_status?.in_progress || 0, "Being handled"],
    ["COMPLIANCE BREACHES", summary.by_category?.compliance_breach || 0, "Category count; not a severity score"],
  ] : [], [summary]);

  return <div className="app-shell">
    <aside className="sidebar" aria-label="HealthCore incident manager">
      <a className="brand" href="/" onClick={(event) => { event.preventDefault(); onBack(); }} aria-label="Back to HealthCore operations"><span className="brand-mark" aria-hidden="true">HC</span><span className="brand-copy"><strong>HealthCore</strong><small>OPERATIONS</small></span></a>
      <div className="sidebar-label">WORKSPACE</div><nav className="view-nav" aria-label="Incident manager"><button className="view-tab is-active" type="button" aria-current="page"><span className="nav-index">07</span>Incident Manager</button><button className="view-tab" type="button" onClick={onBack}><span className="nav-index">←</span>Operations</button></nav>
      <div className="sidebar-foot"><span className="status-dot" aria-hidden="true" /><span>Operational register</span><span className="env-tag">PRIVATE</span></div>
    </aside>
    <main id="main-content" className="main-content incident-main">
      <header className="topbar"><div className="crumb"><span>HealthCore Digital</span><span className="crumb-slash">/</span><strong>Incident Manager</strong></div><div className="topbar-right"><span className="sample-label"><span className="sample-dot" aria-hidden="true" />Authenticated workspace</span></div></header>
      <section className="page-heading"><div><p className="eyebrow">OPERATIONS · US + UK</p><h1>Incident Manager</h1><p className="page-subtitle">Register and track incidents across the HealthCore network.</p></div></section>

      <section className="metric-grid incident-summary" aria-label="Incident summary">
        {summaryCards.map(([title, value, note]) => <article className={`metric ${title === "COMPLIANCE BREACHES" ? "metric-accent" : ""}`} key={title}><div className="metric-top"><span>{title}</span></div><div className="metric-value">{summaryLoading ? "—" : value}</div><div className="metric-bottom"><span>{note}</span></div></article>)}
        {summaryLoading && !summary && <p role="status" className="search-note">Loading incident summary…</p>}
        {summaryError && <div className="supplier-alert" role="alert">{summaryError} <button type="button" onClick={loadSummary}>Retry</button></div>}
      </section>

      <section className="incident-country-summary" aria-label="Incident totals by country">
        <h2>Incidents by country</h2>
        <div className="incident-country-grid">{["USA", "UK"].map((country) => <article key={country} className="incident-country-card"><h3>{country}</h3><p><strong>{summaryLoading ? "—" : summary?.by_country?.[country]?.total_incidents ?? 0}</strong> total incidents</p><p><strong>{summaryLoading ? "—" : summary?.by_country?.[country]?.open_incidents ?? 0}</strong> open incidents</p></article>)}</div>
        {summary && <p className="incident-summary-note">Country is derived from the incident branch. Criticality and severity are not classified because no business rule is defined.</p>}
      </section>

      <section className="report-section incident-form-section" aria-labelledby="register-heading">
        <div className="section-heading"><div><p className="section-kicker">NEW RECORD</p><h2 id="register-heading">Register an incident</h2></div></div>
        <form className="incident-form" onSubmit={createIncident}>
          <div className="incident-privacy-warning" role="note"><strong>Protect patient privacy in every text field.</strong><span>Do not enter patient names, dates of birth, medical record numbers, or contact details. If a patient must be referenced, use only an opaque internal identifier.</span></div>
          <label className="field-control" htmlFor="incident-title">Title<input id="incident-title" value={form.title} onChange={setField("title")} maxLength={120} required /></label>
          <div className="incident-field-row">
            <label className="field-control" htmlFor="incident-category">Category<select id="incident-category" value={form.category} onChange={setField("category")} required><option value="">Choose a category</option>{CATEGORIES.map(([key, name]) => <option value={key} key={key}>{name}</option>)}</select></label>
            <label className="field-control" htmlFor="incident-origin">Origin<select id="incident-origin" value={form.origin} onChange={setField("origin")} required><option value="">Choose an origin</option>{ORIGINS.map(([key, name]) => <option value={key} key={key}>{name}</option>)}</select></label>
            <label className="field-control" htmlFor="incident-branch">Branch<select id="incident-branch" value={form.branch} onChange={setField("branch")} required><option value="">Choose a branch</option>{BRANCHES.map(([key, name]) => <option value={key} key={key}>{name}</option>)}</select></label>
          </div>
          <label className="field-control" htmlFor="incident-description">Description<textarea id="incident-description" value={form.description} onChange={setField("description")} rows={4} required /></label>
          <div className="incident-actions"><button className="supplier-submit" type="submit" disabled={saving}>{saving ? "Registering…" : "Register incident"}</button>{formMessage && <span className="text-good" role="status">{formMessage}</span>}</div>
          {formError && <div className="supplier-alert" role="alert">{formError}</div>}
        </form>
      </section>

      <section className="report-section incident-register" aria-labelledby="incident-list-heading">
        <div className="section-heading section-heading-wrap"><div><p className="section-kicker">NETWORK REGISTER</p><h2 id="incident-list-heading">Incidents</h2></div><button type="button" className="supplier-action" onClick={() => { loadIncidents(); loadSummary(); }}>Refresh</button></div>
        <div className="filter-row incident-filters">
          <SelectField id="filter-status" title="Status" prompt="All statuses" choices={STATUSES} value={filters.status} onChange={(event) => setFilters((current) => ({ ...current, status: event.target.value }))} />
          <SelectField id="filter-category" title="Category" prompt="All categories" choices={CATEGORIES} value={filters.category} onChange={(event) => setFilters((current) => ({ ...current, category: event.target.value }))} />
          <SelectField id="filter-origin" title="Origin" prompt="All origins" choices={ORIGINS} value={filters.origin} onChange={(event) => setFilters((current) => ({ ...current, origin: event.target.value }))} />
          <SelectField id="filter-branch" title="Branch" prompt="All branches" choices={BRANCHES} value={filters.branch} onChange={(event) => setFilters((current) => ({ ...current, branch: event.target.value }))} />
          <label className="field-control" htmlFor="filter-date-from">From date<input id="filter-date-from" type="date" value={filters.date_from} onChange={(event) => setFilters((current) => ({ ...current, date_from: event.target.value }))} /></label>
          <label className="field-control" htmlFor="filter-date-to">To date<input id="filter-date-to" type="date" value={filters.date_to} onChange={(event) => setFilters((current) => ({ ...current, date_to: event.target.value }))} /></label>
        </div>
        {error && <div className="supplier-alert" role="alert">{error} <button type="button" onClick={loadIncidents}>Retry</button></div>}
        {loading ? <p role="status" className="search-note">Loading incidents…</p> : <div className="table-scroll"><table><thead><tr><th>Incident</th><th>Category</th><th>Origin</th><th>Branch</th><th>Status</th><th>Created</th><th>Actions</th></tr></thead><tbody>
          {items.map((item) => <tr key={item.id}><td><button type="button" className="incident-title-link" onClick={() => setSelected(selected?.id === item.id ? null : item)}>{item.title}</button><small className="incident-id">#{item.id}</small></td><td>{label(CATEGORIES, item.category)}</td><td>{label(ORIGINS, item.origin)}</td><td>{label(BRANCHES, item.branch)}</td><td><span className={`status-label status-${item.status}`}>{label(STATUSES, item.status)}</span></td><td>{formatDate(item.created_at)}</td><td><div className="incident-actions-inline">{nextStatuses[item.status]?.length ? <select aria-label={`Update status for ${item.title}`} value="" disabled={actionId === item.id} onChange={(event) => event.target.value && changeStatus(item, event.target.value)}><option value="">Update status</option>{nextStatuses[item.status].map((status) => <option key={status} value={status}>{label(STATUSES, status)}</option>)}</select> : <span className="search-note">Final</span>}</div></td></tr>)}
          {!items.length && <tr><td colSpan="7" className="incident-table-empty">No incidents match these filters.</td></tr>}
        </tbody></table></div>}
        {selected && <aside className="incident-detail" aria-label="Incident detail"><div className="section-heading"><div><p className="section-kicker">INCIDENT #{selected.id}</p><h2>{selected.title}</h2></div><button type="button" className="supplier-action" onClick={() => setSelected(null)}>Close</button></div><p>{selected.description}</p><div className="incident-detail-meta"><span><strong>Category</strong>{label(CATEGORIES, selected.category)}</span><span><strong>Branch</strong>{label(BRANCHES, selected.branch)}</span><span><strong>Origin</strong>{label(ORIGINS, selected.origin)}</span><span><strong>Status</strong>{label(STATUSES, selected.status)}</span><span><strong>Created</strong>{formatDate(selected.created_at)}</span><span><strong>Updated</strong>{formatDate(selected.updated_at)}</span><span><strong>Resolved</strong>{selected.resolved_at ? formatDate(selected.resolved_at) : "Unavailable"}</span><span><strong>Resolution duration</strong>{selected.resolution_duration_seconds == null ? "Unavailable" : `${Math.round(selected.resolution_duration_seconds / 60)} minutes`}</span></div></aside>}
      </section>
      <footer className="page-footer"><span>HEALTHCORE DIGITAL</span><span>Do not record identifying patient information in incident descriptions</span></footer>
    </main>
  </div>;
}
