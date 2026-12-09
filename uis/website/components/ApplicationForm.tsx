'use client';

import { useState } from 'react';
import type { ApplicationFormData, ValidationError } from '@/types/application';
import { validateApplicationForm } from '@/lib/validation';

export function ApplicationForm() {
  const [formData, setFormData] = useState<ApplicationFormData>({
    firstName: '',
    lastName: '',
    email: '',
    phone: '',
    position: '',
    experience: '',
    education: '',
    cover_letter: '',
  });

  const [errors, setErrors] = useState<Record<string, string>>({});
  const [submitted, setSubmitted] = useState(false);
  const [loading, setLoading] = useState(false);

  const handleChange = (
    e: React.ChangeEvent<
      HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement
    >
  ) => {
    const { name, value } = e.target;
    setFormData(prev => ({ ...prev, [name]: value }));
    if (errors[name]) {
      setErrors(prev => ({ ...prev, [name]: '' }));
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    const validationErrors = validateApplicationForm(formData);

    if (validationErrors.length > 0) {
      const errorMap: Record<string, string> = {};
      validationErrors.forEach(error => {
        errorMap[error.field] = error.message;
      });
      setErrors(errorMap);
      return;
    }

    setLoading(true);
    try {
      // Submit to API (endpoint would be configured)
      await new Promise(resolve => setTimeout(resolve, 1000)); // Simulate API call
      setSubmitted(true);
      setFormData({
        firstName: '',
        lastName: '',
        email: '',
        phone: '',
        position: '',
        experience: '',
        education: '',
        cover_letter: '',
      });
    } catch (err) {
      setErrors({
        submit: err instanceof Error ? err.message : 'Failed to submit application',
      });
    } finally {
      setLoading(false);
    }
  };

  if (submitted) {
    return (
      <div className="card">
        <div className="alert alert-success">
          <h2>Application Submitted Successfully!</h2>
          <p>
            Thank you for your interest in joining HealthCore. We'll review your
            application and contact you soon.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="card">
      <h2>Application Form</h2>
      {errors.submit && (
        <div className="alert alert-error">{errors.submit}</div>
      )}

      <form onSubmit={handleSubmit} className="form">
        <div className="form-row">
          <div className="form-group">
            <label htmlFor="firstName">First Name *</label>
            <input
              id="firstName"
              type="text"
              name="firstName"
              value={formData.firstName}
              onChange={handleChange}
              className={`form-input ${errors.firstName ? 'form-input-error' : ''}`}
              placeholder="John"
            />
            {errors.firstName && (
              <span className="form-error">{errors.firstName}</span>
            )}
          </div>

          <div className="form-group">
            <label htmlFor="lastName">Last Name *</label>
            <input
              id="lastName"
              type="text"
              name="lastName"
              value={formData.lastName}
              onChange={handleChange}
              className={`form-input ${errors.lastName ? 'form-input-error' : ''}`}
              placeholder="Doe"
            />
            {errors.lastName && (
              <span className="form-error">{errors.lastName}</span>
            )}
          </div>
        </div>

        <div className="form-row">
          <div className="form-group">
            <label htmlFor="email">Email *</label>
            <input
              id="email"
              type="email"
              name="email"
              value={formData.email}
              onChange={handleChange}
              className={`form-input ${errors.email ? 'form-input-error' : ''}`}
              placeholder="john@example.com"
            />
            {errors.email && (
              <span className="form-error">{errors.email}</span>
            )}
          </div>

          <div className="form-group">
            <label htmlFor="phone">Phone *</label>
            <input
              id="phone"
              type="tel"
              name="phone"
              value={formData.phone}
              onChange={handleChange}
              className={`form-input ${errors.phone ? 'form-input-error' : ''}`}
              placeholder="(555) 123-4567"
            />
            {errors.phone && (
              <span className="form-error">{errors.phone}</span>
            )}
          </div>
        </div>

        <div className="form-group">
          <label htmlFor="position">Position Applied For *</label>
          <select
            id="position"
            name="position"
            value={formData.position}
            onChange={handleChange}
            className={`form-input ${errors.position ? 'form-input-error' : ''}`}
          >
            <option value="">Select a position</option>
            <option value="nurse">Registered Nurse</option>
            <option value="physician">Physician</option>
            <option value="therapist">Physical Therapist</option>
            <option value="administrator">Administrator</option>
            <option value="it">IT Specialist</option>
            <option value="other">Other</option>
          </select>
          {errors.position && (
            <span className="form-error">{errors.position}</span>
          )}
        </div>

        <div className="form-row">
          <div className="form-group">
            <label htmlFor="experience">Years of Experience *</label>
            <select
              id="experience"
              name="experience"
              value={formData.experience}
              onChange={handleChange}
              className={`form-input ${errors.experience ? 'form-input-error' : ''}`}
            >
              <option value="">Select experience level</option>
              <option value="0-2">0-2 years</option>
              <option value="2-5">2-5 years</option>
              <option value="5-10">5-10 years</option>
              <option value="10+">10+ years</option>
            </select>
            {errors.experience && (
              <span className="form-error">{errors.experience}</span>
            )}
          </div>

          <div className="form-group">
            <label htmlFor="education">Education Level *</label>
            <select
              id="education"
              name="education"
              value={formData.education}
              onChange={handleChange}
              className={`form-input ${errors.education ? 'form-input-error' : ''}`}
            >
              <option value="">Select education level</option>
              <option value="highschool">High School</option>
              <option value="associate">Associate's Degree</option>
              <option value="bachelor">Bachelor's Degree</option>
              <option value="master">Master's Degree</option>
              <option value="doctoral">Doctoral Degree</option>
            </select>
            {errors.education && (
              <span className="form-error">{errors.education}</span>
            )}
          </div>
        </div>

        <div className="form-group">
          <label htmlFor="cover_letter">Cover Letter *</label>
          <textarea
            id="cover_letter"
            name="cover_letter"
            value={formData.cover_letter}
            onChange={handleChange}
            className={`form-input ${errors.cover_letter ? 'form-input-error' : ''}`}
            placeholder="Tell us why you'd be a great fit for HealthCore..."
            rows={6}
          />
          {errors.cover_letter && (
            <span className="form-error">{errors.cover_letter}</span>
          )}
        </div>

        <div className="form-actions">
          <button
            type="submit"
            disabled={loading}
            className="button button-primary"
          >
            {loading ? 'Submitting...' : 'Submit Application'}
          </button>
        </div>
      </form>
    </div>
  );
}
