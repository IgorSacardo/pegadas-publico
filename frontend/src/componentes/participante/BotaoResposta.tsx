import type { ButtonHTMLAttributes } from "react";

/**
 * Botão de resposta das perguntas e do "como você está se sentindo".
 * Ele nunca muda de tamanho nem de lugar: só a cor, a borda e o rótulo mudam.
 * Todo estado tem rótulo escrito, para não depender só da cor.
 *
 * - livre: borda simples.
 * - sua: verde-sálvia com "Sua resposta". Sálvia sempre quer dizer resposta certa.
 * - destaque: depois do 2º erro, a alternativa certa fica destacada (sem cor de acerto)
 *   com "Escolha esta". As outras duas aparecem como "Já tentada".
 * - escolhida: a opção marcada no "como você está". Cor neutra, porque ali não tem certo
 *   nem errado.
 * - tentada: tracejada e bloqueada, com "Já tentada".
 */
export type EstadoResposta = "livre" | "sua" | "destaque" | "escolhida" | "tentada";

const ESTILOS: Record<EstadoResposta, string> = {
  livre: "preenchimento-resposta border-solid borda-controle border-borda bg-superficie text-texto enabled:hover:border-texto",
  sua: "preenchimento-resposta-destaque border-solid borda-destaque border-correto bg-correto-fundo text-correto",
  destaque: "preenchimento-resposta-destaque border-solid borda-destaque border-primaria bg-primaria-suave text-texto",
  escolhida: "preenchimento-resposta-destaque border-solid borda-destaque border-primaria bg-superficie text-texto",
  tentada: "preenchimento-resposta border-dashed borda-controle border-borda bg-indisponivel text-texto-indisponivel",
};

const ROTULOS: Record<EstadoResposta, string | null> = {
  livre: null,
  sua: "Sua resposta",
  destaque: "Escolha esta",
  escolhida: "Escolhida",
  tentada: "Já tentada",
};

type Props = Omit<ButtonHTMLAttributes<HTMLButtonElement>, "children"> & {
  texto: string;
  estado?: EstadoResposta;
  /**
   * Guarda desde o começo o espaço do rótulo mais comprido. Sem isso, quando "Já tentada"
   * aparecia, uma alternativa longa quebrava a linha e empurrava o resto da tela.
   */
  reservarRotulo?: boolean;
  /** A altura é 72 px, igual nas perguntas e no "como você está". */
  className?: string;
};

/** Empilha todos os rótulos no mesmo lugar: a largura fica a do maior e só o atual aparece. */
function RotuloReservado({ atual }: { atual: string | null }) {
  const todos = [...new Set(Object.values(ROTULOS).filter((r): r is string => r !== null))];
  return (
    <span className="grid shrink-0 text-right text-apoio font-normal">
      {todos.map((r) => (
        <span key={r} className={`col-start-1 row-start-1 ${r === atual ? "" : "invisible"}`} aria-hidden={r === atual ? undefined : true}>
          {r}
        </span>
      ))}
    </span>
  );
}

export function BotaoResposta({ texto, estado = "livre", reservarRotulo = false, className = "", ...props }: Props) {
  const rotulo = ROTULOS[estado];
  return (
    <button
      type="button"
      aria-pressed={estado === "sua" || estado === "escolhida" ? true : undefined}
      className={`foco-visivel flex min-h-18 w-full cursor-pointer items-center justify-between gap-3 rounded-controle text-left text-resposta font-bold disabled:cursor-default ${ESTILOS[estado]} ${className}`}
      {...props}
    >
      <span>{texto}</span>
      {reservarRotulo ? (
        <RotuloReservado atual={rotulo} />
      ) : rotulo ? (
        <span className="shrink-0 text-apoio font-normal">{rotulo}</span>
      ) : null}
    </button>
  );
}
