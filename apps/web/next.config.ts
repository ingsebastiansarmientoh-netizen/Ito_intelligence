import type { NextConfig } from "next";

// La API se expone bajo el mismo origen mediante rewrites: cookies de sesión first-party,
// sin CORS y sin exponer la URL interna del backend al navegador.
const apiInternalUrl = process.env.API_INTERNAL_URL ?? "http://127.0.0.1:8000";
const isDev = process.env.NODE_ENV !== "production";
// El proxy de Next corta los cuerpos en 10 MB por defecto. Se permite el límite de la API más
// un margen, para que sea la API la que rechace con 413 y deje registro en auditoría.
const documentMaxBytes = Number(process.env.ITO_DOCUMENT_MAX_BYTES ?? 50 * 1024 * 1024);

const csp = [
  "default-src 'self'",
  // Next.js requiere 'unsafe-inline' para scripts de hidratación sin nonces; endurecer con
  // nonces por petición queda en backlog (SEC-07). 'unsafe-eval' solo en desarrollo.
  `script-src 'self' 'unsafe-inline'${isDev ? " 'unsafe-eval'" : ""}`,
  "style-src 'self' 'unsafe-inline'",
  "img-src 'self' data: blob:",
  "font-src 'self'",
  "connect-src 'self'",
  "frame-ancestors 'none'",
  "base-uri 'self'",
  "form-action 'self'",
].join("; ");

const nextConfig: NextConfig = {
  output: "standalone",
  poweredByHeader: false,
  experimental: {
    proxyClientMaxBodySize: documentMaxBytes + 1024 * 1024,
  },
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${apiInternalUrl}/api/:path*` }];
  },
  async headers() {
    return [
      {
        source: "/:path*",
        headers: [
          { key: "Content-Security-Policy", value: csp },
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
          { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=()" },
        ],
      },
    ];
  },
};

export default nextConfig;
