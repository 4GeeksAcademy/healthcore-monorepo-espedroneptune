import { SupplierDirectory } from '@/components/SupplierDirectory';

export default function Home() {
  return (
    <main className="container">
      <div className="layout-header">
        <h1>Supplier Directory</h1>
      </div>
      <SupplierDirectory />
    </main>
  );
}
