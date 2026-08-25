import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "ECDAT - Enterprise Cryptographic Discovery & Analysis Tool",
  description: "Assess PQC cryptographic risks across your organization.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="bg-slate-50 text-slate-900 min-h-screen">
        {children}
      </body>
    </html>
  );
}
