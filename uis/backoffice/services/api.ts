import type { Supplier, SupplierForm } from '@/types/supplier';

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:3001';

async function request(path: string, init?: RequestInit): Promise<Response> {
  try {
    const response = await fetch(`${API_BASE.replace(/\/$/, '')}${path}`, init);
    if (!response.ok) throw new Error('The request could not be completed. Please try again.');
    return response;
  } catch (error) {
    if (error instanceof Error && error.message === 'The request could not be completed. Please try again.') throw error;
    throw new Error('We could not reach the service. Check your connection and try again.');
  }
}

async function jsonResponse<T>(response: Response): Promise<T> {
  try {
    return await response.json() as T;
  } catch {
    throw new Error('The service returned an unexpected response. Please try again.');
  }
}

function isObject(value: unknown): value is Record<string, unknown> {
  return Boolean(value && typeof value === 'object' && !Array.isArray(value));
}

export const supplierAPI = {
  async getAll(): Promise<Supplier[]> {
    const response = await request('/suppliers');
    const data: unknown = await jsonResponse(response);
    if (!Array.isArray(data) || data.some((supplier) => !isObject(supplier))) throw new Error('The service returned unexpected supplier data. Please try again.');
    return data as Supplier[];
  },

  async getById(id: string): Promise<Supplier> {
    const response = await request(`/suppliers/${encodeURIComponent(id)}`);
    const data: unknown = await jsonResponse(response);
    if (!isObject(data)) throw new Error('The service returned unexpected supplier data. Please try again.');
    return data as Supplier;
  },

  async create(payload: SupplierForm): Promise<Supplier> {
    const response = await request('/suppliers', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    const data: unknown = await jsonResponse(response);
    if (!isObject(data)) throw new Error('The service returned unexpected supplier data. Please try again.');
    return data as Supplier;
  },

  async update(id: string, payload: Partial<SupplierForm>): Promise<Supplier> {
    const response = await request(`/suppliers/${encodeURIComponent(id)}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    const data: unknown = await jsonResponse(response);
    if (!isObject(data)) throw new Error('The service returned unexpected supplier data. Please try again.');
    return data as Supplier;
  },

  async delete(id: string): Promise<void> {
    await request(`/suppliers/${encodeURIComponent(id)}`, {
      method: 'DELETE',
    });
    // A successful DELETE may intentionally have no response body.
  },
};
