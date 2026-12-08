"use client";

/**
 * Resumo no fim de cada etapa da trilha: todos os tipos da atividade, sempre na mesma
 * ordem, cada um com a justificativa, sem contagem. O resumo não dá nota ao participante:
 * os números ficam no painel do profissional. Não fala da pessoa, só do que foi visto.
 */
import { LayoutTarefa } from "@/componentes/LayoutTarefa";
import type { Tela } from "@/lib/api";

import { AvisoFalha } from "../AvisoFalha";
import { BarraProgresso } from "../BarraProgresso";
import { BotaoOuvir } from "../Leitura";
import { useFluxo } from "../ModoParticipante";

export function TelaResumo({ tela }: { tela: Extract<Tela, { tela: "resumo" }> }) {
  const { ocupado, acoes } = useFluxo();

  return (
    <LayoutTarefa
      topo={<BarraProgresso trilha={tela.trilha} atual={null} />}
      instrucao={`Resumo de ${tela.nome_etapa}`}
      proxima={tela.proxima_tela}
      acaoPrincipal={{ rotulo: "Continuar", aoAcionar: () => acoes.avancar("resumo"), desabilitada: ocupado }}
    >
      <p className="mb-4 text-corpo">{tela.introducao}</p>
      {/* Na horizontal, duas colunas (leitura por linha: Alegria, Tristeza; Raiva, Medo): em
          uma coluna só, o resumo não cabia na altura de 768 px sem rolagem. */}
      <ul className="grid gap-3 lg:grid-cols-2">
        {tela.linhas.map((linha) => (
          <li key={linha.tipo} className="flex items-center gap-4">
            <div className="min-w-0 flex-1 rounded-cartao border-solid borda-controle border-divisoria bg-superficie px-6 py-4">
              <p className="text-corpo font-bold">{linha.rotulo}</p>
              <p className="text-corpo text-texto-suave">{linha.justificativa}</p>
            </div>
            <BotaoOuvir texto={`${linha.rotulo}. ${linha.justificativa}`} rotulo={linha.rotulo} />
          </li>
        ))}
      </ul>
      <AvisoFalha />
    </LayoutTarefa>
  );
}
