import type { Metadata } from "next";
import { GeistSans } from "geist/font/sans";
import { GeistMono } from "geist/font/mono";
import "./globals.css";

export const metadata: Metadata = {
  title: "SPR Infra Homes — Real Estate Operations & Sales ERP",
  description:
    "End-to-end construction control, anti-pilferage inventory, live unit matrix, and automated buyer documentation for SPR Infra Homes, Ghaziabad.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html
      lang="en"
      className={`${GeistSans.variable} ${GeistMono.variable}`}
      data-spr-theme="spr-website"
    >
      <body className="min-h-screen bg-spr-page text-spr-text-primary antialiased">
        {children}
      </body>
    </html>
  );
}
