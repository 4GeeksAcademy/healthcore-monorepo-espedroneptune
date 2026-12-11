import {useCallback,useEffect,useState} from 'react';
import {apiService} from '../services/api.js';
import {CandidateFilters} from './CandidateFilters.jsx';
import {CandidateList} from './CandidateList.jsx';
import {LoadingState,ErrorState,EmptyState} from './StateMessages.jsx';
export function CandidatesPageContent({ router, searchParams }) {
	const [candidates, setCandidates] = useState([]);
	const [loading, setLoading] = useState(true);
	const [error, setError] = useState('');
	const search = searchParams.get('search') || '';
	const status = searchParams.get('status') || '';
	const stage = searchParams.get('stage') || '';

	const load = useCallback(async () => {
		try {
			setLoading(true);
			setError('');
			const result = await apiService.getCandidates({
					search: search || undefined,
					status: status || undefined,
					stage: stage || undefined,
			});
			if (!Array.isArray(result)) throw new Error('unexpected response');
			setCandidates(result);
		} catch {
			setError('Candidates could not be loaded. Check your connection and try again.');
		} finally {
			setLoading(false);
		}
	}, [search, stage, status]);

	useEffect(() => {
		load();
	}, [load]);

	const change = (nextSearch, nextStatus, nextStage) => {
		const params = new URLSearchParams();
		if (nextSearch) params.set('search', nextSearch);
		if (nextStatus) params.set('status', nextStatus);
		if (nextStage) params.set('stage', nextStage);
		router.push(`/${params.toString() ? `?${params}` : ''}`);
	};

	return (
		<>
			<CandidateFilters
				initialSearch={search}
				initialStatus={status}
				initialStage={stage}
				onFiltersChange={change}
				onNewCandidate={() => router.push('/candidates/new')}
			/>
			{loading ? (
				<LoadingState message="Loading candidates…" />
			) : error ? (
				<ErrorState message={error} onRetry={load} />
			) : candidates.length ? (
				<>
					<div className="results-heading">
						<strong>{candidates.length} candidates</strong>
						<span>Updated live from the recruitment workspace</span>
					</div>
					<CandidateList
						candidates={candidates}
						onOpen={(id) => router.push(`/candidates/${encodeURIComponent(id)}`)}
					/>
				</>
			) : (
				<EmptyState
					title="No candidates found"
					message="Try adjusting your search or filters."
					action={{
						label: '+ New Candidate',
						onClick: () => router.push('/candidates/new'),
					}}
				/>
			)}
		</>
	);
}
