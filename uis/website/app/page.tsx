export default function Home() {
  return (
    <main>
      <header className="layout-header">
        <div className="container">
          <h1>Welcome to HealthCore</h1>
          <p className="lead">Leading Healthcare Innovation & Excellence</p>
        </div>
      </header>

      <section className="container">
        <div className="card">
          <h2>Join Our Team</h2>
          <p>
            HealthCore is a dynamic healthcare organization committed to delivering
            exceptional patient care and supporting our talented team members.
          </p>
          <p>
            We're looking for passionate healthcare professionals to join our growing team
            across multiple departments and locations.
          </p>
          <a href="/apply" className="button button-primary">
            Start Your Application
          </a>
        </div>
      </section>

      <section className="container">
        <div className="grid grid-cols-3">
          <div className="card">
            <h3>12 Clinics</h3>
            <p>Serving patients across multiple locations</p>
          </div>
          <div className="card">
            <h3>600+ Weekly Visits</h3>
            <p>Thousands of patients trust our care</p>
          </div>
          <div className="card">
            <h3>Expert Team</h3>
            <p>Dedicated healthcare professionals</p>
          </div>
        </div>
      </section>
    </main>
  );
}
