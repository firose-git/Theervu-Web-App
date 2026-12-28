import path from "node:path";
import { fileURLToPath } from "node:url";
import type { NextConfig } from "next";

const currentDir = path.dirname(fileURLToPath(import.meta.url));
const apiBackendOrigin = (process.env.API_BACKEND_ORIGIN ?? "http://127.0.0.1:8000").replace(
  /\/+$/,
  ""
);

const nextConfig: NextConfig = {
  reactStrictMode: true,
  poweredByHeader: false,
  turbopack: {
    root: currentDir,
  },
  async rewrites() {
    return [
      {
        source: "/api/v1/:path*",
        destination: `${apiBackendOrigin}/api/v1/:path*`,
      },
    ];
  },
};

export default nextConfig;
