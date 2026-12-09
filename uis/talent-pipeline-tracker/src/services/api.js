const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'https://playground.4geeks.com/tracker/api/v1';

class ApiError extends Error {
  constructor(message, statusCode, data) { super(message); this.name = 'ApiError'; this.statusCode = statusCode; this.data = data; }
}

async function handleResponse(response) {
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new ApiError(
      errorData.message || `API error: ${response.statusText}`,
      response.status,
      errorData
    );
  }

  if (response.status === 204) {
    return undefined;
  }

  try {
    return await response.json();
  } catch {
    throw new ApiError('Failed to parse response');
  }
}

export const apiService = {
  async getCandidates(filters) {
    const params = new URLSearchParams();
    if (filters?.status) params.append('status', filters.status);
    if (filters?.stage) params.append('stage', filters.stage);
    if (filters?.search) params.append('search', filters.search);
    if (filters?.page) params.append('page', String(filters.page));
    if (filters?.limit) params.append('limit', String(filters.limit));

    const response = await fetch(`${API_BASE_URL}/records?${params.toString()}`);
    return handleResponse(response);
  },

  async getCandidateById(id) {
    const response = await fetch(`${API_BASE_URL}/records/${id}`);
    return handleResponse(response);
  },

  async createCandidate(data) {
    const response = await fetch(`${API_BASE_URL}/records`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    return handleResponse(response);
  },

  async updateCandidate(id, data) {
    const response = await fetch(`${API_BASE_URL}/records/${id}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    return handleResponse(response);
  },

  async patchCandidate(id, data) {
    const response = await fetch(`${API_BASE_URL}/records/${id}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    return handleResponse(response);
  },

  async getCandidateNotes(id) {
    const response = await fetch(`${API_BASE_URL}/records/${id}/notes`);
    return handleResponse(response);
  },

  async createCandidateNote(id, data) {
    const response = await fetch(`${API_BASE_URL}/records/${id}/notes`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    return handleResponse(response);
  },

  async deleteCandidateNote(id, noteId) {
    const response = await fetch(`${API_BASE_URL}/records/${id}/notes/${noteId}`, {
      method: 'DELETE',
    });
    return handleResponse(response);
  },
};

export { ApiError };
