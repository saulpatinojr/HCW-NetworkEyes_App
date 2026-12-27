import type { Metadata } from "next";
import localFont from "next/font/local";
import { connection } from "next/server";
import "./globals.css";

// Aeonik brand typeface. Only the Regular weight is licensed/available;
// heavier weights render via browser synthetic bolding.
const aeonik = localFont({
  src: "./fonts/Aeonik-Regular.ttf",
  weight: "400",
  variable: "--font-sans",
  display: "swap",
  fallback: ["ui-sans-serif", "system-ui", "-apple-system", "sans-serif"],
});

export const metadata: Metadata = {
  title: "NetworkEyes",
  description:
    "NetworkEyes: multi-user cloud network assessment, analysis, and delivery",
};

export default async function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  // Every page renders per request. middleware.ts sends a Content-Security-Policy with a new nonce each time, and Next.js
  // can only put that nonce on its scripts while it renders; a page prerendered at build time has none, so the browser
  // refuses its inline scripts and the page never becomes interactive. scripts/check-prerendered-pages.mjs fails the image build if a page is static again.
  await connection();

  return (
    <html lang="en" className={aeonik.variable}>
      <head>
        <meta name="color-scheme" content="light dark" />
      </head>
      <body className="min-h-screen antialiased">{children}</body>
    </html>
  );
}
