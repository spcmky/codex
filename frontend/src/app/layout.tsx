import type { Metadata } from "next";
import ConfigProvider from "@/components/ConfigProvider";
import "./globals.css";

export const metadata: Metadata = {
  title: "Codex",
  description: "Ask questions about your documents using AI-powered search",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className="min-h-screen">
        <ConfigProvider>{children}</ConfigProvider>
      </body>
    </html>
  );
}
