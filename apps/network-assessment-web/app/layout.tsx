import type { Metadata } from "next";
import { connection } from "next/server";
import "./globals.css";

export const metadata: Metadata = {
  title: "NetworkEyes",
  description:
    "NetworkEyes: multi-user cloud network assessment, analysis, and delivery",
  icons: { icon: "/logo.svg" },
};

export default async function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  // Every page renders per request. middleware.ts sends a Content-Security-Policy with a new nonce each time, and Next.js
  // can only put that nonce on its scripts while it renders; a page prerendered at build time has none, so the browser
  // refuses its inline scripts and the page never becomes interactive. scripts/check-prerendered-pages.mjs fails the image build if a page is static again.
  await connection();

  return (
    <html lang="en" data-app="networkeyes">
      <head>
        <meta name="color-scheme" content="light dark" />
      </head>
      <body className="min-h-screen antialiased">{children}</body>
    </html>
  );
}
