'use client';

import { useState } from 'react';
import { CandidateStatus, CandidateStage, Candidate } from '@/types/candidate';
import { apiService } from '@/services/api';
import { STATUS_LABELS, STAGE_LABELS } from '@/services/utils';
import { SuccessMessage, ErrorState } from '@/components/StateMessages';

interface StatusControlProps {
  candidate: Candidate;
  onUpdate: (updated: Candidate) => void;
}

export function StatusControl({ candidate, onUpdate }: StatusControlProps) {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);
  const [currentStatus, setCurrentStatus] = useState<CandidateStatus>(candidate.status);

  const handleStatusChange = async (e: React.ChangeEvent<HTMLSelectElement>) => {
    const newStatus = e.target.value as CandidateStatus;

    try {
      setLoading(true);
      setError(null);
      const updated = await apiService.patchCandidate(candidate.id, { status: newStatus });
      setCurrentStatus(newStatus);
      setSuccess(true);
      onUpdate(updated);
      setTimeout(() => setSuccess(false), 3000);
    } catch (err) {
      setCurrentStatus(candidate.status);
      setError(err instanceof Error ? err.message : 'Failed to update status');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="form-group">
      <label htmlFor="status">Status</label>
      {success && <SuccessMessage message="Status updated successfully!" />}
      {error && <ErrorState message={error} />}
      <select
        id="status"
        value={currentStatus}
        onChange={handleStatusChange}
        disabled={loading}
        style={{ marginTop: '10px' }}
      >
        {Object.entries(STATUS_LABELS).map(([key, label]) => (
          <option key={key} value={key}>
            {label}
          </option>
        ))}
      </select>
    </div>
  );
}

interface StageControlProps {
  candidate: Candidate;
  onUpdate: (updated: Candidate) => void;
}

export function StageControl({ candidate, onUpdate }: StageControlProps) {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);
  const [currentStage, setCurrentStage] = useState<CandidateStage>(candidate.stage);

  const handleStageChange = async (e: React.ChangeEvent<HTMLSelectElement>) => {
    const newStage = e.target.value as CandidateStage;

    try {
      setLoading(true);
      setError(null);
      const updated = await apiService.patchCandidate(candidate.id, { stage: newStage });
      setCurrentStage(newStage);
      setSuccess(true);
      onUpdate(updated);
      setTimeout(() => setSuccess(false), 3000);
    } catch (err) {
      setCurrentStage(candidate.stage);
      setError(err instanceof Error ? err.message : 'Failed to update stage');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="form-group">
      <label htmlFor="stage">Recruitment Stage</label>
      {success && <SuccessMessage message="Stage updated successfully!" />}
      {error && <ErrorState message={error} />}
      <select
        id="stage"
        value={currentStage}
        onChange={handleStageChange}
        disabled={loading}
        style={{ marginTop: '10px' }}
      >
        {Object.entries(STAGE_LABELS).map(([key, label]) => (
          <option key={key} value={key}>
            {label}
          </option>
        ))}
      </select>
    </div>
  );
}
