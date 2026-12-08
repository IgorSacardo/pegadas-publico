import type { NextConfig } from "next";

// Endereço da API (FastAPI). É lido no BUILD: na Vercel, cadastre TS_URL_API nas
// variáveis de ambiente do projeto ANTES do deploy (tipo https://sua-api.onrender.com).
const urlApi = (process.env.TS_URL_API ?? "http://localhost:8000").replace(/\/$/, "");

const nextConfig: NextConfig = {
  // DESLIGADO de propósito. Com cacheComponents, o Next deixa as telas anteriores montadas e
  // escondidas (React <Activity>) e devolve o estado antigo quando você volta. Aqui cada tela
  // tem que montar do zero e se comportar sempre igual.
  // Atenção: o Next diz que isso vira padrão obrigatório na próxima versão grande (17).
  cacheComponents: false,
  poweredByHeader: false,

  // O navegador fala só com este domínio. Tudo em /api/* é repassado para o FastAPI.
  // Assim o cookie de login é "de primeira parte" (o Safari bloqueia cookie de terceiros)
  // e a API não precisa de CORS.
  async rewrites() {
    return [{ source: "/api/:caminho*", destination: `${urlApi}/api/:caminho*` }];
  },

  async headers() {
    return [
      {
        source: "/:caminho*",
        headers: [
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "X-Frame-Options", value: "DENY" },
          { key: "Referrer-Policy", value: "same-origin" },
          { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=()" },
        ],
      },
    ];
  },

  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
