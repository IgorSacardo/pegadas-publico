"use client";

/**
 * Sons da interface, sempre passando pelos tokens: som desligado = silêncio, e o volume
 * nunca passa do ganho máximo definido em tokens.ts.
 *
 * Em vez de arquivo de áudio (assim não tem nenhum arquivo com licença duvidosa), é um tom
 * gerado no próprio navegador, que sobe e desce devagar. Nada de começo brusco, que é o
 * tipo de som que mais assusta.
 */
import { useCallback, useEffect, useRef } from "react";

import { useTokens } from "./ProvedorSensorial";

/**
 * Só existe o som de troca de tela. Não tem som de retorno, nem no acerto nem no erro,
 * para o som não virar prêmio nem alarme.
 */
export type NomeSom = "transicao";

const SONS: Record<NomeSom, { frequenciaHz: number; duracaoS: number }> = {
  transicao: { frequenciaHz: 392, duracaoS: 0.3 },
};

export function useSom(): (nome: NomeSom) => void {
  const { som } = useTokens();
  const contexto = useRef<AudioContext | null>(null);

  useEffect(() => () => void contexto.current?.close(), []);

  return useCallback(
    (nome: NomeSom) => {
      if (!som.ativo) return;
      // O navegador só libera áudio depois de um toque ou clique, e todo som vem de uma ação.
      const ctx = (contexto.current ??= new AudioContext());
      const { frequenciaHz, duracaoS } = SONS[nome];
      const inicio = ctx.currentTime;
      const oscilador = ctx.createOscillator();
      const ganho = ctx.createGain();
      oscilador.type = "sine";
      oscilador.frequency.value = frequenciaHz;
      // Envelope agendado no relógio de áudio (não é temporizador de interface).
      ganho.gain.setValueAtTime(0, inicio);
      ganho.gain.linearRampToValueAtTime(som.ganho, inicio + 0.06);
      ganho.gain.linearRampToValueAtTime(0, inicio + duracaoS);
      oscilador.connect(ganho).connect(ctx.destination);
      oscilador.start(inicio);
      oscilador.stop(inicio + duracaoS);
    },
    [som.ativo, som.ganho],
  );
}
