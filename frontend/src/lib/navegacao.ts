"use client";

/**
 * Saída do modo participante para o painel. Quem faz é o PROFISSIONAL (pelo link
 * "Encerrar", depois da senha). Dentro do modo participante as telas não navegam por rota:
 * quem decide a tela é o servidor, e toda troca passa pela tela da trilha, que avisa antes.
 */
import { useRouter } from "next/navigation";
import { useCallback } from "react";

export function useSairParaPainel(): (destino: string) => void {
  const router = useRouter();
  return useCallback((destino: string) => router.push(destino), [router]);
}
