"use client";

/**
 * Aviso de mudança no retorno: tela só dele, depois da pergunta em que a mudança aconteceu e
 * antes da próxima, sem dividir espaço com o retorno. Assim a pessoa sabe antes que a
 * confirmação vai mudar. Tipo: "A partir de agora, a confirmação vai ser mais curta."
 */
import { LayoutTarefa } from "@/componentes/LayoutTarefa";
import type { Tela } from "@/lib/api";

import { AvisoFalha } from "../AvisoFalha";
import { BarraProgresso } from "../BarraProgresso";
import { useFluxo } from "../ModoParticipante";

export function TelaAviso({ tela }: { tela: Extract<Tela, { tela: "aviso" }> }) {
  const { ocupado, acoes } = useFluxo();
  return (
    <LayoutTarefa
      topo={
        <BarraProgresso
          trilha={tela.trilha}
          atual={tela.rotulo_barra ? tela.trilha.posicao : null}
          rotulo={tela.rotulo_barra}
        />
      }
      instrucao={tela.anuncio}
      apresentacao="aviso"
      ouvir={tela.anuncio}
      proxima={tela.proxima_tela}
      acaoPrincipal={{ rotulo: "Continuar", aoAcionar: () => acoes.avancar("aviso"), desabilitada: ocupado }}
    >
      <AvisoFalha />
    </LayoutTarefa>
  );
}
