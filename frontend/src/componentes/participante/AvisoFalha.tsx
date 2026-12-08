"use client";

import { useFluxo } from "./ModoParticipante";

/** Falha de conexão na última ação, mostrada na própria tela (nunca em janela por cima). */
export function AvisoFalha() {
  const { falha } = useFluxo();
  if (!falha) return null;
  return (
    <p role="alert" className="mt-4 rounded-controle bg-incorreto-fundo px-4 py-3 text-apoio text-incorreto">
      {falha}
    </p>
  );
}
