import { useEffect, useState } from 'react';
import { STATUS_LABELS, STAGE_LABELS } from '../services/utils.js';

export function CandidateFilters({
	onFiltersChange,
	onNewCandidate,
	initialSearch = '',
	initialStatus = '',
	initialStage = '',
}) {
	const [search, setSearch] = useState(initialSearch);
	const [status, setStatus] = useState(initialStatus);
	const [stage, setStage] = useState(initialStage);

	useEffect(() => {
		setSearch(initialSearch);
		setStatus(initialStatus);
		setStage(initialStage);
	}, [initialSearch, initialStage, initialStatus]);

	const update = (nextSearch, nextStatus, nextStage) =>
		onFiltersChange(nextSearch, nextStatus || undefined, nextStage || undefined);

	return (
		<section className="filters-block">
			<div className="section-title-row">
				<div>
					<p className="tracker-eyebrow">PEOPLE &amp; TALENT</p>
					<h1>Candidate pipeline</h1>
					<p className="tracker-subtitle">
						Track applicants and keep every recruitment process moving.
					</p>
				</div>
				<button className="btn-primary" onClick={onNewCandidate}>
					＋ New Candidate
				</button>
			</div>
			<div className="filter-toolbar">
				<label className="search-box">
					<span aria-hidden="true">⌕</span>
					<input
						type="search"
						placeholder="Search by name or email…"
						value={search}
						onChange={(event) => {
							const nextSearch = event.target.value;
							setSearch(nextSearch);
							update(nextSearch, status, stage);
						}}
					/>
				</label>
				<label className="filter-select">
					<span>Status</span>
					<select
						value={status}
						onChange={(event) => {
							const nextStatus = event.target.value;
							setStatus(nextStatus);
							update(search, nextStatus, stage);
						}}
					>
						<option value="">All statuses</option>
						{Object.entries(STATUS_LABELS).map(([key, label]) => (
							<option value={key} key={key}>
								{label}
							</option>
						))}
					</select>
				</label>
				<label className="filter-select">
					<span>Stage</span>
					<select
						value={stage}
						onChange={(event) => {
							const nextStage = event.target.value;
							setStage(nextStage);
							update(search, status, nextStage);
						}}
					>
						<option value="">All stages</option>
						{Object.entries(STAGE_LABELS).map(([key, label]) => (
							<option value={key} key={key}>
								{label}
							</option>
						))}
					</select>
				</label>
				{(search || status || stage) && (
					<button
						className="clear-filters"
						onClick={() => {
							setSearch('');
							setStatus('');
							setStage('');
							onFiltersChange('');
						}}
					>
						Clear filters
					</button>
				)}
			</div>
		</section>
	);
}
