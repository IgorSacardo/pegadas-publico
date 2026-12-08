"use client";

/**
 * Layout de TAREFA ÚNICA com posições fixas. 
 *
 * Continuar fica SEMPRE no mesmo lugar: indisponível (tracejado) até ter resposta, e só ele
 * avança. Logo acima, alinhada à direita, vem a linha "Próxima: ..." (texto do servidor),
 * que aparece só quando Continuar está disponível, mas o espaço dela fica sempre guardado.
 * Em telas largas e baixas (variante `baixa`, até 820 px de altura), essa linha vai para o
 * lado do Continuar e as margens ficam mais justas, para a tarefa caber. À esquerda ficam
 * os links discretos do profissional (rodapé, vindo por contexto) ou um botão secundário.
 *
 * Em desenvolvimento, montar dois LayoutTarefa ao mesmo tempo dá erro: a regra "uma tarefa
 * por tela" é conferida rodando, não só escrita aqui.
 */
import { createContext, useContext, useEffect, useRef, type ReactNode } from "react";

import { Botao } from "./Botao";
import { BotaoOuvir } from "./participante/Leitura";

export type Acao = { rotulo: string; aoAcionar: () => void; desabilitada?: boolean };

type Props = {
  /** Faixa de progresso: barra de progresso ou rótulo curto ("Antes da trilha"). */
  topo?: ReactNode;
  /** Instrução ao pé da letra: sem metáfora, ironia ou ambiguidade. */
  instrucao: string;
  /**
   * "titulo": a instrução é o enunciado, no alto do conteúdo.
   * "aviso": a instrução é a própria tarefa (ex.: mudança de etapa), num quadro no centro.
   */
  apresentacao?: "titulo" | "aviso";
  children?: ReactNode;
  acaoPrincipal?: Acao;
  acaoSecundaria?: Acao;
  /** Anúncio da tela seguinte, calculado pelo servidor (`proxima_tela`). */
  proxima?: string | null;
  /** Texto para ler em voz alta, quando tiver o botão "Ouvir". */
  ouvir?: string;
};

/**
 * Links do rodapé, à esquerda da faixa de ação (no modo participante: "Encerrar" e, na
 * tela do estado, "Pular"). Vêm por contexto para aparecer igual em todas as telas.
 */
export const RodapeTarefa = createContext<ReactNode>(null);

let tarefasMontadas = 0;

function useTarefaUnica(instrucao: string) {
  useEffect(() => {
    tarefasMontadas += 1;
    if (tarefasMontadas > 1 && process.env.NODE_ENV !== "production") {
      throw new Error(
        `RNF03: mais de uma tarefa na tela ao mesmo tempo ("${instrucao}"). ` +
          "Cada tela do participante tem um único <LayoutTarefa>.",
      );
    }
    return () => {
      tarefasMontadas -= 1;
    };
  }, [instrucao]);
}

export function LayoutTarefa({
  topo,
  instrucao,
  apresentacao = "titulo",
  children,
  acaoPrincipal,
  acaoSecundaria,
  proxima,
  ouvir,
}: Props) {
  useTarefaUnica(instrucao);
  const titulo = useRef<HTMLHeadingElement>(null);
  const rodape = useContext(RodapeTarefa);

  // A cada tela nova, o foco vai para a instrução: leitor de tela e teclado começam do topo.
  useEffect(() => {
    titulo.current?.focus();
  }, [instrucao]);

  const instrucaoH1 = (
    <h1
      ref={titulo}
      tabIndex={-1}
      // `flex-1` só na linha com "Ouvir" (ocupa a largura que sobra). Sem ela, o título fica
      // direto na coluna da faixa do meio e não pode crescer na altura.
      className={`${ouvir === undefined ? "" : "min-w-0 flex-1"} ${
        apresentacao === "aviso"
          ? "w-full max-w-3xl rounded-cartao border-solid borda-controle border-borda bg-superficie px-8 py-8 text-center text-mensagem font-bold outline-none"
          : "text-titulo font-bold outline-none"
      }`}
    >
      {instrucao}
    </h1>
  );
  // Com "Ouvir", o botão fica ao lado da instrução, separado dela.
  const h1 =
    ouvir === undefined ? (
      instrucaoH1
    ) : (
      <div
        className={`flex gap-4 ${apresentacao === "aviso" ? "w-full max-w-3xl items-center justify-center" : "items-start"}`}
      >
        {instrucaoH1}
        <BotaoOuvir texto={ouvir} rotulo={instrucao} />
      </div>
    );
  // O servidor só manda `proxima` quando Continuar está disponível. O "ocupado" de um
  // clique não apaga a linha, para nada piscar entre uma tela e outra.
  const mostrarProxima = Boolean(proxima) && acaoPrincipal !== undefined;

  return (
    // A grade tem a altura exata da janela: Continuar fica sempre à vista, sem rolar a
    // página. A faixa do meio não passa do espaço, e o que é flexível nela (a imagem do item,
    // o mapa) se ajusta ao que sobra. Se o aparelho for menor que o previsto, só a faixa do
    // meio rola, e Continuar fica no lugar.
    // `-mx-2 px-2`: espaço para o contorno de foco não ser cortado pela rolagem.
    <div className="mx-auto grid h-dvh w-full max-w-6xl grid-rows-[auto_minmax(0,1fr)_auto] px-4 pt-8 pb-6 sm:px-14 baixa:pt-4 baixa:pb-4">
      <header className="flex min-h-25 flex-col justify-start">{topo}</header>
      <main className="relative -mx-2 flex min-h-0 flex-col gap-6 overflow-y-auto px-2 pt-3 pb-6 baixa:gap-4 baixa:pb-3">
        {apresentacao === "aviso" ? (
          <section aria-label="Tarefa" className="flex flex-1 flex-col items-center justify-center gap-6">
            {h1}
            {children}
          </section>
        ) : (
          <>
            {h1}
            {/* Conteúdo começa sempre no topo: o que aparece depois (o retorno) não empurra nada. */}
            <section className="flex min-h-0 flex-1 flex-col" aria-label="Tarefa">
              {children}
            </section>
          </>
        )}
      </main>
      <footer className="flex min-h-18 items-end justify-between gap-4">
        <div className="flex items-center gap-4 sm:gap-6">
          {acaoSecundaria ? (
            <Botao
              variante="secundaria"
              tamanho="tarefa"
              onClick={acaoSecundaria.aoAcionar}
              disabled={acaoSecundaria.desabilitada}
            >
              {acaoSecundaria.rotulo}
            </Botao>
          ) : null}
          {rodape}
        </div>
        <div className="flex flex-col items-end gap-2 baixa:flex-row baixa:items-center baixa:gap-6">
          {/* Espaço sempre guardado: a linha aparece sem empurrar nada. */}
          <p aria-live="polite" className="min-h-[1lh] text-right text-apoio font-bold">
            {mostrarProxima ? proxima : ""}
          </p>
          {acaoPrincipal ? (
            <Botao tamanho="tarefa" onClick={acaoPrincipal.aoAcionar} disabled={acaoPrincipal.desabilitada}>
              {acaoPrincipal.rotulo}
            </Botao>
          ) : (
            // Sem ação, o espaço continua reservado: nada muda de lugar.
            <div aria-hidden className="min-h-15 min-w-36 sm:min-w-55" />
          )}
        </div>
      </footer>
    </div>
  );
}

/** Link discreto do rodapé (Encerrar, Pular): área de toque de 44 px. */
export const CLASSE_LINK_RODAPE =
  "foco-visivel inline-flex min-h-11 cursor-pointer items-center rounded-controle px-1 text-apoio text-texto-suave underline hover:text-texto disabled:cursor-not-allowed";
