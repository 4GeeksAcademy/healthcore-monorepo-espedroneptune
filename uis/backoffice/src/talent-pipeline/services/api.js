const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'https://playground.4geeks.com/tracker/api/v1';
import { ApiError, apiRequest } from '../../auth/api.js';

function requireRecord(value) {
  if (!value || typeof value !== 'object' || Array.isArray(value)) {
    throw new ApiError('The service returned an unexpected response. Please try again.', 0, null);
  }
  return value;
}

function requireList(value, key) {
  const list = Array.isArray(value) ? value : value && !Array.isArray(value) ? value[key] : null;
  if (!Array.isArray(list) || list.some((item) => !item || typeof item !== 'object' || Array.isArray(item))) {
    throw new ApiError('The service returned an unexpected response. Please try again.', 0, null);
  }
  return list;
}

export const apiService = {
  async getCandidates(filters) {
    const params = new URLSearchParams();
    if (filters?.status) params.append('status', filters.status);
    if (filters?.stage) params.append('stage', filters.stage);
    if (filters?.search) params.append('search', filters.search);
    if (filters?.page) params.append('page', String(filters.page));
    if (filters?.limit) params.append('limit', String(filters.limit));

    const response = await apiRequest(`/records?${params.toString()}`, { baseURL: API_BASE_URL, authenticated: false });
    return requireList(response, 'records');
  },

  async getCandidateById(id) {
    return requireRecord(await apiRequest(`/records/${encodeURIComponent(id)}`, { baseURL: API_BASE_URL, authenticated: false }));
  },

  async createCandidate(data) {
    return requireRecord(await apiRequest('/records', {
      baseURL: API_BASE_URL,
      authenticated: false,
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    }));
  },

  async updateCandidate(id, data) {
    return requireRecord(await apiRequest(`/records/${encodeURIComponent(id)}`, {
      baseURL: API_BASE_URL,
      authenticated: false,
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    }));
  },

  async patchCandidate(id, data) {
    return requireRecord(await apiRequest(`/records/${encodeURIComponent(id)}`, {
      baseURL: API_BASE_URL,
      authenticated: false,
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    }));
  },

  async getCandidateNotes(id) {
    const response = await apiRequest(`/records/${encodeURIComponent(id)}/notes`, { baseURL: API_BASE_URL, authenticated: false });
    return requireList(response, 'notes');
  },

  async createCandidateNote(id, data) {
    return requireRecord(await apiRequest(`/records/${encodeURIComponent(id)}/notes`, {
      baseURL: API_BASE_URL,
      authenticated: false,
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    }));
  },

  async deleteCandidateNote(id, noteId) {
    return apiRequest(`/records/${encodeURIComponent(id)}/notes/${encodeURIComponent(noteId)}`, {
      baseURL: API_BASE_URL,
      authenticated: false,
      method: 'DELETE',
    });
  },
};

export { ApiError };
