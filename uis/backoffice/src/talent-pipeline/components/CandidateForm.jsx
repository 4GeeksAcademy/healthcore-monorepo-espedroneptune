import { useState } from 'react';
import { ErrorState, LoadingState, SuccessMessage } from './StateMessages.jsx';

export function CandidateForm({
	initialData,
	onSubmit,
	onSuccess,
	submitLabel = initialData ? 'Update Candidate' : 'Register Candidate',
}) {
	const [data, setData] = useState({
		full_name: initialData?.full_name || '',
		email: initialData?.email || '',
		phone: initialData?.phone || '',
		position: initialData?.position || '',
		linkedin_url: initialData?.linkedin_url || '',
		cv_url: initialData?.cv_url || '',
		experience_years: initialData?.experience_years ?? 0,
	});
	const [errors, setErrors] = useState({});
	const [loading, setLoading] = useState(false);
	const [success, setSuccess] = useState(false);
	const [error, setError] = useState('');

	const change = (event) => {
		const { name, value } = event.target;
		setData((current) => ({
			...current,
			[name]: name === 'experience_years' ? (value === '' ? '' : Number(value)) : value,
		}));
		setErrors((current) => ({ ...current, [name]: '' }));
	};

	const submit = async (event) => {
		event.preventDefault();
		const validationErrors = {};
		if (!data.full_name.trim()) validationErrors.full_name = 'Full name is required';
		if (!data.email.trim()) validationErrors.email = 'Email is required';
		else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(data.email)) {
			validationErrors.email = 'Enter a valid email';
		}
		if (!data.phone.trim()) validationErrors.phone = 'Phone is required';
		if (!data.position.trim()) validationErrors.position = 'Position is required';
		if (data.experience_years === '' || Number(data.experience_years) < 0) {
			validationErrors.experience_years = 'Enter valid years of experience';
		}
		for (const field of ['linkedin_url', 'cv_url']) {
			if (!data[field]) continue;
			try {
				new URL(data[field]);
			} catch {
				validationErrors[field] = 'Enter a valid URL';
			}
		}
		setErrors(validationErrors);
		if (Object.keys(validationErrors).length) return;

		try {
			setLoading(true);
			setError('');
			await onSubmit({
				...data,
				experience_years: Number(data.experience_years),
				linkedin_url: data.linkedin_url || null,
				cv_url: data.cv_url || null,
			});
			setSuccess(true);
			setTimeout(() => onSuccess?.(), 1500);
		} catch {
			setError('The candidate could not be saved. Check your connection and try again.');
			setSuccess(false);
		} finally {
			setLoading(false);
		}
	};

	if (loading) return <LoadingState message="Saving candidate…" />;

	return (
		<form className="candidate-form" onSubmit={submit}>
			{success && <SuccessMessage message="Candidate saved successfully." />}
			{error && <ErrorState message={error} />}
			<div className="form-grid">
				<Field label="Full name" name="full_name" value={data.full_name} onChange={change} error={errors.full_name} />
				<Field label="Email address" name="email" type="email" value={data.email} onChange={change} error={errors.email} />
				<Field label="Phone" name="phone" type="tel" value={data.phone} onChange={change} error={errors.phone} />
				<Field label="Position applied for" name="position" value={data.position} onChange={change} error={errors.position} />
				<Field label="Years of experience" name="experience_years" type="number" min="0" step="0.5" value={data.experience_years} onChange={change} error={errors.experience_years} />
				<Field label="LinkedIn profile URL" name="linkedin_url" type="url" value={data.linkedin_url} onChange={change} error={errors.linkedin_url} required={false} />
				<Field label="CV / Resume URL" name="cv_url" type="url" value={data.cv_url} onChange={change} error={errors.cv_url} required={false} />
			</div>
			<div className="form-actions">
				<button className="btn-primary" disabled={loading}>{submitLabel}</button>
			</div>
		</form>
	);
}

function Field({ label, name, value, onChange, type = 'text', min, step, error, required = true }) {
	const id = `candidate-${name}`;
	return (
		<label className="form-field" htmlFor={id}>
			{label}{required && <span className="required"> *</span>}
			<input id={id} name={name} type={type} value={value} min={min} step={step} onChange={onChange} aria-invalid={Boolean(error)} />
			{error && <small className="field-error">{error}</small>}
		</label>
	);
}
