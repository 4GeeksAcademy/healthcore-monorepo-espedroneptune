'use client';

import { Suspense } from 'react';
import { CandidatesPageContent } from '@/components/CandidatesPageContent';
import { LoadingState } from '@/components/StateMessages';

export default function CandidatesPage() {
  return (
    <Suspense fallback={<LoadingState message="Loading..." />}>
      <CandidatesPageContent />
    </Suspense>
  );
}
