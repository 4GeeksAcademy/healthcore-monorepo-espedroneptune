import { ApplicationForm } from '@/components/ApplicationForm';

export default function ApplyPage() {
  return (
    <main>
      <header className="layout-header">
        <div className="container">
          <h1>Join Our Team</h1>
          <p className="lead">Apply to become part of HealthCore</p>
        </div>
      </header>

      <section className="container">
        <ApplicationForm />
      </section>
    </main>
  );
}
