import type { Metadata, Viewport } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "CafeFlow — decide before the counter",
  description:
    "Campus café decision companion — browse today's board, build your order card, and show it at the counter.",
  applicationName: "CafeFlow",
  manifest: "/manifest.webmanifest",
  appleWebApp: {
    capable: true,
    title: "CafeFlow",
    statusBarStyle: "default",
  },
  formatDetection: {
    telephone: false,
  },
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: "#1F3864",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="antialiased">{children}</body>
    </html>
  );
}
