export const STATUS_LABELS = {
  received: 'Received',
  in_progress: 'In progress',
  selected: 'Selected',
  discarded: 'Discarded',
};

export const STAGE_LABELS = {
  pending: 'Pending review',
  review: 'Under review',
  personal_interview: 'Personal interview',
  technical_interview: 'Technical interview',
  offer_presented: 'Offer presented',
};

export function getStatusLabel(status) {
  return STATUS_LABELS[status] || status;
}

export function getStageLabel(stage) {
  return STAGE_LABELS[stage] || stage;
}

export function formatDate(dateString) {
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

export function formatDateTime(dateString) {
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
