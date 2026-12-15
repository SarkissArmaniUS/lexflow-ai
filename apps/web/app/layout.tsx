import type { Metadata } from "next";
import Link from "next/link";
import "./globals.css";
import IntroModal from "../components/IntroModal";

export const metadata: Metadata = {
  title: "LexFlow AI",
  description: "Agent system for law firm documents",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body>
      <IntroModal />
      <nav>
          <Link href="/">Home</Link>
          <Link href="/documents">Documents</Link>
          <Link href="/requests">Requests</Link>
          <Link href="/reviews">Reviews</Link>
          <Link href="/audit">Audit log</Link>
        </nav>
        <main>{children}</main>
      </body>
    </html>
  );
}
