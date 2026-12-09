export interface Supplier {
  id: string;
  name: string;
  category: string;
  contact: string;
  email: string;
  phone: string;
  address: string;
  status: 'active' | 'inactive' | 'pending';
  createdAt: string;
  updatedAt: string;
}

export interface SupplierForm {
  name: string;
  category: string;
  contact: string;
  email: string;
  phone: string;
  address: string;
}
