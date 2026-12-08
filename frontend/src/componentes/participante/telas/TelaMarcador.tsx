"use client";

/** Começo de cada sessão: o participante escolhe o marcador. O último escolhido já vem
 * marcado. */
import { useState } from "react";

import { LayoutTarefa } from "@/componentes/LayoutTarefa";
import type { Marcador as TipoMarcador, Tela } from "@/lib/api";
import { ROTULO_MARCADOR } from "@/lib/formatar";

import { AvisoFalha } from "../AvisoFalha";
import { RotuloTopo } from "../BarraProgresso";
import { BotaoOuvir } from "../Leitura";
import { Marcador } from "../Marcador";
import { useFluxo } from "../ModoParticipante";

const MARCADORES: TipoMarcador[] = ["pegada", "folha", "pedrinha"];

export function TelaMarcador({ tela }: { tela: Extract<Tela, { tela: "marcador" }> }) {
  const { ocupado, acoes } = useFluxo();
  const [escolhido, setEscolhido] = useState<TipoMarcador>(tela.trilha.marcador);

  return (
    <LayoutTarefa
      topo={<RotuloTopo texto="Antes da trilha" />}
      instrucao="Escolha o seu marcador."
      ouvir="Escolha o seu marcador."
      proxima={tela.proxima_tela}
      acaoPrincipal={{
        rotulo: "Continuar",
        aoAcionar: () => acoes.escolherMarcador(escolhido),
        desabilitada: ocupado,
      }}
    >
      <p className="mb-6 text-corpo text-texto-suave">
        O marcador mostra onde você está na trilha. Depois, aperte o botão Continuar.
      </p>
      {/* O grupo fica centralizado (em tela larga não sobra metade vazia à direita); título
          e instrução continuam alinhados à esquerda, como nas outras telas. */}
      <div role="radiogroup" aria-label="Marcador" className="mx-auto grid w-full max-w-3xl grid-cols-3 gap-4">
        {MARCADORES.map((marcador) => {
          const selecionado = marcador === escolhido;
          return (
            <div key={marcador} className="flex flex-col items-center gap-4">
              <button
                type="button"
                role="radio"
                aria-checked={selecionado}
                disabled={ocupado}
                onClick={() => setEscolhido(marcador)}
                className={`foco-visivel flex w-full cursor-pointer flex-col items-center gap-3 rounded-cartao border-solid bg-superficie p-4 ${
                  selecionado ? "borda-destaque border-primaria" : "borda-controle border-borda enabled:hover:border-texto"
                }`}
              >
                <Marcador marcador={marcador} className="w-24 max-w-full" />
                <span className="text-resposta font-bold">{ROTULO_MARCADOR[marcador]}</span>
                {/* "Escolhido" fica sempre no lugar (invisível nos outros): antes, o espaço em
                    branco não ocupava altura, e o cartão escolhido ficava mais alto. */}
                <span className={`text-apoio text-texto-suave ${selecionado ? "" : "invisible"}`}>Escolhido</span>
              </button>
              {/* Fora do botão do marcador: ouvir não escolhe nada. */}
              <BotaoOuvir texto={ROTULO_MARCADOR[marcador]} rotulo={ROTULO_MARCADOR[marcador]} />
            </div>
          );
        })}
      </div>
      <AvisoFalha />
    </LayoutTarefa>
  );
}
