import { useEffect, useState } from 'react';
import { apiService } from '../services/api.js';
import { STATUS_LABELS, STAGE_LABELS } from '../services/utils.js';
import { ErrorState, SuccessMessage } from './StateMessages.jsx';

export function StatusControl({ candidate, onUpdate }) { return <Control type="status" candidate={candidate} onUpdate={onUpdate} />; }
export function StageControl({ candidate, onUpdate }) { return <Control type="stage" candidate={candidate} onUpdate={onUpdate} />; }

function Control({ type, candidate, onUpdate }) {
	const options = type === 'status' ? STATUS_LABELS : STAGE_LABELS;
	const [value, setValue] = useState(candidate[type]);
	const [busy, setBusy] = useState(false);
	const [error, setError] = useState('');
	const [ok, setOk] = useState(false);
	useEffect(() => setValue(candidate[type]), [candidate, type]);

	const change = async (event) => {
		const next = event.target.value;
		setBusy(true);
		setError('');
		setOk(false);
		try {
			const updated = await apiService.patchCandidate(candidate.id, { [type]: next });
			if (!updated || typeof updated !== 'object' || Array.isArray(updated)) throw new Error('unexpected response');
			setValue(next);
			onUpdate(updated);
			setOk(true);
		} catch {
			setValue(candidate[type]);
			setError(`The candidate ${type} could not be updated. Please try again.`);
		} finally {
			setBusy(false);
		}
	};

	return <section className="control-card"><label>{type === 'status' ? 'Candidate status' : 'Recruitment stage'}<select value={value} onChange={change} disabled={busy}>{Object.entries(options).map(([key, label]) => <option value={key} key={key}>{label}</option>)}</select></label>{ok && <SuccessMessage message={`${type === 'status' ? 'Status' : 'Stage'} updated.`} />}{error && <ErrorState message={error} />}</section>;
}
