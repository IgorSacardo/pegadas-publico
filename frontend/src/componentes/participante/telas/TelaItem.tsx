"use client";

/**
 * Pergunta da trilha. Tudo previsível: progresso no topo, ilustração à esquerda, três
 * respostas à direita e Continuar no canto de baixo à direita.
 *
 * O retorno aparece na própria tela, numa caixa de tamanho fixo abaixo das respostas:
 * - acerto: "Resposta certa." e a explicação completa (Aprendizagem) ou a pista
 *   (Consolidação). Em Manutenção, nenhum texto: o marcador anda uma posição na barra;
 * - 1º erro: "Não é <alternativa>." e a pista. A alternativa fica tracejada, "Já tentada";
 * - 2º erro: "É <alternativa>.", a explicação e "Escolha a opção destacada para continuar.".
 *   Só a certa fica liberada, com destaque NEUTRO (cores da ação principal) e o rótulo
 *   "Escolha esta". As cores de acerto só aparecem depois que ela é escolhida. A pergunta
 *   só termina quando ela é escolhida: aí vem "Isso." e Continuar.
 * Continuar fica sempre no mesmo lugar e só libera quando a pergunta termina.
 */
import Image from "next/image";

import { LayoutTarefa } from "@/componentes/LayoutTarefa";
import type { Tela } from "@/lib/api";

import { AvisoFalha } from "../AvisoFalha";
import { BarraProgresso } from "../BarraProgresso";
import { BotaoResposta, type EstadoResposta } from "../BotaoResposta";
import { CaixaRetorno } from "../CaixaRetorno";
import { BotaoOuvir } from "../Leitura";
import { useFluxo } from "../ModoParticipante";

type TelaDoItem = Extract<Tela, { tela: "item" }>;

/** Barra da tela de pergunta: o item atual só aparece concluído se o marcador já andou. */
export function barraDaPergunta(tela: TelaDoItem) {
  const indice = tela.trilha.paradas.findIndex((p) => p.codigo === tela.item.codigo);
  const andou = tela.retorno?.marcador_andou === true;
  const trilha = {
    ...tela.trilha,
    paradas: tela.trilha.paradas.map((p, i) => (i === indice ? { ...p, concluida: andou } : p)),
  };
  return { trilha, atual: andou ? indice + 1 : indice, andou };
}

export function TelaItem({ tela }: { tela: TelaDoItem }) {
  const { ocupado, acoes } = useFluxo();
  const { item, retorno, tentadas } = tela;
  const final = retorno?.final === true;
  const barra = barraDaPergunta(tela);

  function estadoDa(numero: number): EstadoResposta {
    if (final && retorno?.acertou && retorno.resposta === numero) return "sua";
    if (retorno?.resposta_esperada === numero) return "destaque";
    if (tentadas.includes(numero)) return "tentada";
    return "livre";
  }

  return (
    <LayoutTarefa
      topo={
        <BarraProgresso
          trilha={barra.trilha}
          atual={barra.atual}
          deslizou={barra.andou}
          rotulo={`${item.nome_etapa} — pergunta ${item.numero_na_etapa} de ${item.total_na_etapa}`}
        />
      }
      instrucao={item.enunciado}
      ouvir={item.enunciado}
      proxima={tela.proxima_tela}
      acaoPrincipal={{
        rotulo: "Continuar",
        aoAcionar: () => acoes.avancar("item"),
        desabilitada: ocupado || !final,
      }}
    >
      {/* Na vertical, a imagem fica em cima e usa só a altura que sobra das respostas e da
          caixa de retorno, então a tela inteira cabe sem rolar. Na horizontal, fica à
          esquerda, no limite da coluna e da faixa. Entre 1024 e 1279 px de largura, a coluna
          da imagem é menor (1/3), para as respostas não quebrarem tanto. A imagem é sempre
          quadrada, inteira, centralizada e sem distorção, e o espaço fica guardado antes de
          ela carregar. */}
      <div className="flex min-h-0 flex-1 flex-col gap-6 lg:grid lg:grid-cols-[minmax(0,1fr)_minmax(0,2fr)] lg:grid-rows-[minmax(0,1fr)] lg:items-start lg:gap-12 xl:grid-cols-[minmax(0,2fr)_minmax(0,3fr)]">
        <div className="flex min-h-0 flex-1 items-start justify-center lg:h-full lg:w-full lg:max-w-md lg:justify-self-center">
          <Image
            src={item.imagem}
            alt={`Situação ${item.codigo}.`}
            width={1024}
            height={1024}
            preload
            sizes="(min-width: 1024px) 440px, 400px"
            className="imagem-sensorial aspect-square h-full max-h-full w-auto max-w-full rounded-cartao border border-divisoria object-contain lg:h-auto lg:w-full"
          />
        </div>
        <div className="flex flex-col gap-4">
          <div role="group" aria-label="Respostas" className="flex flex-col gap-4">
            {item.alternativas.map((texto, i) => {
              const numero = i + 1;
              const estado = estadoDa(numero);
              return (
                // "Ouvir" fica ao lado da resposta, nunca dentro dela, a 16 px.
                <div key={numero} className="flex items-center gap-4">
                  <BotaoResposta
                    texto={texto}
                    estado={estado}
                    reservarRotulo
                    disabled={ocupado || final || estado === "tentada"}
                    onClick={() => acoes.responder(item.id, numero)}
                  />
                  <BotaoOuvir texto={texto} rotulo={texto} />
                </div>
              );
            })}
          </div>
          <CaixaRetorno
            linhas={retorno?.linhas ?? []}
            acertou={retorno?.acertou ?? false}
            chave={retorno?.tentativa_id}
          />
          <AvisoFalha />
        </div>
      </div>
    </LayoutTarefa>
  );
}
