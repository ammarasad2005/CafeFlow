import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  output: "standalone",
  // Bundle the seeded SQLite board file with the /api/board function so the
  // relational mock-data layer keeps working on hosts that trace files into
  // the serverless bundle (e.g. Vercel). If it is still unreachable there,
  // /api/board falls back to the in-memory sample board.
  outputFileTracingIncludes: {
    "/api/board": ["./db/custom.db"],
  },
  /* config options here */
  typescript: {
    ignoreBuildErrors: true,
  },
  reactStrictMode: false,
};

export default nextConfig;
