import { CandidateStatus, CandidateStage, StatusLabelMap, StageLabelMap } from '@/types/candidate';

export const STATUS_LABELS: StatusLabelMap = {
  received: 'Received',
  in_progress: 'In progress',
  selected: 'Selected',
  discarded: 'Discarded',
};

export const STAGE_LABELS: StageLabelMap = {
  pending: 'Pending review',
  review: 'Under review',
  personal_interview: 'Personal interview',
  technical_interview: 'Technical interview',
  offer_presented: 'Offer presented',
};

export function getStatusLabel(status: CandidateStatus): string {
  return STATUS_LABELS[status as keyof typeof STATUS_LABELS] || status;
}

export function getStageLabel(stage: CandidateStage): string {
  return STAGE_LABELS[stage as keyof typeof STAGE_LABELS] || stage;
}

export function formatDate(dateString: string): string {
  try {
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'long',
      day: 'numeric',
    });
  } catch {
    return dateString;
  }
}

export function formatDateTime(dateString: string): string {
  try {
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'long',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  } catch {
    return dateString;
  }
}
