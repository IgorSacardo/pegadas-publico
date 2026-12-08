"use client";

/**
 * Mapa da trilha (caminho desenhado em SVG), só nas viradas: no começo, na troca de Emoções
 * para Civilidade e no fim. O título avisa qual é a próxima tela, e Continuar segue.
 */
import { LayoutTarefa } from "@/componentes/LayoutTarefa";
import type { Tela } from "@/lib/api";

import { AvisoFalha } from "../AvisoFalha";
import { RotuloTopo } from "../BarraProgresso";
import { useFluxo } from "../ModoParticipante";
import { Trilha } from "../Trilha";

export function TelaTrilha({ tela }: { tela: Extract<Tela, { tela: "trilha" }> }) {
  const { ocupado, acoes } = useFluxo();
  return (
    <LayoutTarefa
      topo={<RotuloTopo texto="Mapa da trilha" />}
      instrucao={tela.anuncio}
      acaoPrincipal={{ rotulo: "Continuar", aoAcionar: () => acoes.avancar("trilha"), desabilitada: ocupado }}
    >
      <Trilha trilha={tela.trilha} />
      <AvisoFalha />
    </LayoutTarefa>
  );
}
