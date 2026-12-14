import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  output: "standalone",
  cacheComponents: true,
  partialPrefetching: true,
  // dev seulement : ouvrir `next dev` depuis le téléphone (ex. DEV_ORIGINS=192.168.0.47), sinon Next bloque ses scripts
  allowedDevOrigins: process.env.DEV_ORIGINS ? process.env.DEV_ORIGINS.split(",") : [],
  experimental: {
    // Sans limite, Next lance un worker par cœur (20 sur le VPS) pour générer les 58 pages : la RAM sature,
    // des pages dépassent 60 s et le build prend plus de 7 min. 2 workers suffisent (6 s en local).
    cpus: Number(process.env.NEXT_BUILD_CPUS) || 2,
  },
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
  async redirects() {
    return [
      // l'ancien site avait le classement (et sa recherche) sur « / »
      { source: "/", has: [{ type: "query", key: "q" }], destination: "/classement", permanent: false },
    ];
  },
};

export default nextConfig;
