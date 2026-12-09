import '../../../styles/globals.css';

export const metadata = {
  title: 'HealthCore Backoffice',
  description: 'Supplier directory and management dashboard',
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
