'use client';

import { useState, useEffect } from 'react';
import type { Supplier, SupplierForm } from '@/types/supplier';
import { supplierAPI } from '@/services/api';
import { SupplierList } from './SupplierList';
import { SupplierForm as SupplierFormComponent } from './SupplierForm';

export function SupplierDirectory() {
  const [suppliers, setSuppliers] = useState<Supplier[]>([]);
  const [showForm, setShowForm] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    loadSuppliers();
  }, []);

  const loadSuppliers = async () => {
    try {
      setLoading(true);
      setError(null);
      const data = await supplierAPI.getAll();
      setSuppliers(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load suppliers');
    } finally {
      setLoading(false);
    }
  };

  const handleCreate = async (formData: SupplierForm) => {
    try {
      const newSupplier = await supplierAPI.create(formData);
      setSuppliers([...suppliers, newSupplier]);
      setShowForm(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create supplier');
    }
  };

  const handleDelete = async (id: string) => {
    try {
      await supplierAPI.delete(id);
      setSuppliers(suppliers.filter(s => s.id !== id));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to delete supplier');
    }
  };

  if (loading) return <div className="container"><p>Loading suppliers...</p></div>;

  return (
    <div className="container">
      {error && <div className="alert alert-error">{error}</div>}
      
      <div className="layout-actions">
        <button
          className="button button-primary"
          onClick={() => setShowForm(!showForm)}
        >
          {showForm ? 'Cancel' : 'Add Supplier'}
        </button>
      </div>

      {showForm && (
        <SupplierFormComponent onSubmit={handleCreate} />
      )}

      <SupplierList suppliers={suppliers} onDelete={handleDelete} />
    </div>
  );
}
