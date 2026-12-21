import { useMemo, useState } from "react";
import {
  filterClaims,
  filterAppointmentsByStatus,
  sortClaimsById,
  sortAppointmentsByDate,
  groupClaimsBy,
} from "../../../src/utils/collections.ts";
import {
  findClaimById,
  findClinicianById,
  binarySearchClaimById,
} from "../../../src/utils/search.ts";
import {
  calculateDenialRate,
  denialRateByPayer,
  flagHighDenialPayers,
  calculateNoShowCost,
  noShowRateByLocation,
  flagHighNoShowLocations,
  generateCMEReport,
  getCliniciansAtRisk,
  getCliniciansWithExpiringLicences,
} from "../../../src/utils/transformations.ts";
import {
  validateClaim,
  validateClinician,
  isDenialRateAboveThreshold,
  isNoShowRateAboveThreshold,
} from "../../../src/utils/validations.ts";

const locations = [
  { locationId: "us-tx-001", name: "HealthCore Austin Central", city: "Austin", stateOrCountry: "TX", country: "US", phone: "(512) 340-8800", averageConsultationFee: { primary_care: 180, chronic_disease: 220, preventive: 150, specialist: 320, womens_health: 240, paediatric: 175, mental_health: 200 } },
  { locationId: "us-fl-001", name: "HealthCore Miami", city: "Miami", stateOrCountry: "FL", country: "US", phone: "(305) 510-7700", averageConsultationFee: { primary_care: 195, chronic_disease: 235, preventive: 160, specialist: 340, womens_health: 255, paediatric: 185, mental_health: 215 } },
  { locationId: "us-ga-001", name: "HealthCore Atlanta", city: "Atlanta", stateOrCountry: "GA", country: "US", phone: "(404) 330-9900", averageConsultationFee: { primary_care: 170, chronic_disease: 210, preventive: 145, specialist: 310, womens_health: 230, paediatric: 165, mental_health: 190 } },
];
const claims = [
  { claimId: "CLM-000001", patientId: "HC-A3F291", locationId: "us-tx-001", serviceType: "primary_care", payerName: "BlueCross", payerId: "BC001", submissionDate: "2025-03-10", claimAmount: 180, status: "approved", resubmitted: false },
  { claimId: "CLM-000002", patientId: "HC-B7K442", locationId: "us-fl-001", serviceType: "specialist", payerName: "Aetna", payerId: "AET002", submissionDate: "2025-03-11", claimAmount: 340, status: "denied", denialReason: "missing_authorisation", resubmitted: false },
  { claimId: "CLM-000003", patientId: "HC-C2M881", locationId: "us-ga-001", serviceType: "chronic_disease", payerName: "Medicare", payerId: "MED003", submissionDate: "2025-03-12", claimAmount: 210, status: "approved", resubmitted: false },
  { claimId: "CLM-000004", patientId: "HC-D9P553", locationId: "us-tx-001", serviceType: "preventive", payerName: "BlueCross", payerId: "BC001", submissionDate: "2025-03-13", claimAmount: 150, status: "denied", denialReason: "coding_error", resubmitted: true },
  { claimId: "CLM-000005", patientId: "HC-E4Q117", locationId: "us-fl-001", serviceType: "mental_health", payerName: "Cigna", payerId: "CIG004", submissionDate: "2025-03-14", claimAmount: 215, status: "pending", resubmitted: false },
];
const appointments = [
  { appointmentId: "APT-000001", patientId: "HC-A3F291", locationId: "us-tx-001", serviceType: "primary_care", scheduledDate: "2025-03-10", scheduledTime: "09:00", status: "completed", confirmedAt: "2025-03-09T14:00:00Z" },
  { appointmentId: "APT-000002", patientId: "HC-F6R228", locationId: "us-fl-001", serviceType: "specialist", scheduledDate: "2025-03-11", scheduledTime: "11:30", status: "no_show", noShowReason: "Patient did not call to cancel" },
  { appointmentId: "APT-000003", patientId: "HC-G1S774", locationId: "us-tx-001", serviceType: "chronic_disease", scheduledDate: "2025-03-12", scheduledTime: "14:00", status: "no_show", noShowReason: "Unreachable before appointment" },
  { appointmentId: "APT-000004", patientId: "HC-H8T390", locationId: "us-ga-001", serviceType: "preventive", scheduledDate: "2025-03-13", scheduledTime: "10:00", status: "completed", confirmedAt: "2025-03-12T09:30:00Z" },
  { appointmentId: "APT-000005", patientId: "HC-I5U661", locationId: "us-fl-001", serviceType: "mental_health", scheduledDate: "2025-03-14", scheduledTime: "16:00", status: "no_show", noShowReason: "Transportation issue reported" },
];
const clinicians = [
  { clinicianId: "CLN-000001", firstName: "Marcus", lastName: "Reid", role: "physician", locationId: "us-tx-001", licenceState: "TX", licenceExpiryDate: "2026-06-30", cmeHoursRequired: 40, cmeHoursLogged: 28, cmeYearStartDate: "2025-01-01" },
  { clinicianId: "CLN-000002", firstName: "Sandra", lastName: "Flores", role: "nurse_practitioner", locationId: "us-fl-001", licenceState: "FL", licenceExpiryDate: "2025-05-15", cmeHoursRequired: 30, cmeHoursLogged: 6, cmeYearStartDate: "2025-01-01" },
  { clinicianId: "CLN-000003", firstName: "David", lastName: "Okafor", role: "physician", locationId: "us-ga-001", licenceState: "GA", licenceExpiryDate: "2027-01-01", cmeHoursRequired: 40, cmeHoursLogged: 40, cmeYearStartDate: "2025-01-01" },
];
const viewCopy = {
  overview: ["Operations overview", "A working view of billing performance, missed visits, and clinician compliance."],
  claims: ["Claims", "Search submitted claims, review denials, and compare payer performance."],
  attendance: ["No-show impact", "Estimate missed-visit revenue by clinic and inspect appointment outcomes."],
  cme: ["CME compliance", "Track clinician progress through the current education cycle and licence window."],
};
const formatRate = (rate) => `${Number(rate).toFixed(2)}%`;
const formatMoney = (amount) => new Intl.NumberFormat("en-US", { style: "currency", currency: "USD", maximumFractionDigits: 2 }).format(amount);
const formatDate = (date) => new Intl.DateTimeFormat("en-US", { month: "short", day: "numeric", year: "numeric", timeZone: "UTC" }).format(new Date(`${date}T00:00:00Z`));
const shortLocation = (id) => locations.find((location) => location.locationId === id)?.city ?? id;
const readable = (value) => value?.replaceAll("_", " ") ?? "—";
const TableMessage = ({ children, columns }) => <tr><td colSpan={columns}>{children}</td></tr>;

function BarList({ entries, isAlert }) {
  if (!entries.length) return <p className="search-note">No records in this view.</p>;
  return <div className="bar-list">{entries.map(([label, rate]) => {
    const alert = isAlert(rate);
    return <div className="bar-row" key={label}><div className="bar-label"><span>{label}</span><strong className={alert ? "text-alert" : ""}>{formatRate(rate)}</strong></div><div className="bar-track" aria-label={formatRate(rate)}><div className={`bar-fill ${alert ? "is-alert" : ""}`} style={{ width: `${Math.max(0, Math.min(100, rate))}%` }} /></div></div>;
  })}</div>;
}

export default function Dashboard({ onSuppliers, onTalentPipeline, onIncidents, onInventory }) {
  const [view, setView] = useState("overview");
  const [asOfDate, setAsOfDate] = useState("2025-03-15");
  const [weekEnding, setWeekEnding] = useState("2025-03-16");
  const [claimLocation, setClaimLocation] = useState("");
  const [claimStatus, setClaimStatus] = useState("");
  const [claimSearch, setClaimSearch] = useState("");
  const [claimSort, setClaimSort] = useState("asc");
  const [appointmentLocation, setAppointmentLocation] = useState("");
  const [appointmentStatus, setAppointmentStatus] = useState("all");
  const [clinicianSearch, setClinicianSearch] = useState("");

  const reports = useMemo(() => generateCMEReport(clinicians, asOfDate), [asOfDate]);
  const payerRates = useMemo(() => denialRateByPayer(claims), []);
  const locationRates = useMemo(() => noShowRateByLocation(appointments), []);
  const highPayers = useMemo(() => flagHighDenialPayers(claims), []);
  const highNoShow = useMemo(() => flagHighNoShowLocations(appointments), []);
  const atRisk = useMemo(() => getCliniciansAtRisk(clinicians, asOfDate), [asOfDate]);
  const expiring = useMemo(() => getCliniciansWithExpiringLicences(clinicians, asOfDate, 90), [asOfDate]);
  const denialRate = calculateDenialRate(claims);
  const noShowTotal = locations.reduce((sum, location) => sum + calculateNoShowCost(appointments, location, weekEnding), 0);
  const eligibleVisits = appointments.filter((appointment) => ["completed", "no_show"].includes(appointment.status)).length;
  const noShows = filterAppointmentsByStatus(appointments, ["no_show"]).length;
  const claimFilters = { ...(claimLocation ? { locationId: claimLocation } : {}), ...(claimStatus ? { status: claimStatus } : {}) };
  const visibleClaims = sortClaimsById(filterClaims(claims, claimFilters), claimSort).filter((claim) => `${claim.claimId} ${claim.payerName} ${claim.locationId}`.toLowerCase().includes(claimSearch.trim().toLowerCase()));
  const claimGroups = groupClaimsBy(visibleClaims, "payerName");
  const exactClaim = claimSearch.trim() ? findClaimById(claims, claimSearch.trim()) : null;
  const exactClaimIndex = claimSearch.trim() ? binarySearchClaimById(sortClaimsById(claims, "asc"), claimSearch.trim()) : -1;
  const selectedLocation = locations.find((location) => location.locationId === appointmentLocation);
  const attendanceEligible = appointments.filter((appointment) => (!appointmentLocation || appointment.locationId === appointmentLocation) && ["completed", "no_show"].includes(appointment.status));
  const attendanceMissed = attendanceEligible.filter((appointment) => appointment.status === "no_show").length;
  const attendanceRate = appointmentLocation ? locationRates[appointmentLocation] ?? 0 : attendanceEligible.length ? Number(((attendanceMissed / attendanceEligible.length) * 100).toFixed(2)) : 0;
  const attendanceCost = selectedLocation ? calculateNoShowCost(appointments, selectedLocation, weekEnding) : locations.reduce((sum, location) => sum + calculateNoShowCost(appointments, location, weekEnding), 0);
  const visibleAppointments = sortAppointmentsByDate(appointmentStatus === "all" ? appointments : filterAppointmentsByStatus(appointments, [appointmentStatus]), "asc").filter((appointment) => !appointmentLocation || appointment.locationId === appointmentLocation);
  const exactClinician = clinicianSearch.trim() ? findClinicianById(clinicians, clinicianSearch.trim()) : null;
  const visibleCme = reports.filter((entry) => !clinicianSearch.trim() || entry.clinicianId.toLowerCase().includes(clinicianSearch.trim().toLowerCase()) || entry.fullName.toLowerCase().includes(clinicianSearch.trim().toLowerCase()));
  const claimChecks = claims.map((claim) => validateClaim(claim, locations.map((location) => location.locationId), asOfDate));
  const clinicianChecks = clinicians.map((clinician) => validateClinician(clinician, asOfDate));
  const validationErrors = [...claimChecks, ...clinicianChecks].reduce((sum, result) => sum + result.errors.length, 0);
  const attention = [
    ...highPayers.map((payer) => ({ title: `${payer} denial rate`, detail: "Payer exceeds the 8% benchmark", value: formatRate(payerRates[payer]) })),
    ...highNoShow.map((id) => ({ title: `${shortLocation(id)} no-show rate`, detail: "Clinic exceeds the 20% alert level", value: formatRate(locationRates[id]) })),
    ...atRisk.map((person) => ({ title: `${person.firstName} ${person.lastName}`, detail: "CME cycle is at risk or overdue", value: person.clinicianId })),
    ...expiring.map((person) => ({ title: `${person.firstName} ${person.lastName}`, detail: "Licence expires within 90 days", value: formatDate(person.licenceExpiryDate) })),
  ];
  const setTab = (next) => setView(next);

  return <div className="app-shell">
    <aside className="sidebar" aria-label="HealthCore operations">
      <a className="brand" href="#overview" onClick={() => setTab("overview")} aria-label="HealthCore operations home"><span className="brand-mark" aria-hidden="true">HC</span><span className="brand-copy"><strong>HealthCore</strong><small>OPERATIONS</small></span></a>
      <div className="sidebar-label">WORKSPACE</div>
      <nav className="view-nav" role="tablist" aria-label="Operations views">{[["overview", "01", "Overview"], ["claims", "02", "Claims"], ["attendance", "03", "No-shows"], ["cme", "04", "CME"]].map(([id, index, label]) => <button key={id} id={`tab-${id}`} className={`view-tab ${view === id ? "is-active" : ""}`} type="button" role="tab" aria-selected={view === id} aria-controls={`view-${id}`} onClick={() => setTab(id)}><span className="nav-index">{index}</span>{label}</button>)}</nav>
      <div className="sidebar-label">ADMINISTRATION</div><nav className="view-nav" aria-label="Administration views"><button id="tab-suppliers" className="view-tab" type="button" onClick={onSuppliers}><span className="nav-index">05</span>Suppliers</button><button id="tab-talent" className="view-tab" type="button" onClick={onTalentPipeline}><span className="nav-index">06</span>Talent Pipeline</button><button id="tab-incidents" className="view-tab" type="button" onClick={onIncidents}><span className="nav-index">07</span>Incident Manager</button><button id="tab-inventory" className="view-tab" type="button" onClick={onInventory}><span className="nav-index">08</span>Medical Supplies</button></nav>
      <div className="sidebar-foot"><span className="status-dot" aria-hidden="true" /><span>Sample workspace</span><span className="env-tag">LOCAL</span></div>
    </aside>
    <main id="main-content" className="main-content">
      <header className="topbar"><div className="crumb"><span>HealthCore Digital</span><span className="crumb-slash">/</span><strong>Operations</strong></div><div className="topbar-right"><span className="sample-label"><span className="sample-dot" aria-hidden="true" />Sample records</span><span className="topbar-date">REPORT 01 <span>·</span> US + UK</span></div></header>
      <section className="page-heading" aria-labelledby="page-title"><div><p className="eyebrow" id="heading-kicker">MONDAY OPERATIONS REPORT <span>—</span> {formatDate(asOfDate).toUpperCase()}</p><h1 id="page-title">{viewCopy[view][0]}</h1><p className="page-subtitle" id="page-subtitle">{viewCopy[view][1]}</p></div><div className="date-control"><label htmlFor="as-of-date">Report date</label><input id="as-of-date" type="date" value={asOfDate} onChange={(event) => setAsOfDate(event.target.value || "2025-03-15")} /></div></section>
      <section className="metric-grid" aria-label="Key operational measures">
        <article className="metric metric-ink"><div className="metric-top"><span>CLAIM DENIAL RATE</span><span className="metric-mark mark-coral" aria-hidden="true" /></div><div className="metric-value">{formatRate(denialRate)}</div><div className="metric-bottom"><span>{claims.filter((claim) => claim.status === "denied").length} of {claims.length} claims denied</span><span className="benchmark">8% benchmark</span></div></article>
        <article className="metric metric-ink"><div className="metric-top"><span>NO-SHOW COST · 7 DAYS</span><span className="metric-mark mark-gold" aria-hidden="true" /></div><div className="metric-value">{formatMoney(noShowTotal)}</div><div className="metric-bottom"><span>{noShows} missed visits · {eligibleVisits} completed or missed</span><span className="benchmark">estimated USD</span></div></article>
        <article className="metric metric-accent"><div className="metric-top"><span>CME COMPLETE</span><span className="metric-mark mark-deep" aria-hidden="true" /></div><div className="metric-value">{reports.filter((entry) => entry.complianceStatus === "complete").length} / {clinicians.length}</div><div className="metric-bottom"><span>{atRisk.length} clinicians at risk or overdue</span><span className="benchmark">current cycle</span></div></article>
      </section>
      <div className="sr-only" aria-live="polite">{viewCopy[view][0]} view selected</div>
      <section id="view-overview" className="view-panel" role="tabpanel" aria-labelledby="tab-overview" hidden={view !== "overview"}>
        <div className="overview-grid">
          <section className="report-section"><div className="section-heading"><div><p className="section-kicker">REVENUE CYCLE</p><h2>Denials by payer</h2></div><span className="unit-note">% OF CLAIMS</span></div><BarList entries={Object.entries(payerRates)} isAlert={isDenialRateAboveThreshold} /><div className="section-footnote">{highPayers.length ? <><span className="text-alert">Above 8%:</span> {highPayers.join(", ")}</> : <span className="text-good">No payers exceed the 8% benchmark.</span>}</div></section>
          <section className="report-section"><div className="section-heading"><div><p className="section-kicker">PATIENT ACCESS</p><h2>No-show rate by clinic</h2></div><span className="unit-note">20% ALERT</span></div><BarList entries={Object.entries(locationRates).map(([id, rate]) => [shortLocation(id), rate])} isAlert={isNoShowRateAboveThreshold} /><div className="section-footnote">{highNoShow.length ? <><span className="text-alert">Above 20%:</span> {highNoShow.map(shortLocation).join(", ")}</> : <span className="text-good">No clinic exceeds the 20% alert level.</span>}</div></section>
        </div>
        <div className="overview-lower"><section className="report-section attention-section"><div className="section-heading"><div><p className="section-kicker">FOLLOW-UP</p><h2>Needs attention</h2></div></div><div className="attention-list">{attention.length ? attention.map((item) => <div className="attention-item" key={`${item.title}-${item.value}`}><span className="attention-pin" aria-hidden="true" /><span><strong>{item.title}</strong><br /><small>{item.detail}</small></span><span className="attention-value">{item.value}</span></div>) : <div className="attention-item"><span className="attention-pin is-clear" aria-hidden="true" /><span><strong>No alerts for this report date</strong><br /><small>All thresholds are within range.</small></span></div>}</div></section>
          <section className="report-section quality-section"><div className="section-heading"><div><p className="section-kicker">INPUT CHECKS</p><h2>Sample data quality</h2></div><span className="quality-seal" aria-hidden="true">✓</span></div><p className="quality-summary">{validationErrors === 0 ? "All sample records pass the available validators." : `${validationErrors} validation issue${validationErrors === 1 ? "" : "s"} found.`}</p><div className="quality-detail"><span>{claimChecks.filter((result) => result.valid).length} / {claims.length} claims pass validation</span><span>{clinicianChecks.filter((result) => result.valid).length} / {clinicians.length} clinicians pass validation</span><span>{reports.length} CME reports generated for {formatDate(asOfDate)}</span></div></section></div>
      </section>
      <section id="view-claims" className="view-panel" role="tabpanel" aria-labelledby="tab-claims" hidden={view !== "claims"}><section className="report-section full-section"><div className="section-heading section-heading-wrap"><div><p className="section-kicker">BILLING · CLAIMS</p><h2>Claim register</h2></div><span className="unit-note">{visibleClaims.length} / {claims.length} CLAIMS</span></div>
        <div className="filter-row"><label className="field-control">Clinic<select value={claimLocation} onChange={(event) => setClaimLocation(event.target.value)}><option value="">All clinics</option>{locations.map((location) => <option key={location.locationId} value={location.locationId}>{location.name}</option>)}</select></label><label className="field-control">Status<select value={claimStatus} onChange={(event) => setClaimStatus(event.target.value)}><option value="">All statuses</option>{["submitted", "approved", "denied", "pending", "appealed"].map((status) => <option key={status}>{status}</option>)}</select></label><label className="field-control search-control">Find claim<input type="search" placeholder="CLM-000001" autoComplete="off" value={claimSearch} onChange={(event) => setClaimSearch(event.target.value)} /></label><label className="field-control">Sort<select value={claimSort} onChange={(event) => setClaimSort(event.target.value)}><option value="asc">ID ascending</option><option value="desc">ID descending</option></select></label></div>
        <p className="search-note" aria-live="polite">{claimSearch.trim() ? exactClaim && exactClaimIndex >= 0 ? `Exact match found at sorted index ${exactClaimIndex}.` : `${visibleClaims.length} matching claim${visibleClaims.length === 1 ? "" : "s"}.` : "Search by claim ID, payer, or clinic ID."}</p><div className="table-scroll"><table><thead><tr><th>Claim ID</th><th>Payer</th><th>Clinic</th><th>Service</th><th>Amount</th><th>Status</th><th>Denial reason</th></tr></thead><tbody>{visibleClaims.length ? visibleClaims.map((claim) => <tr key={claim.claimId}><td className="mono">{claim.claimId}</td><td>{claim.payerName}</td><td>{shortLocation(claim.locationId)}</td><td>{readable(claim.serviceType)}</td><td>{formatMoney(claim.claimAmount)}</td><td><span className={`status-label status-${claim.status}`}>{readable(claim.status)}</span></td><td>{readable(claim.denialReason)}</td></tr>) : <TableMessage columns={7}>No claims match these filters.</TableMessage>}</tbody></table></div><div className="group-summary"><span className="section-kicker">VISIBLE CLAIMS BY PAYER</span><div id="claim-groups">{Object.entries(claimGroups).length ? Object.entries(claimGroups).map(([payer, payerClaims]) => <span key={payer}>{payer} · {payerClaims.length}</span>) : "—"}</div></div>
      </section></section>
      <section id="view-attendance" className="view-panel" role="tabpanel" aria-labelledby="tab-attendance" hidden={view !== "attendance"}><section className="report-section full-section"><div className="section-heading section-heading-wrap"><div><p className="section-kicker">PATIENT ACCESS · APPOINTMENTS</p><h2>No-show impact</h2></div><div className="filter-row compact-filters"><label className="field-control">Week ending<input type="date" value={weekEnding} onChange={(event) => setWeekEnding(event.target.value || "2025-03-16")} /></label><label className="field-control">Clinic<select value={appointmentLocation} onChange={(event) => setAppointmentLocation(event.target.value)}><option value="">All clinics</option>{locations.map((location) => <option key={location.locationId} value={location.locationId}>{location.name}</option>)}</select></label><label className="field-control">Show<select value={appointmentStatus} onChange={(event) => setAppointmentStatus(event.target.value)}><option value="all">All appointments</option><option value="no_show">No-shows</option><option value="completed">Completed</option></select></label></div></div>
        <div className="attendance-summary"><div><span className="section-kicker">ESTIMATED LOST REVENUE</span><strong>{formatMoney(attendanceCost)}</strong><span>{selectedLocation?.name ?? "All sample clinics"} · 7 calendar days through {weekEnding ? formatDate(weekEnding) : "—"}</span></div><div><span className="section-kicker">NO-SHOW RATE</span><strong>{formatRate(attendanceRate)}</strong><span>{attendanceMissed} no-shows / {attendanceEligible.length} completed or missed visits</span></div><div><span className="section-kicker">ALERT LEVEL</span><strong className={appointmentLocation && highNoShow.includes(appointmentLocation) ? "text-alert" : ""}>{appointmentLocation ? highNoShow.includes(appointmentLocation) ? "Above threshold" : "Within threshold" : `${highNoShow.length} of ${locations.length} clinics`}</strong><span>20% location threshold</span></div></div>
        <div className="table-scroll"><table><thead><tr><th>Appointment</th><th>Clinic</th><th>Date</th><th>Time</th><th>Service</th><th>Status</th><th>Reason</th></tr></thead><tbody>{visibleAppointments.length ? visibleAppointments.map((appointment) => <tr key={appointment.appointmentId}><td className="mono">{appointment.appointmentId}</td><td>{shortLocation(appointment.locationId)}</td><td>{formatDate(appointment.scheduledDate)}</td><td className="mono">{appointment.scheduledTime}</td><td>{readable(appointment.serviceType)}</td><td><span className={`status-label status-${appointment.status}`}>{readable(appointment.status)}</span></td><td>{appointment.noShowReason ?? "—"}</td></tr>) : <TableMessage columns={7}>No appointments match these filters.</TableMessage>}</tbody></table></div>
      </section></section>
      <section id="view-cme" className="view-panel" role="tabpanel" aria-labelledby="tab-cme" hidden={view !== "cme"}><section className="report-section full-section"><div className="section-heading section-heading-wrap"><div><p className="section-kicker">PEOPLE · LICENSURE</p><h2>CME compliance</h2></div><label className="field-control search-control">Find clinician<input type="search" placeholder="CLN-000001" autoComplete="off" value={clinicianSearch} onChange={(event) => setClinicianSearch(event.target.value)} /></label></div>
        <div className="cme-summary"><span><strong>{reports.filter((entry) => entry.complianceStatus === "complete").length}</strong> complete</span><span><strong>{atRisk.length}</strong> at risk or overdue</span><span><strong>{expiring.length}</strong> licences expiring within 90 days</span></div><p className="search-note" aria-live="polite">{clinicianSearch.trim() ? exactClinician ? `Exact match: ${exactClinician.firstName} ${exactClinician.lastName}.` : `${visibleCme.length} matching clinician${visibleCme.length === 1 ? "" : "s"}.` : "Search by clinician ID or name."}</p>
        <div className="table-scroll"><table><thead><tr><th>Clinician</th><th>Role / clinic</th><th>Hours</th><th>Cycle progress</th><th>Days left</th><th>Licence expires</th><th>Licence days</th><th>Status</th></tr></thead><tbody>{visibleCme.length ? visibleCme.map((entry) => <tr key={entry.clinicianId}><td><strong>{entry.fullName}</strong><br /><span className="mono">{entry.clinicianId}</span></td><td>{readable(entry.role)}<br /><span className="muted-cell">{shortLocation(entry.locationId)}</span></td><td className="mono">{entry.hoursLogged} / {entry.hoursRequired} h</td><td><div className="progress-cell"><span>{entry.percentComplete.toFixed(1)}%</span><span className="mono">{entry.hoursRemaining} h left</span><div className="progress-track"><span className={entry.complianceStatus === "at_risk" || entry.complianceStatus === "overdue" ? "is-low" : ""} style={{ width: `${Math.max(0, Math.min(100, entry.percentComplete))}%` }} /></div></div></td><td className="mono">{entry.daysRemainingInCycle}</td><td>{formatDate(entry.licenceExpiryDate)}</td><td className="mono">{entry.licenceDaysRemaining}</td><td><span className={`status-label status-${entry.complianceStatus}`}>{readable(entry.complianceStatus)}</span></td></tr>) : <TableMessage columns={8}>No clinicians match this search.</TableMessage>}</tbody></table></div>
        <div className="cme-footnote"><span className="section-kicker">POLICY</span><span>At risk when completion trails cycle pace by more than 15 percentage points. First licence alert: 90 days.</span></div>
      </section></section>
      <footer className="page-footer"><span>HEALTHCORE DIGITAL</span><span>Sample records · No patient data is sent or stored</span></footer>
    </main>
  </div>;
}
