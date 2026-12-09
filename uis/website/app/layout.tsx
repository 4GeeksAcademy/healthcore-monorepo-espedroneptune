import '../../../styles/globals.css';

export const metadata = {
  title: 'HealthCore - Join Our Team',
  description: 'Apply to join the HealthCore family of innovative healthcare professionals',
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
