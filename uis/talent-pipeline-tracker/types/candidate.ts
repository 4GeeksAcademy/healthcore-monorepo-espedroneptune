export type CandidateStatus = 'received' | 'in_progress' | 'selected' | 'discarded';
export type CandidateStage = 'pending' | 'review' | 'personal_interview' | 'technical_interview' | 'offer_presented';

export interface Candidate {
  id: string;
  full_name: string;
  email: string;
  phone: string;
  position: string;
  linkedin_url: string | null;
  cv_url: string | null;
  status: CandidateStatus;
  stage: CandidateStage;
  experience_years: number;
  notes_count: number;
  applied_at: string;
  updated_at: string;
}

export interface CreateCandidatePayload {
  full_name: string;
  email: string;
  phone: string;
  position: string;
  linkedin_url?: string | null;
  cv_url?: string | null;
  experience_years: number;
}

export interface UpdateCandidatePayload extends CreateCandidatePayload {}

export interface PatchCandidatePayload {
  status?: CandidateStatus | null;
  stage?: CandidateStage | null;
}

export interface CandidateNote {
  id: string;
  content: string;
  created_at?: string;
  updated_at?: string;
}

export interface CreateNotePayload {
  content: string;
}

export interface ApiResponse<T> {
  data?: T;
  error?: string;
  details?: unknown;
}

export interface CandidateFilters {
  status?: CandidateStatus;
  stage?: CandidateStage;
  search?: string;
  page?: number;
  limit?: number;
}

export type StatusLabelMap = {
  [key in CandidateStatus]: string;
};

export type StageLabelMap = {
  [key in CandidateStage]: string;
};
