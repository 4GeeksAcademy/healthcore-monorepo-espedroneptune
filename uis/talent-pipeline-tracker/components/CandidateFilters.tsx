'use client';

import { useState } from 'react';
import { CandidateStatus, CandidateStage } from '@/types/candidate';
import { STATUS_LABELS, STAGE_LABELS } from '@/services/utils';

interface CandidateFiltersProps {
  onFiltersChange: (search: string, status?: CandidateStatus, stage?: CandidateStage) => void;
  onNewCandidate: () => void;
}

export function CandidateFilters({ onFiltersChange, onNewCandidate }: CandidateFiltersProps) {
  const [search, setSearch] = useState('');
  const [status, setStatus] = useState<CandidateStatus | ''>('');
  const [stage, setStage] = useState<CandidateStage | ''>('');

  const handleSearchChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const value = e.target.value;
    setSearch(value);
    onFiltersChange(value, status || undefined, stage || undefined);
  };

  const handleStatusChange = (e: React.ChangeEvent<HTMLSelectElement>) => {
    const value = e.target.value as CandidateStatus | '';
    setStatus(value);
    onFiltersChange(search, value || undefined, stage || undefined);
  };

  const handleStageChange = (e: React.ChangeEvent<HTMLSelectElement>) => {
    const value = e.target.value as CandidateStage | '';
    setStage(value);
    onFiltersChange(search, status || undefined, value || undefined);
  };

  const handleClearFilters = () => {
    setSearch('');
    setStatus('');
    setStage('');
    onFiltersChange('');
  };

  return (
    <div className="mb-20">
      <div className="flex-between" style={{ marginBottom: '15px' }}>
        <h2>Candidates</h2>
        <button className="btn-primary" onClick={onNewCandidate}>
          + New Candidate
        </button>
      </div>

      <div
        className="grid"
        style={{
          gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))',
          marginBottom: '15px',
        }}
      >
        <input
          type="text"
          placeholder="Search by name or email..."
          value={search}
          onChange={handleSearchChange}
        />

        <select value={status} onChange={handleStatusChange}>
          <option value="">All Statuses</option>
          {Object.entries(STATUS_LABELS).map(([key, label]) => (
            <option key={key} value={key}>
              {label}
            </option>
          ))}
        </select>

        <select value={stage} onChange={handleStageChange}>
          <option value="">All Stages</option>
          {Object.entries(STAGE_LABELS).map(([key, label]) => (
            <option key={key} value={key}>
              {label}
            </option>
          ))}
        </select>

        {(search || status || stage) && (
          <button className="btn-secondary" onClick={handleClearFilters}>
            Clear Filters
          </button>
        )}
      </div>
    </div>
  );
}
