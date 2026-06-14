import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Claude Optimizer",
  description: "Claude Code için token tasarruf aracı",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="tr">
      <body className="bg-gray-950 text-gray-100 min-h-screen">{children}</body>
    </html>
  );
}
