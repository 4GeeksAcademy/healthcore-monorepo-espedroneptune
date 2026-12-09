'use client';

import Link from 'next/link';
import { Candidate } from '@/types/candidate';
import { getStatusLabel, getStageLabel } from '@/services/utils';

interface CandidateListProps {
  candidates: Candidate[];
}

export function CandidateList({ candidates }: CandidateListProps) {
  if (candidates.length === 0) {
    return <p className="text-center text-muted">No candidates found.</p>;
  }

  return (
    <table>
      <thead>
        <tr>
          <th>Name</th>
          <th>Email</th>
          <th>Position</th>
          <th>Status</th>
          <th>Stage</th>
          <th>Action</th>
        </tr>
      </thead>
      <tbody>
        {candidates.map((candidate) => (
          <tr key={candidate.id}>
            <td>
              <strong>{candidate.full_name}</strong>
            </td>
            <td>{candidate.email}</td>
            <td>{candidate.position}</td>
            <td>
              <span className={`badge badge-${candidate.status}`}>
                {getStatusLabel(candidate.status)}
              </span>
            </td>
            <td>
              <span className={`badge badge-${candidate.stage}`}>
                {getStageLabel(candidate.stage)}
              </span>
            </td>
            <td>
              <Link href={`/candidates/${candidate.id}`}>
                <button className="btn-secondary">View Details</button>
              </Link>
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
