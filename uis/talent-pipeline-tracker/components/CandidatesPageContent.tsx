'use client';

import { useState, useEffect } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import { CandidateStatus, CandidateStage, Candidate } from '@/types/candidate';
import { apiService } from '@/services/api';
import { CandidateFilters } from '@/components/CandidateFilters';
import { CandidateList } from '@/components/CandidateList';
import { LoadingState, ErrorState, EmptyState } from '@/components/StateMessages';

export function CandidatesPageContent() {
  const router = useRouter();
  const searchParams = useSearchParams();

  const [candidates, setCandidates] = useState<Candidate[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchCandidates = async () => {
      try {
        setLoading(true);
        setError(null);

        const search = searchParams.get('search') || undefined;
        const status = searchParams.get('status') as CandidateStatus | undefined;
        const stage = searchParams.get('stage') as CandidateStage | undefined;

        const data = await apiService.getCandidates({ search, status, stage });
        setCandidates(data || []);
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed to load candidates');
      } finally {
        setLoading(false);
      }
    };

    fetchCandidates();
  }, [searchParams]);

  const handleFiltersChange = (search: string, status?: CandidateStatus, stage?: CandidateStage) => {
    const params = new URLSearchParams();
    if (search) params.append('search', search);
    if (status) params.append('status', status);
    if (stage) params.append('stage', stage);

    router.push(`/?${params.toString()}`);
  };

  const handleNewCandidate = () => {
    router.push('/candidates/new');
  };

  const handleRetry = () => {
    window.location.reload();
  };

  return (
    <>
      <CandidateFilters onFiltersChange={handleFiltersChange} onNewCandidate={handleNewCandidate} />

      {loading && <LoadingState message="Loading candidates..." />}
      {error && <ErrorState message={error} onRetry={handleRetry} />}
      {!loading && !error && candidates.length === 0 && (
        <EmptyState
          title="No candidates found"
          message="Try adjusting your search or filters."
          action={{ label: '+ New Candidate', onClick: handleNewCandidate }}
        />
      )}
      {!loading && !error && candidates.length > 0 && <CandidateList candidates={candidates} />}
    </>
  );
}
