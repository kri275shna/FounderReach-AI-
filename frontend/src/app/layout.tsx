import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "FounderReach AI — Indian Startup Discovery & Cold Outreach",
  description:
    "Discover curated Indian startups, understand why founders match your background, draft grounded cold emails, and track outreach.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-slate-50 text-slate-900">{children}</body>
    </html>
  );
}
