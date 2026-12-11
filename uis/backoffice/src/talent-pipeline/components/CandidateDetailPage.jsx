import {useCallback,useEffect,useState} from 'react';
import {apiService} from '../services/api.js';
import {formatDate} from '../services/utils.js';
import {LoadingState,ErrorState} from './StateMessages.jsx';
import {CandidateForm} from './CandidateForm.jsx';
import {StatusControl,StageControl} from './StatusStageControl.jsx';
import {CandidateNotes} from './CandidateNotes.jsx';
export function CandidateDetailPage({ candidateId, router }) {
	const isNew = candidateId === 'new';
	const [candidate, setCandidate] = useState(null);
	const [loading, setLoading] = useState(!isNew);
	const [error, setError] = useState('');
	const [editing, setEditing] = useState(isNew);

	const load = useCallback(async () => {
		if (isNew) return;
		try {
			setLoading(true);
			setError('');
			const result = await apiService.getCandidateById(candidateId);
			if (!result || typeof result !== 'object' || Array.isArray(result)) throw new Error('unexpected response');
			setCandidate(result);
		} catch {
			setError('Candidate details could not be loaded. Check your connection and try again.');
		} finally {
			setLoading(false);
		}
	}, [candidateId, isNew]);

	useEffect(() => {
		load();
	}, [load]);

	const save = async (data) => {
		if (isNew) {
			const created = await apiService.createCandidate(data);
			if (!created?.id) throw new Error('The candidate was saved, but the profile could not be opened. Refresh and try again.');
			router.push(`/candidates/${encodeURIComponent(created.id)}`);
			return;
		}
		setCandidate(await apiService.updateCandidate(candidateId, data));
		setEditing(false);
	};

	if (loading) return <LoadingState message="Loading candidate profile…" />;
	if (error) return <ErrorState message={error} onRetry={load} />;

	return (
		<>
			<button className="back-link" onClick={() => router.back()}>
				← Back to candidates
			</button>
			{isNew ? (
				<>
					<div className="detail-page-heading">
						<p className="tracker-eyebrow">NEW APPLICANT</p>
						<h1>Register candidate</h1>
						<p>Add a candidate to the HealthCore talent pipeline.</p>
					</div>
					<CandidateForm onSubmit={save} />
				</>
			) : !candidate ? (
				<ErrorState message="Candidate not found" onRetry={load} />
			) : (
				<>
					<div className="profile-heading">
						<div className="profile-avatar">
							{(candidate.full_name || '?')
								.split(/\s+/)
								.map((part) => part[0])
								.slice(0, 2)
								.join('')
								.toUpperCase()}
						</div>
						<div className="profile-title">
							<p className="tracker-eyebrow">CANDIDATE PROFILE</p>
							<h1>{candidate.full_name}</h1>
							<p>{candidate.position}</p>
						</div>
						{!editing && (
							<button className="btn-secondary" onClick={() => setEditing(true)}>
								Edit candidate
							</button>
						)}
					</div>
					{editing ? (
						<section className="edit-panel">
							<div className="section-heading">
								<div>
									<p className="tracker-eyebrow">PROFILE INFORMATION</p>
									<h2>Edit candidate</h2>
								</div>
							</div>
							<CandidateForm
								key={candidate.id}
								initialData={candidate}
								onSubmit={save}
								onSuccess={() => setEditing(false)}
								submitLabel="Save changes"
							/>
							<button className="cancel-edit" onClick={() => setEditing(false)}>
								Cancel editing
							</button>
						</section>
					) : (
						<>
							<div className="profile-grid">
								<section className="profile-card">
									<p className="tracker-eyebrow">CONTACT</p>
									<h2>Contact information</h2>
									<Detail label="Email">
										<a href={`mailto:${candidate.email}`}>{candidate.email}</a>
									</Detail>
									<Detail label="Phone">
										<a href={`tel:${candidate.phone}`}>{candidate.phone}</a>
									</Detail>
								</section>
								<section className="profile-card">
									<p className="tracker-eyebrow">EXPERIENCE</p>
									<h2>Professional information</h2>
									<Detail label="Experience">{candidate.experience_years} years</Detail>
									{candidate.linkedin_url && (
										<Detail label="LinkedIn">
											<a href={candidate.linkedin_url} target="_blank" rel="noreferrer">
												View profile ↗
											</a>
										</Detail>
									)}
									{candidate.cv_url && (
										<Detail label="CV / Resume">
											<a href={candidate.cv_url} target="_blank" rel="noreferrer">
												Open document ↗
											</a>
										</Detail>
									)}
								</section>
								<section className="profile-card">
									<p className="tracker-eyebrow">APPLICATION</p>
									<h2>Application details</h2>
									<Detail label="Applied">{formatDate(candidate.applied_at)}</Detail>
									<Detail label="Last updated">{formatDate(candidate.updated_at)}</Detail>
								</section>
							</div>
							<div className="control-grid">
								<StatusControl candidate={candidate} onUpdate={setCandidate} />
								<StageControl candidate={candidate} onUpdate={setCandidate} />
							</div>
							<CandidateNotes candidateId={candidate.id} candidateName={candidate.full_name} />
						</>
					)}
				</>
			)}
		</>
	);
}
function Detail({label,children}){return <div className="detail-row"><span>{label}</span><strong>{children}</strong></div>}
