import type { NextConfig } from "next";

const api = process.env.BACKEND_URL ?? "http://127.0.0.1:8000";

const config: NextConfig = {
  // A API é servida pelo mesmo endereço do site, então o cookie de sessão não precisa de CORS.
  async rewrites() {
    return [{ source: "/api/:caminho*", destination: `${api}/api/:caminho*` }];
  },
  async headers() {
    return [
      {
        source: "/:caminho*",
        headers: [
          { key: "X-Frame-Options", value: "DENY" },
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
        ],
      },
    ];
  },
};

export default config;
