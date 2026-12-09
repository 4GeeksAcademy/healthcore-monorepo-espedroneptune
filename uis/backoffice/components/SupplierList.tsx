'use client';

import type { Supplier } from '@/types/supplier';

interface SupplierListProps {
  suppliers: Supplier[];
  onDelete: (id: string) => void;
}

export function SupplierList({ suppliers, onDelete }: SupplierListProps) {
  if (suppliers.length === 0) {
    return <p className="text-center">No suppliers found.</p>;
  }

  return (
    <div className="card">
      <table className="table">
        <thead>
          <tr>
            <th>Name</th>
            <th>Category</th>
            <th>Contact</th>
            <th>Email</th>
            <th>Phone</th>
            <th>Status</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {suppliers.map((supplier) => (
            <tr key={supplier.id}>
              <td>{supplier.name}</td>
              <td>{supplier.category}</td>
              <td>{supplier.contact}</td>
              <td>{supplier.email}</td>
              <td>{supplier.phone}</td>
              <td>
                <span className={`badge badge-${supplier.status}`}>
                  {supplier.status}
                </span>
              </td>
              <td>
                <button
                  className="button button-sm button-danger"
                  onClick={() => onDelete(supplier.id)}
                >
                  Delete
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
