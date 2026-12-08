"use client";

/**
 * Leitura em voz alta: escolhida por participante, vem desligada e não depende do som.
 *
 * - Usa a Web Speech API (`speechSynthesis`) em pt-BR, SÓ com voz local do aparelho
 *   (`localService === true`): nenhum texto sai para serviço de fora.
 * - As vozes chegam depois (evento `voiceschanged`). Sem voz local em pt-BR, nenhum botão
 *   aparece para o participante.
 * - Só lê quando tocam em "Ouvir", nunca sozinha. Um toque novo para a leitura atual e
 *   começa a nova, e trocar de tela cancela.
 * - Mesma voz e mesma velocidade para tudo (acerto e erro também): sem entonação, som ou
 *   efeito de prêmio, sem destacar palavras e sem animação.
 * - Com a preferência ligada, o espaço de cada "Ouvir" fica guardado desde o começo da tela
 *   (o botão fica invisível até a voz estar pronta), então nada muda de lugar.
 */
import { createContext, useCallback, useContext, useMemo, useSyncExternalStore, type ReactNode } from "react";

type Leitura = {
  /** Preferência do participante: reserva o espaço dos botões. */
  ativa: boolean;
  /** Há voz local em pt-BR neste aparelho: os botões aparecem. */
  disponivel: boolean;
  falar: (texto: string) => void;
};

export const ContextoLeitura = createContext<Leitura>({
  ativa: false,
  disponivel: false,
  falar: () => undefined,
});

function temSintese(): boolean {
  return typeof window !== "undefined" && "speechSynthesis" in window;
}

function ehPortuguesDoBrasil(lang: string): boolean {
  return lang.replace("_", "-").toLowerCase() === "pt-br";
}

/** Identificador da voz local em pt-BR, ou null se o aparelho não tiver nenhuma. */
function uriDaVozLocal(): string | null {
  if (!temSintese()) return null;
  const voz = window.speechSynthesis
    .getVoices()
    .find((v) => v.localService === true && ehPortuguesDoBrasil(v.lang));
  return voz?.voiceURI ?? null;
}

function assinarVozes(aoMudar: () => void): () => void {
  if (!temSintese()) return () => undefined;
  window.speechSynthesis.addEventListener("voiceschanged", aoMudar);
  return () => window.speechSynthesis.removeEventListener("voiceschanged", aoMudar);
}

/** Voz local em pt-BR deste aparelho (identificador), atualizada quando as vozes chegam. */
export function useVozLocal(): string | null {
  return useSyncExternalStore(assinarVozes, uriDaVozLocal, () => null);
}

/** Tira as aspas: "Dizer "Obrigado!"" é lido como "Dizer Obrigado!". */
export function textoParaFala(texto: string): string {
  return texto.replace(/["“”'‘’]/g, "").replace(/\s+/g, " ").trim();
}

/** Para qualquer leitura em andamento (troca de tela, saída do modo participante). */
export function cancelarLeitura(): void {
  if (temSintese()) window.speechSynthesis.cancel();
}

function falarCom(uri: string, texto: string): void {
  const sintese = window.speechSynthesis;
  const voz = sintese.getVoices().find((v) => v.voiceURI === uri);
  if (!voz) return;
  sintese.cancel(); // um novo toque interrompe a leitura atual
  const fala = new SpeechSynthesisUtterance(textoParaFala(texto));
  fala.voice = voz;
  fala.lang = "pt-BR";
  // Sempre a mesma velocidade e a mesma altura: nada distingue acerto de erro.
  fala.rate = 1;
  fala.pitch = 1;
  sintese.speak(fala);
}

export function ProvedorLeitura({ ativa, children }: { ativa: boolean; children: ReactNode }) {
  const uri = useVozLocal();
  const falar = useCallback((texto: string) => {
    if (uri) falarCom(uri, texto);
  }, [uri]);
  const valor = useMemo(() => ({ ativa, disponivel: uri !== null, falar }), [ativa, uri, falar]);
  return <ContextoLeitura value={valor}>{children}</ContextoLeitura>;
}

export function useLeitura(): Leitura {
  return useContext(ContextoLeitura);
}

/**
 * Botão "Ouvir": fica separado do que ele lê (nunca dentro de um botão de resposta), com
 * área de 44 × 44 px. Com a preferência desligada, ele não existe. Ligada, o espaço fica
 * sempre guardado, e sem voz local ou sem texto o botão fica invisível.
 * Tocar não conta como tentativa nem escolhe resposta: só lê.
 */
export function BotaoOuvir({ texto, rotulo }: { texto: string | null; rotulo: string }) {
  const { ativa, disponivel, falar } = useLeitura();
  if (!ativa) return null;
  const visivel = disponivel && Boolean(texto);
  return (
    <button
      type="button"
      aria-label={`Ouvir: ${rotulo}`}
      aria-hidden={visivel ? undefined : true}
      tabIndex={visivel ? undefined : -1}
      disabled={!visivel}
      onClick={() => {
        if (texto) falar(texto);
      }}
      className={`foco-visivel inline-flex min-h-11 min-w-11 shrink-0 cursor-pointer items-center justify-center rounded-controle border-solid borda-controle border-borda bg-superficie px-3 text-apoio font-bold text-texto enabled:hover:border-texto ${
        visivel ? "" : "invisible"
      }`}
    >
      Ouvir
    </button>
  );
}
