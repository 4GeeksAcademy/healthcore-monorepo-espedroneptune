const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'https://playground.4geeks.com/tracker/api/v1';
import { ApiError, apiRequest } from '../../auth/api.js';

export const apiService = {
  async getCandidates(filters) {
    const params = new URLSearchParams();
    if (filters?.status) params.append('status', filters.status);
    if (filters?.stage) params.append('stage', filters.stage);
    if (filters?.search) params.append('search', filters.search);
    if (filters?.page) params.append('page', String(filters.page));
    if (filters?.limit) params.append('limit', String(filters.limit));

    return apiRequest(`/records?${params.toString()}`, { baseURL: API_BASE_URL, authenticated: false });
  },

  async getCandidateById(id) {
    return apiRequest(`/records/${id}`, { baseURL: API_BASE_URL, authenticated: false });
  },

  async createCandidate(data) {
    return apiRequest('/records', {
      baseURL: API_BASE_URL,
      authenticated: false,
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
  },

  async updateCandidate(id, data) {
    return apiRequest(`/records/${id}`, {
      baseURL: API_BASE_URL,
      authenticated: false,
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
  },

  async patchCandidate(id, data) {
    return apiRequest(`/records/${id}`, {
      baseURL: API_BASE_URL,
      authenticated: false,
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
  },

  async getCandidateNotes(id) {
    return apiRequest(`/records/${id}/notes`, { baseURL: API_BASE_URL, authenticated: false });
  },

  async createCandidateNote(id, data) {
    return apiRequest(`/records/${id}/notes`, {
      baseURL: API_BASE_URL,
      authenticated: false,
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
  },

  async deleteCandidateNote(id, noteId) {
    return apiRequest(`/records/${id}/notes/${noteId}`, {
      baseURL: API_BASE_URL,
      authenticated: false,
      method: 'DELETE',
    });
  },
};

export { ApiError };
