"use client";

/** Fim da trilha. A sessão já foi encerrada pelo servidor; a próxima recomeça a trilha. */
import { LayoutTarefa } from "@/componentes/LayoutTarefa";
import type { Tela } from "@/lib/api";

import { BarraProgresso } from "../BarraProgresso";

const TEXTO = "Emoções e Civilidade foram concluídas. A sessão foi encerrada.";

export function TelaConclusao({ tela }: { tela: Extract<Tela, { tela: "conclusao" }> }) {
  return (
    <LayoutTarefa
      topo={<BarraProgresso trilha={tela.trilha} atual={null} />}
      instrucao="A trilha terminou."
      ouvir={`A trilha terminou. ${TEXTO}`}
    >
      <p className="text-corpo">{TEXTO}</p>
      <p className="mt-2 text-corpo text-texto-suave">Chame o profissional.</p>
    </LayoutTarefa>
  );
}
