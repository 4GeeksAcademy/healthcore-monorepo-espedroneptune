import type { Supplier, SupplierForm } from '@/types/supplier';

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:3001';

export const supplierAPI = {
  async getAll(): Promise<Supplier[]> {
    const response = await fetch(`${API_BASE}/suppliers`);
    if (!response.ok) throw new Error('Failed to fetch suppliers');
    return response.json();
  },

  async getById(id: string): Promise<Supplier> {
    const response = await fetch(`${API_BASE}/suppliers/${id}`);
    if (!response.ok) throw new Error('Failed to fetch supplier');
    return response.json();
  },

  async create(data: SupplierForm): Promise<Supplier> {
    const response = await fetch(`${API_BASE}/suppliers`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    if (!response.ok) throw new Error('Failed to create supplier');
    return response.json();
  },

  async update(id: string, data: Partial<SupplierForm>): Promise<Supplier> {
    const response = await fetch(`${API_BASE}/suppliers/${id}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    if (!response.ok) throw new Error('Failed to update supplier');
    return response.json();
  },

  async delete(id: string): Promise<void> {
    const response = await fetch(`${API_BASE}/suppliers/${id}`, {
      method: 'DELETE',
    });
    if (!response.ok) throw new Error('Failed to delete supplier');
  },
};
