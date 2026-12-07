'use client';

import { useState } from 'react';
import { CreateCandidatePayload, UpdateCandidatePayload, Candidate } from '@/types/candidate';
import { SuccessMessage, ErrorState, LoadingState } from '@/components/StateMessages';

interface CandidateFormProps {
  initialData?: Candidate;
  onSubmit: (data: CreateCandidatePayload | UpdateCandidatePayload) => Promise<void>;
  onSuccess?: () => void;
  submitLabel?: string;
}

export function CandidateForm({
  initialData,
  onSubmit,
  onSuccess,
  submitLabel = initialData ? 'Update Candidate' : 'Register Candidate',
}: CandidateFormProps) {
  const [formData, setFormData] = useState<CreateCandidatePayload>({
    full_name: initialData?.full_name || '',
    email: initialData?.email || '',
    phone: initialData?.phone || '',
    position: initialData?.position || '',
    linkedin_url: initialData?.linkedin_url || '',
    cv_url: initialData?.cv_url || '',
    experience_years: initialData?.experience_years || 0,
  });

  const [errors, setErrors] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(false);
  const [success, setSuccess] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);

  const validateEmail = (email: string): boolean => {
    return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);
  };

  const validateUrl = (url: string): boolean => {
    if (!url) return true;
    try {
      new URL(url);
      return true;
    } catch {
      return false;
    }
  };

  const validateForm = (): boolean => {
    const newErrors: Record<string, string> = {};

    if (!formData.full_name.trim()) {
      newErrors.full_name = 'Full name is required';
    }

    if (!formData.email.trim()) {
      newErrors.email = 'Email is required';
    } else if (!validateEmail(formData.email)) {
      newErrors.email = 'Invalid email format';
    }

    if (!formData.phone.trim()) {
      newErrors.phone = 'Phone is required';
    }

    if (!formData.position.trim()) {
      newErrors.position = 'Position is required';
    }

    if (!formData.experience_years || formData.experience_years < 0) {
      newErrors.experience_years = 'Valid experience years required';
    }

    if (formData.linkedin_url && !validateUrl(formData.linkedin_url)) {
      newErrors.linkedin_url = 'Invalid LinkedIn URL';
    }

    if (formData.cv_url && !validateUrl(formData.cv_url)) {
      newErrors.cv_url = 'Invalid CV URL';
    }

    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleChange = (
    e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement>
  ) => {
    const { name, value } = e.target;
    setFormData({
      ...formData,
      [name]: name === 'experience_years' ? parseFloat(value) || 0 : value,
    });

    if (errors[name]) {
      setErrors({ ...errors, [name]: '' });
    }
  };

  const handleSubmit = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();

    if (!validateForm()) {
      return;
    }

    try {
      setLoading(true);
      setSubmitError(null);
      await onSubmit(formData);
      setSuccess(true);
      setTimeout(() => onSuccess?.(), 2000);
    } catch (err) {
      setSubmitError(err instanceof Error ? err.message : 'Failed to save candidate');
      setSuccess(false);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return <LoadingState message="Saving..." />;
  }

  return (
    <form onSubmit={handleSubmit} style={{ maxWidth: '600px' }}>
      {success && <SuccessMessage message="Candidate saved successfully!" />}
      {submitError && <ErrorState message={submitError} />}

      <div className="form-group">
        <label htmlFor="full_name">Full Name *</label>
        <input
          type="text"
          id="full_name"
          name="full_name"
          value={formData.full_name}
          onChange={handleChange}
          disabled={loading}
        />
        {errors.full_name && <span className="error">{errors.full_name}</span>}
      </div>

      <div className="form-group">
        <label htmlFor="email">Email *</label>
        <input
          type="email"
          id="email"
          name="email"
          value={formData.email}
          onChange={handleChange}
          disabled={loading}
        />
        {errors.email && <span className="error">{errors.email}</span>}
      </div>

      <div className="form-group">
        <label htmlFor="phone">Phone *</label>
        <input
          type="tel"
          id="phone"
          name="phone"
          value={formData.phone}
          onChange={handleChange}
          disabled={loading}
        />
        {errors.phone && <span className="error">{errors.phone}</span>}
      </div>

      <div className="form-group">
        <label htmlFor="position">Position Applied For *</label>
        <input
          type="text"
          id="position"
          name="position"
          value={formData.position}
          onChange={handleChange}
          disabled={loading}
        />
        {errors.position && <span className="error">{errors.position}</span>}
      </div>

      <div className="form-group">
        <label htmlFor="experience_years">Years of Experience *</label>
        <input
          type="number"
          id="experience_years"
          name="experience_years"
          value={formData.experience_years}
          onChange={handleChange}
          min="0"
          step="0.5"
          disabled={loading}
        />
        {errors.experience_years && <span className="error">{errors.experience_years}</span>}
      </div>

      <div className="form-group">
        <label htmlFor="linkedin_url">LinkedIn Profile URL</label>
        <input
          type="url"
          id="linkedin_url"
          name="linkedin_url"
          placeholder="https://linkedin.com/in/..."
          value={formData.linkedin_url || ''}
          onChange={handleChange}
          disabled={loading}
        />
        {errors.linkedin_url && <span className="error">{errors.linkedin_url}</span>}
        <small>Optional: Link to LinkedIn profile</small>
      </div>

      <div className="form-group">
        <label htmlFor="cv_url">CV/Resume URL</label>
        <input
          type="url"
          id="cv_url"
          name="cv_url"
          placeholder="https://..."
          value={formData.cv_url || ''}
          onChange={handleChange}
          disabled={loading}
        />
        {errors.cv_url && <span className="error">{errors.cv_url}</span>}
        <small>Optional: Link to CV or resume</small>
      </div>

      <div className="flex" style={{ marginTop: '30px' }}>
        <button type="submit" className="btn-primary" disabled={loading}>
          {submitLabel}
        </button>
      </div>
    </form>
  );
}
