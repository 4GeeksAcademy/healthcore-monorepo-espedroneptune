import { useCallback, useEffect, useMemo, useState } from "react";
import {
  createSupplyConsumption,
  createSupplyDelivery,
  getInventoryErrorMessage,
  getInventoryOrders,
  getInventoryProduct,
  getInventoryProducts,
} from "./api.js";

const STOCK_THRESHOLDS = { low: 10, moderate: 25 };
const CATEGORIES = ["ppe", "wound_care", "diagnostics", "medications", "consumables"];
const CLINICS = Array.from({ length: 12 }, (_, index) => index + 1);
const CONSUMPTION_TYPES = [
  ["clinical_use", "Clinical use"],
  ["expiry_waste", "Expiry waste"],
];

const readable = (value) => String(value || "—").replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());
const formatDate = (value) => {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "Unavailable" : new Intl.DateTimeFormat("en-US", { dateStyle: "medium", timeStyle: "short" }).format(date);
};

function stockStatus(stock) {
  if (stock <= STOCK_THRESHOLDS.low) return ["stock-low", "Low stock"];
  if (stock <= STOCK_THRESHOLDS.moderate) return ["stock-moderate", "Reorder soon"];
  return ["stock-healthy", "In stock"];
}

function PageFrame({ title, subtitle, active, onNavigate, onDashboard, children }) {
  const links = [
    ["products", "Medical Supplies", "/backoffice/inventory/products"],
    ["inbound", "Supply Delivery", "/backoffice/inventory/orders/inbound"],
    ["outbound", "Supply Consumption", "/backoffice/inventory/orders/outbound"],
    ["orders", "Order History", "/backoffice/inventory/orders"],
  ];
  return <div className="app-shell inventory-shell">
    <aside className="sidebar" aria-label="HealthCore inventory">
      <a className="brand" href="/" onClick={(event) => { event.preventDefault(); onDashboard(); }} aria-label="Back to HealthCore operations"><span className="brand-mark" aria-hidden="true">HC</span><span className="brand-copy"><strong>HealthCore</strong><small>OPERATIONS</small></span></a>
      <div className="sidebar-label">INVENTORY</div>
      <nav className="view-nav" aria-label="Inventory pages">
        {links.map(([key, label, path], index) => <button key={key} type="button" className={`view-tab ${active === key ? "is-active" : ""}`} aria-current={active === key ? "page" : undefined} onClick={() => onNavigate(path)}><span className="nav-index">{String(index + 1).padStart(2, "0")}</span>{label}</button>)}
        <button className="view-tab" type="button" onClick={onDashboard}><span className="nav-index">←</span>Operations</button>
      </nav>
      <div className="sidebar-foot"><span className="status-dot" aria-hidden="true" /><span>Authenticated workspace</span><span className="env-tag">PRIVATE</span></div>
    </aside>
    <main id="main-content" className="main-content">
      <header className="topbar"><div className="crumb"><span>HealthCore Digital</span><span className="crumb-slash">/</span><span>Inventory</span><span className="crumb-slash">/</span><strong>{title}</strong></div><div className="topbar-right"><span className="sample-label"><span className="sample-dot" aria-hidden="true" />Live inventory data</span><span className="topbar-date">US + UK</span></div></header>
      <section className="page-heading"><div><p className="eyebrow">CLINICAL OPERATIONS · US + UK</p><h1>{title}</h1><p className="page-subtitle">{subtitle}</p></div></section>
      {children}
      <footer className="page-footer"><span>HEALTHCORE DIGITAL</span><span>Stock is calculated from recorded supply movements</span></footer>
    </main>
  </div>;
}

function InventoryAlert({ children, success = false }) {
  return <div className={success ? "inventory-success" : "supplier-alert"} role={success ? "status" : "alert"}>{children}</div>;
}

function SupplySelect({ supplies, value, onChange, required = true }) {
  return <label className="field-control" htmlFor="inventory-supply">Medical supply<select id="inventory-supply" value={value} onChange={onChange} required={required}><option value="">Choose a supply</option>{supplies.map((supply) => <option key={supply.id} value={supply.id}>{supply.name} · {supply.sku}</option>)}</select></label>;
}

function useProducts() {
  const [supplies, setSupplies] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const result = await getInventoryProducts();
      if (!Array.isArray(result)) throw new Error("The supply list response was invalid.");
      setSupplies(result);
    } catch (cause) {
      setError(getInventoryErrorMessage(cause));
    } finally {
      setLoading(false);
    }
  }, []);
  useEffect(() => { load(); }, [load]);
  return { supplies, loading, error, reload: load };
}

export function InventoryProducts({ onNavigate, onDashboard }) {
  const { supplies, loading, error, reload } = useProducts();
  return <PageFrame title="Medical Supplies" subtitle="Catalogue and current stock across HealthCore clinics." active="products" onNavigate={onNavigate} onDashboard={onDashboard}>
    <section className="report-section inventory-section" aria-labelledby="supply-list-heading">
      <div className="section-heading section-heading-wrap"><div><p className="section-kicker">LIVE CATALOGUE</p><h2 id="supply-list-heading">Medical supply stock</h2></div><div className="inventory-threshold-note">Stock indicators: low ≤ {STOCK_THRESHOLDS.low}; reorder soon ≤ {STOCK_THRESHOLDS.moderate}; in stock &gt; {STOCK_THRESHOLDS.moderate}</div><button type="button" className="supplier-action" onClick={reload} disabled={loading}>Refresh</button></div>
      {error && <InventoryAlert>{error} <button type="button" onClick={reload}>Retry</button></InventoryAlert>}
      {loading ? <p className="search-note" role="status">Loading medical supplies…</p> : supplies.length === 0 ? <p className="inventory-empty">No medical supplies have been registered.</p> : <div className="table-scroll"><table><thead><tr><th>ID</th><th>Medical supply</th><th>SKU</th><th>Category</th><th>Unit</th><th>Country</th><th>Current stock</th><th>Stock status</th><th>Actions</th></tr></thead><tbody>
        {supplies.map((supply) => { const [statusClass, statusLabel] = stockStatus(supply.current_stock); return <tr key={supply.id}><td className="mono">{supply.id}</td><td><strong>{supply.name}</strong></td><td className="mono">{supply.sku}</td><td>{readable(supply.category)}</td><td>{supply.unit}</td><td>{supply.country}</td><td className="mono">{supply.current_stock}</td><td><span className={`inventory-stock ${statusClass}`}>{statusLabel}</span></td><td><div className="inventory-row-actions"><button className="supplier-action" type="button" onClick={() => onNavigate(`/backoffice/inventory/orders/inbound?supply_id=${supply.id}`)}>Record delivery</button><button className="supplier-action" type="button" onClick={() => onNavigate(`/backoffice/inventory/orders/outbound?supply_id=${supply.id}`)}>Record consumption</button></div></td></tr>; })}
      </tbody></table></div>}
    </section>
  </PageFrame>;
}

function MovementForm({ type, onNavigate, onDashboard }) {
  const inbound = type === "inbound";
  const { supplies, loading: productsLoading, error: productsError, reload } = useProducts();
  const querySupplyId = new URLSearchParams(window.location.search).get("supply_id") || "";
  const [supplyId, setSupplyId] = useState(querySupplyId);
  const [stock, setStock] = useState(null);
  const [stockLoading, setStockLoading] = useState(false);
  const [stockError, setStockError] = useState("");
  const [form, setForm] = useState({ quantity: "", clinic_id: "", vendor_name: "", consumption_type: "clinical_use" });
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState("");
  const [formError, setFormError] = useState("");
  const selectedSupply = useMemo(() => supplies.find((item) => String(item.id) === String(supplyId)), [supplies, supplyId]);

  useEffect(() => {
    let active = true;
    if (!supplyId || inbound) { setStock(null); setStockError(""); return () => { active = false; }; }
    setStock(null);
    setStockLoading(true);
    setStockError("");
    getInventoryProduct(supplyId).then((product) => { if (active) setStock(product.current_stock); })
      .catch((cause) => { if (active) { setStock(null); setStockError(getInventoryErrorMessage(cause)); } })
      .finally(() => { if (active) setStockLoading(false); });
    return () => { active = false; };
  }, [supplyId, inbound]);

  const setField = (field) => (event) => {
    setForm((current) => ({ ...current, [field]: event.target.value }));
    setMessage("");
    setFormError("");
  };

  async function submit(event) {
    event.preventDefault();
    setMessage("");
    setFormError("");
    setSaving(true);
    const payload = {
      supply_id: Number(supplyId),
      quantity: Number(form.quantity),
      clinic_id: Number(form.clinic_id),
      ...(inbound ? { vendor_name: form.vendor_name.trim() } : { consumption_type: form.consumption_type }),
    };
    try {
      await (inbound ? createSupplyDelivery(payload) : createSupplyConsumption(payload));
      setForm({ quantity: "", clinic_id: "", vendor_name: "", consumption_type: "clinical_use" });
      setMessage(inbound ? "Supply delivery recorded successfully." : "Supply consumption recorded successfully.");
      if (!inbound) {
        getInventoryProduct(supplyId).then((refreshed) => setStock(refreshed.current_stock)).catch(() => {
          setStockError("Movement recorded, but current stock could not be refreshed.");
        });
      }
    } catch (cause) {
      const readableError = getInventoryErrorMessage(cause);
      setFormError(readableError);
      if (!inbound) {
        getInventoryProduct(supplyId).then((product) => setStock(product.current_stock)).catch(() => {});
      }
    } finally {
      setSaving(false);
    }
  }

  const exceeded = !inbound && stock !== null && Number(form.quantity) > stock;
  const title = inbound ? "Supply Delivery" : "Supply Consumption";
  return <PageFrame title={title} subtitle={inbound ? "Record a vendor shipment received at a HealthCore clinic." : "Record supplies used or discarded at a HealthCore clinic."} active={inbound ? "inbound" : "outbound"} onNavigate={onNavigate} onDashboard={onDashboard}>
    <section className="report-section inventory-section" aria-labelledby="movement-heading">
      <div className="section-heading"><div><p className="section-kicker">NEW MOVEMENT</p><h2 id="movement-heading">{inbound ? "Log a delivery" : "Log a consumption"}</h2></div></div>
      {productsError && <InventoryAlert>{productsError} <button type="button" onClick={reload}>Retry</button></InventoryAlert>}
      {productsLoading ? <p role="status" className="search-note">Loading medical supplies…</p> : <form className="supplier-form inventory-form" onSubmit={submit}>
        <SupplySelect supplies={supplies} value={supplyId} onChange={(event) => { setSupplyId(event.target.value); setMessage(""); setFormError(""); }} />
        {!inbound && supplyId && <div className="inventory-current-stock" aria-live="polite">{stockLoading ? "Loading current stock…" : stockError ? <span className="text-alert">{stockError}</span> : stock !== null ? <>Available now: <strong>{stock} {selectedSupply?.unit || "units"}</strong></> : "Current stock unavailable"}</div>}
        {inbound && <label>Vendor name<input value={form.vendor_name} onChange={setField("vendor_name")} maxLength={200} required /></label>}
        <label>Quantity<input type="number" min="1" step="1" value={form.quantity} onChange={setField("quantity")} required aria-invalid={!inbound && Boolean(exceeded || /insufficient stock/i.test(formError))} aria-describedby={!inbound ? `inventory-quantity-help${exceeded || /insufficient stock/i.test(formError) ? " inventory-quantity-error" : ""}` : undefined} />{!inbound && <span id="inventory-quantity-help" className="inventory-field-hint">Enter a positive whole number in {selectedSupply?.unit || "units"}.</span>}</label>
        {!inbound && /insufficient stock/i.test(formError) && <p className="inventory-inline-error" id="inventory-quantity-error" role="alert">{formError}</p>}
        {!inbound && !/insufficient stock/i.test(formError) && exceeded && <p className="inventory-inline-error" id="inventory-quantity-error" role="alert">Requested quantity exceeds available stock ({stock} {selectedSupply?.unit || "units"}). The API will verify availability when submitted.</p>}
        {inbound && <label>Receiving clinic<select value={form.clinic_id} onChange={setField("clinic_id")} required><option value="">Choose a clinic (1–12)</option>{CLINICS.map((clinic) => <option value={clinic} key={clinic}>Clinic {clinic}</option>)}</select></label>}
        {!inbound && <label>Consumption type<select value={form.consumption_type} onChange={setField("consumption_type")} required>{CONSUMPTION_TYPES.map(([value, label]) => <option value={value} key={value}>{label}</option>)}</select></label>}
        {!inbound && <label>Clinic<select value={form.clinic_id} onChange={setField("clinic_id")} required><option value="">Choose a clinic (1–12)</option>{CLINICS.map((clinic) => <option value={clinic} key={clinic}>Clinic {clinic}</option>)}</select></label>}
        <div className="inventory-submit-row"><button className="supplier-submit" type="submit" disabled={saving || !supplies.length || !supplyId || stockLoading || Boolean(stockError)}>{saving ? "Saving…" : inbound ? "Record delivery" : "Record consumption"}</button>{message && <InventoryAlert success>{message}</InventoryAlert>}</div>
        {formError && !(!inbound && /insufficient stock/i.test(formError)) && <InventoryAlert>{formError}</InventoryAlert>}
        {!inbound && <p className="inventory-policy-note">Available stock is checked again by the backend on submission; displayed stock is informational and may change.</p>}
      </form>}
    </section>
  </PageFrame>;
}

export function SupplyDeliveryPage(props) { return <MovementForm {...props} type="inbound" />; }
export function SupplyConsumptionPage(props) { return <MovementForm {...props} type="outbound" />; }

export function InventoryOrderHistory({ onNavigate, onDashboard }) {
  const [orders, setOrders] = useState({ deliveries: [], consumptions: [] });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const result = await getInventoryOrders();
      if (!result || !Array.isArray(result.deliveries) || !Array.isArray(result.consumptions)) throw new Error("The inventory order response was invalid.");
      setOrders(result);
    } catch (cause) {
      setError(getInventoryErrorMessage(cause));
    } finally {
      setLoading(false);
    }
  }, []);
  useEffect(() => { load(); }, [load]);
  const movements = useMemo(() => [
    ...orders.deliveries.map((item) => ({ ...item, movement: "delivery", description: `Delivery · ${item.vendor_name}` })),
    ...orders.consumptions.map((item) => ({ ...item, movement: "consumption", description: `Consumption · ${readable(item.consumption_type)}` })),
  ].sort((a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime()), [orders]);
  return <PageFrame title="Inventory Order History" subtitle="Read-only record of supply deliveries and consumptions." active="orders" onNavigate={onNavigate} onDashboard={onDashboard}>
    <section className="report-section inventory-section" aria-labelledby="order-history-heading">
      <div className="section-heading section-heading-wrap"><div><p className="section-kicker">MOVEMENT REGISTER</p><h2 id="order-history-heading">Supply movements</h2></div><button type="button" className="supplier-action" onClick={load} disabled={loading}>Refresh</button></div>
      {error && <InventoryAlert>{error} <button type="button" onClick={load}>Retry</button></InventoryAlert>}
      {loading ? <p role="status" className="search-note">Loading inventory orders…</p> : movements.length === 0 ? <p className="inventory-empty">No deliveries or consumptions have been recorded.</p> : <div className="table-scroll"><table><thead><tr><th>Medical supply</th><th>Quantity</th><th>Movement</th><th>Created</th><th>User UUID</th></tr></thead><tbody>
        {movements.map((item) => <tr key={`${item.movement}-${item.id}`}><td><strong>{item.supply?.name || `Supply #${item.supply_id}`}</strong><br /><span className="mono">{item.supply?.sku || `ID ${item.supply_id}`}</span></td><td className="mono">{item.quantity} {item.supply?.unit || "units"}</td><td><span className={`inventory-movement inventory-movement-${item.movement}`}>{item.description}</span></td><td>{formatDate(item.created_at)}</td><td className="mono inventory-user-uuid">{item.user_uuid}</td></tr>)}
      </tbody></table></div>}
    </section>
  </PageFrame>;
}
