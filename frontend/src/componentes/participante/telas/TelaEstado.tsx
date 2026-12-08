"use client";

/**
 * Primeira tela da sessão: "Como você está se sentindo agora?".
 *
 * Seis opções iguais, numa grade 3 × 2, todas do mesmo tamanho: "Não sei" tem o mesmo peso
 * das outras. Só palavras, sem carinhas ou emojis. Não tem certo nem errado nem retorno:
 * depois da escolha, as opções dão lugar a "Registrado.", sem comentar o sentimento e sem
 * julgamento, e o Continuar libera.
 *
 * O profissional pode pular a tela pelo link "Pular", no rodapé, ao lado de "Encerrar".
 */
import { useContext } from "react";

import { CLASSE_LINK_RODAPE, LayoutTarefa, RodapeTarefa } from "@/componentes/LayoutTarefa";
import type { Tela } from "@/lib/api";

import { AvisoFalha } from "../AvisoFalha";
import { RotuloTopo } from "../BarraProgresso";
import { BotaoResposta } from "../BotaoResposta";
import { BotaoOuvir } from "../Leitura";
import { useFluxo } from "../ModoParticipante";

export function TelaEstado({ tela }: { tela: Extract<Tela, { tela: "estado" }> }) {
  const { ocupado, acoes } = useFluxo();
  const encerrar = useContext(RodapeTarefa);
  const registrado = tela.registrado !== null;

  return (
    <RodapeTarefa
      value={
        <>
          {encerrar}
          <button type="button" disabled={ocupado} onClick={acoes.pularEstado} className={CLASSE_LINK_RODAPE}>
            Pular
          </button>
        </>
      }
    >
      <LayoutTarefa
        topo={<RotuloTopo texto="Antes da trilha" />}
        instrucao={tela.pergunta}
        ouvir={tela.pergunta}
        proxima={tela.proxima_tela}
        acaoPrincipal={{
          rotulo: "Continuar",
          aoAcionar: () => acoes.avancar("estado"),
          desabilitada: ocupado || !registrado,
        }}
      >
        <div aria-live="polite">
          {registrado ? (
            <p className="aparecer inline-flex min-h-22 items-center rounded-cartao border-solid borda-controle border-borda bg-superficie px-10 text-mensagem font-bold">
              Registrado.
            </p>
          ) : (
            <div role="group" aria-label="Respostas" className="grid gap-4 sm:grid-cols-3">
              {tela.opcoes.map(({ valor, rotulo }) => (
                <div key={valor} className="flex items-center gap-4">
                  <BotaoResposta
                    texto={rotulo}
                    className="min-h-22"
                    disabled={ocupado}
                    onClick={() => acoes.registrarEstado(valor)}
                  />
                  <BotaoOuvir texto={rotulo} rotulo={rotulo} />
                </div>
              ))}
            </div>
          )}
        </div>
        <AvisoFalha />
      </LayoutTarefa>
    </RodapeTarefa>
  );
}
