import type { Metadata } from 'next';
import '../../../styles/globals.css';

export const metadata: Metadata = {
  title: 'Talent Pipeline Tracker',
  description: 'HealthCore recruitment management application',
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <header>
          <div className="container">
            <h1>HealthCore Talent Pipeline Tracker</h1>
            <p>Executive Assistant Recruitment - Austin HQ</p>
          </div>
        </header>
        <main>
          <div className="container">{children}</div>
        </main>
      </body>
    </html>
  );
}
