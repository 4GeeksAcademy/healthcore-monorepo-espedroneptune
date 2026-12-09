import { useEffect, useMemo, useState } from "react";

const API = import.meta.env.VITE_SUPPLIER_API_URL || "http://localhost:8000/api/v1";
const categories = [
  ["medical_supplies", "Medical Supplies"], ["laboratory_services", "Laboratory Services"], ["pharmaceutical", "Pharmaceutical"],
  ["clinical_software", "Clinical Software"], ["it_infrastructure", "IT Infrastructure"], ["hr_and_payroll_software", "HR & Payroll Software"],
  ["cleaning_and_facilities", "Cleaning & Facilities"], ["patient_communication", "Patient Communication"],
  ["billing_and_coding_software", "Billing & Coding Software"], ["training_platforms", "Training Platforms"],
];

async function request(path, options) {
  const response = await fetch(`${API}${path}`, options);
  if (!response.ok && response.status !== 204) {
    let data = {};
    try { data = await response.json(); } catch { /* The server may return a non-JSON error page. */ }
    const detail = Array.isArray(data.detail) ? data.detail.map((item) => item.msg).join(", ") : data.detail?.message || data.detail;
    throw new Error(detail || `HTTP ${response.status}`);
  }
  return response.status === 204 ? null : response.json();
}

export default function Suppliers({ onBack }) {
  const [suppliers, setSuppliers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [country, setCountry] = useState("");
  const [category, setCategory] = useState("");
  const [tab, setTab] = useState("list");
  const [editing, setEditing] = useState(null);
  const [saving, setSaving] = useState(false);

  async function reload() {
    setLoading(true);
    try {
      setError("");
      setSuppliers(await request("/suppliers"));
    } catch (cause) {
      setError(cause.message || "Could not load suppliers.");
    } finally {
      setLoading(false);
    }
  }
  useEffect(() => { reload(); }, []);

  const visible = useMemo(() => suppliers.filter((supplier) =>
    (!country || supplier.country === country) && (!category || (supplier.categories || []).includes(category))), [suppliers, country, category]);

  async function perform(action, success) {
    setSaving(true);
    setError("");
    setMessage("");
    try {
      await action();
      await reload();
      if (success) setMessage(success);
    } catch (cause) {
      setError(cause.message || "The supplier action failed.");
    } finally {
      setSaving(false);
    }
  }

  async function submitSupplier(event) {
    event.preventDefault();
    const form = event.currentTarget;
    const data = new FormData(form);
    const selectedCategories = data.getAll("categories");
    if (!selectedCategories.length) {
      setError("Select at least one service category.");
      return;
    }
    const selectedCountry = data.get("country");
    const payload = {
      name: data.get("name"), country: selectedCountry, categories: selectedCategories,
      monthly_rate: Number(data.get("monthly_rate")), currency: selectedCountry === "USA" ? "USD" : "GBP",
      status: "active", compliance_agreement: data.get("compliance_agreement") || null,
      contract_renewal_date: data.get("contract_renewal_date") || null,
      contact_email: data.get("contact_email") || null, notes: data.get("notes") || null,
    };
    await perform(async () => {
      await request("/suppliers", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
      form.reset();
      setTab("list");
    }, "Supplier registered successfully.");
  }

  async function saveRate(event) {
    event.preventDefault();
    const amount = Number(new FormData(event.currentTarget).get("monthly_rate"));
    if (!Number.isFinite(amount) || amount <= 0) {
      setError("Enter a valid positive rate.");
      return;
    }
    const target = editing;
    await perform(() => request(`/suppliers/${target.id}/rate`, { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ monthly_rate: amount }) }), "Monthly rate updated.");
    setEditing(null);
  }

  async function changeStatus(supplier) {
    const nextStatus = supplier.status === "active" ? "suspended" : "active";
    await perform(() => request(`/suppliers/${supplier.id}/status`, { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ status: nextStatus }) }), `Supplier ${nextStatus === "active" ? "activated" : "suspended"}.`);
  }

  async function remove(supplier) {
    if (!window.confirm(`Delete ${supplier.name}? This cannot be undone.`)) return;
    await perform(() => request(`/suppliers/${supplier.id}`, { method: "DELETE" }), "Supplier deleted.");
  }

  return <main className="supplier-container">
    <header className="supplier-header"><button className="supplier-back" type="button" onClick={onBack}>← Operations dashboard</button><p className="eyebrow">ADMINISTRATION</p><h1>Supplier Directory</h1><p>Manage healthcare suppliers across USA and UK locations</p></header>
    <div className="tab-buttons" role="tablist" aria-label="Supplier directory sections"><button type="button" role="tab" aria-selected={tab === "list"} className={`tab-button ${tab === "list" ? "active" : ""}`} onClick={() => setTab("list")}>Directory</button><button type="button" role="tab" aria-selected={tab === "create"} className={`tab-button ${tab === "create" ? "active" : ""}`} onClick={() => setTab("create")}>＋ Register Supplier</button></div>
    {error && <div role="alert" className="supplier-alert"><span>{error}</span><button type="button" onClick={reload}>Retry</button></div>}{message && <p role="status" className="supplier-success">{message}</p>}
    {tab === "list" ? <>
      <div className="supplier-filters"><label className="filter-group">Country<select value={country} onChange={(event) => setCountry(event.target.value)}><option value="">All Countries</option><option>USA</option><option>UK</option></select></label><label className="filter-group">Category<select value={category} onChange={(event) => setCategory(event.target.value)}><option value="">All Categories</option>{categories.map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></label><button className="filter-clear" type="button" onClick={() => { setCountry(""); setCategory(""); }}>Clear Filters</button><span className="supplier-count">{visible.length} suppliers</span></div>
      {editing && <form className="rate-editor" onSubmit={saveRate}><strong>Edit monthly rate · {editing.name}</strong><label>Monthly rate ({editing.currency})<input name="monthly_rate" type="number" min="0.01" step="0.01" defaultValue={editing.monthly_rate} required /></label><div className="actions"><button className="supplier-submit" disabled={saving}>Save rate</button><button className="filter-clear" type="button" onClick={() => setEditing(null)}>Cancel</button></div></form>}
      {loading ? <p className="loading">Loading suppliers…</p> : visible.length === 0 ? <div className="empty-state"><strong>No suppliers found</strong><p>Try adjusting your filters or register a new supplier.</p></div> : <div className="supplier-table-wrap"><table className="supplier-table"><thead><tr><th>Name</th><th>Country</th><th>Categories</th><th>Monthly Rate</th><th>Status</th><th>Compliance</th><th>Actions</th></tr></thead><tbody>{visible.map((supplier) => <tr key={supplier.id}><td className="supplier-name">{supplier.name}</td><td>{supplier.country}</td><td><div className="categories-list">{(supplier.categories || []).map((item) => <span className="category-tag" key={item}>{categories.find(([value]) => value === item)?.[1] || item}</span>)}</div></td><td className="rate-display">{supplier.currency} {Number(supplier.monthly_rate).toFixed(2)}</td><td><span className={`status-badge status-${supplier.status}`}>{supplier.status}</span></td><td>{supplier.compliance_agreement || "—"}</td><td><div className="actions"><button className="supplier-action" type="button" disabled={saving} onClick={() => { setError(""); setEditing(supplier); }}>Edit Rate</button><button className="supplier-action" type="button" disabled={saving} onClick={() => changeStatus(supplier)}>{supplier.status === "active" ? "Suspend" : "Activate"}</button><button className="supplier-action danger" type="button" disabled={saving} onClick={() => remove(supplier)}>Delete</button></div></td></tr>)}</tbody></table></div>}
    </> : <form className="supplier-form" onSubmit={submitSupplier}><label>Supplier Name *<input name="name" required /></label><label>Country *<select name="country" required defaultValue=""><option value="" disabled>Select Country</option><option>USA</option><option>UK</option></select></label><fieldset><legend>Service Categories * (select at least one)</legend><div className="supplier-checkboxes">{categories.map(([value, label]) => <label key={value}><input type="checkbox" name="categories" value={value} />{label}</label>)}</div></fieldset><label>Monthly Rate (USD/GBP) *<input type="number" name="monthly_rate" step="0.01" min="0.01" required /></label><label>Compliance Agreement<select name="compliance_agreement"><option value="">Not Applicable</option><option>BAA</option><option>DPA</option><option value="both">Both</option></select></label><label>Contact Email<input type="email" name="contact_email" /></label><label>Contract Renewal Date<input type="date" name="contract_renewal_date" /></label><label>Internal Notes<textarea name="notes" rows="4" /></label><div className="actions"><button className="supplier-submit" disabled={saving}>Register Supplier</button><button type="reset" className="filter-clear" onClick={() => setMessage("")}>Clear Form</button></div></form>}
  </main>;
}
