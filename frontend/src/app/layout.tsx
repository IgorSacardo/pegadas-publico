import type { Metadata } from "next";
import localFont from "next/font/local";
import type { CSSProperties } from "react";

import { ProvedorSensorial } from "@/sensorial/ProvedorSensorial";
import { PERFIL_PAINEL, resolverTokens, variaveisCss } from "@/sensorial/tokens";

import "./globals.css";

export const metadata: Metadata = {
  // Nome que aparece para quem usa. O nome técnico (pacotes, banco, serviços) continua
  // "trilha-social".
  title: "Pegadas",
  description: "Plataforma de apoio a práticas socioeducacionais, com mediação de profissional.",
  // App de uso privado: não deve aparecer em buscador.
  robots: { index: false, follow: false },
};

// Atkinson Hyperlegible servida pelo próprio frontend (pacote @fontsource, sem serviço externo).
const atkinson = localFont({
  src: [
    {
      path: "../../node_modules/@fontsource/atkinson-hyperlegible/files/atkinson-hyperlegible-latin-400-normal.woff2",
      weight: "400",
      style: "normal",
    },
    {
      path: "../../node_modules/@fontsource/atkinson-hyperlegible/files/atkinson-hyperlegible-latin-700-normal.woff2",
      weight: "700",
      style: "normal",
    },
  ],
  variable: "--fonte-atkinson",
  display: "swap",
});

// Os tokens do painel já vêm no HTML do servidor, então a tela abre com as cores certas.
const VARIAVEIS_PAINEL = variaveisCss(resolverTokens(PERFIL_PAINEL)) as CSSProperties;

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="pt-BR" className={atkinson.variable} style={VARIAVEIS_PAINEL}>
      <body className="bg-fundo font-sans text-corpo text-texto antialiased">
        <ProvedorSensorial preferencias={PERFIL_PAINEL}>{children}</ProvedorSensorial>
      </body>
    </html>
  );
}
