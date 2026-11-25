import type { Metadata } from "next";
import type { ReactNode } from "react";
import "./globals.css";

export const metadata: Metadata = {
  title: "ITO Intelligence Cloud",
  description: "Gestión integral de obras, inspección técnica y Project Controls",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="es-CL">
      <body className="min-h-screen font-sans antialiased">{children}</body>
    </html>
  );
}
