import {
  Candidate,
  CandidateFilters,
  CreateCandidatePayload,
  UpdateCandidatePayload,
  PatchCandidatePayload,
  CandidateNote,
  CreateNotePayload,
} from '@/types/candidate';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL || 'https://playground.4geeks.com/tracker/api/v1';

class ApiError extends Error {
  constructor(message: string, public statusCode?: number, public data?: unknown) {
    super(message);
    this.name = 'ApiError';
  }
}

async function handleResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new ApiError(
      errorData.message || `API error: ${response.statusText}`,
      response.status,
      errorData
    );
  }

  if (response.status === 204) {
    return undefined as T;
  }

  try {
    return await response.json() as T;
  } catch {
    throw new ApiError('Failed to parse response');
  }
}

export const apiService = {
  async getCandidates(filters?: CandidateFilters): Promise<Candidate[]> {
    const params = new URLSearchParams();
    if (filters?.status) params.append('status', filters.status);
    if (filters?.stage) params.append('stage', filters.stage);
    if (filters?.search) params.append('search', filters.search);
    if (filters?.page) params.append('page', String(filters.page));
    if (filters?.limit) params.append('limit', String(filters.limit));

    const response = await fetch(`${API_BASE_URL}/records?${params.toString()}`);
    return handleResponse<Candidate[]>(response);
  },

  async getCandidateById(id: string): Promise<Candidate> {
    const response = await fetch(`${API_BASE_URL}/records/${id}`);
    return handleResponse<Candidate>(response);
  },

  async createCandidate(data: CreateCandidatePayload): Promise<Candidate> {
    const response = await fetch(`${API_BASE_URL}/records`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    return handleResponse<Candidate>(response);
  },

  async updateCandidate(id: string, data: UpdateCandidatePayload): Promise<Candidate> {
    const response = await fetch(`${API_BASE_URL}/records/${id}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    return handleResponse<Candidate>(response);
  },

  async patchCandidate(id: string, data: PatchCandidatePayload): Promise<Candidate> {
    const response = await fetch(`${API_BASE_URL}/records/${id}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    return handleResponse<Candidate>(response);
  },

  async getCandidateNotes(id: string): Promise<CandidateNote[]> {
    const response = await fetch(`${API_BASE_URL}/records/${id}/notes`);
    return handleResponse<CandidateNote[]>(response);
  },

  async createCandidateNote(id: string, data: CreateNotePayload): Promise<CandidateNote> {
    const response = await fetch(`${API_BASE_URL}/records/${id}/notes`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    return handleResponse<CandidateNote>(response);
  },

  async deleteCandidateNote(id: string, noteId: string): Promise<void> {
    const response = await fetch(`${API_BASE_URL}/records/${id}/notes/${noteId}`, {
      method: 'DELETE',
    });
    return handleResponse<void>(response);
  },
};

export { ApiError };
