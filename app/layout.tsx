import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Zazouim / Academic Workspace",
  description: "Ruang kerja penelitian dan dokumen akademik.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="id">
      <body>{children}</body>
    </html>
  );
}
