'use client';

import { useState, useEffect } from 'react';
import { useRouter, useParams } from 'next/navigation';
import { Candidate } from '@/types/candidate';
import { apiService } from '@/services/api';
import { formatDate } from '@/services/utils';
import { LoadingState, ErrorState } from '@/components/StateMessages';
import { StatusControl, StageControl } from '@/components/StatusStageControl';
import { CandidateNotes } from '@/components/CandidateNotes';
import { CandidateForm } from '@/components/CandidateForm';

export default function CandidateDetailPage() {
  const router = useRouter();
  const params = useParams();
  const candidateId = params.id as string;

  const [candidate, setCandidate] = useState<Candidate | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [isEditing, setIsEditing] = useState(false);

  const isNewCandidate = candidateId === 'new';

  useEffect(() => {
    if (!isNewCandidate) {
      fetchCandidate();
    } else {
      setLoading(false);
    }
  }, [candidateId, isNewCandidate]);

  const fetchCandidate = async () => {
    try {
      setLoading(true);
      setError(null);
      const data = await apiService.getCandidateById(candidateId);
      setCandidate(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load candidate');
    } finally {
      setLoading(false);
    }
  };

  const handleUpdateCandidate = (updated: Candidate) => {
    setCandidate(updated);
  };

  const handleFormSubmit = async (data: any) => {
    try {
      if (isNewCandidate) {
        const created = await apiService.createCandidate(data);
        router.push(`/candidates/${created.id}`);
      } else if (candidate) {
        const updated = await apiService.updateCandidate(candidateId, data);
        setCandidate(updated);
        setIsEditing(false);
      }
    } catch (err) {
      throw err;
    }
  };

  const handleRetry = () => {
    if (!isNewCandidate) {
      fetchCandidate();
    }
  };

  if (loading && !isNewCandidate) {
    return <LoadingState message="Loading candidate details..." />;
  }

  if (error && !isNewCandidate) {
    return <ErrorState message={error} onRetry={handleRetry} />;
  }

  if (isNewCandidate) {
    return (
      <div>
        <button
          className="btn-secondary"
          onClick={() => router.back()}
          style={{ marginBottom: '20px' }}
        >
          ← Back to Candidates
        </button>
        <h1>Register New Candidate</h1>
        <CandidateForm
          onSubmit={handleFormSubmit}
          submitLabel="Register Candidate"
          onSuccess={() => router.push('/')}
        />
      </div>
    );
  }

  if (!candidate) {
    return <ErrorState message="Candidate not found" onRetry={handleRetry} />;
  }

  return (
    <div>
      <button
        className="btn-secondary"
        onClick={() => router.back()}
        style={{ marginBottom: '20px' }}
      >
        ← Back to Candidates
      </button>

      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          marginBottom: '30px',
        }}
      >
        <div>
          <h1>{candidate.full_name}</h1>
          <p style={{ color: '#666', marginTop: '5px' }}>{candidate.position}</p>
        </div>
        {!isEditing && (
          <button className="btn-primary" onClick={() => setIsEditing(true)}>
            Edit Candidate
          </button>
        )}
      </div>

      {isEditing ? (
        <div>
          <h2>Edit Candidate Information</h2>
          <CandidateForm
            initialData={candidate}
            onSubmit={handleFormSubmit}
            submitLabel="Update Candidate"
            onSuccess={() => setIsEditing(false)}
          />
          <button
            className="btn-secondary"
            onClick={() => setIsEditing(false)}
            style={{ marginTop: '20px' }}
          >
            Cancel Editing
          </button>
        </div>
      ) : (
        <>
          <div
            className="grid"
            style={{
              gridTemplateColumns: 'repeat(auto-fit, minmax(250px, 1fr))',
              marginBottom: '30px',
              padding: '20px',
              backgroundColor: '#f9f9f9',
              borderRadius: '6px',
              border: '1px solid #e0e0e0',
            }}
          >
            <div>
              <h3>Contact Information</h3>
              <p>
                <strong>Email:</strong>
                {' '}
                <a href={`mailto:${candidate.email}`}>{candidate.email}</a>
              </p>
              <p>
                <strong>Phone:</strong>
                {' '}
                <a href={`tel:${candidate.phone}`}>{candidate.phone}</a>
              </p>
            </div>

            <div>
              <h3>Professional Information</h3>
              <p>
                <strong>Years of Experience:</strong>
                {' '}
                {candidate.experience_years}
              </p>
              {candidate.linkedin_url && (
                <p>
                  <strong>LinkedIn:</strong>
                  {' '}
                  <a href={candidate.linkedin_url} target="_blank" rel="noopener noreferrer">
                    View Profile →
                  </a>
                </p>
              )}
              {candidate.cv_url && (
                <p>
                  <strong>CV/Resume:</strong>
                  {' '}
                  <a href={candidate.cv_url} target="_blank" rel="noopener noreferrer">
                    Download →
                  </a>
                </p>
              )}
            </div>

            <div>
              <h3>Application Details</h3>
              <p>
                <strong>Applied on:</strong>
                {' '}
                {formatDate(candidate.applied_at)}
              </p>
              <p>
                <strong>Last Updated:</strong>
                {' '}
                {formatDate(candidate.updated_at)}
              </p>
            </div>
          </div>

          <div
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(250px, 1fr))',
              gap: '20px',
              marginBottom: '30px',
            }}
          >
            <StatusControl candidate={candidate} onUpdate={handleUpdateCandidate} />
            <StageControl candidate={candidate} onUpdate={handleUpdateCandidate} />
          </div>

          <CandidateNotes candidateId={candidate.id} candidateName={candidate.full_name} />
        </>
      )}
    </div>
  );
}
