"use client";

/** Mostra a tela que o servidor mandou. Uma tela por vez. */
import { useFluxo } from "./ModoParticipante";
import { TelaAviso } from "./telas/TelaAviso";
import { TelaConclusao } from "./telas/TelaConclusao";
import { TelaEstado } from "./telas/TelaEstado";
import { TelaItem } from "./telas/TelaItem";
import { TelaMarcador } from "./telas/TelaMarcador";
import { TelaResumo } from "./telas/TelaResumo";
import { TelaTrilha } from "./telas/TelaTrilha";

export function FluxoParticipante() {
  const { tela } = useFluxo();
  switch (tela.tela) {
    case "estado":
      return <TelaEstado tela={tela} />;
    case "marcador":
      return <TelaMarcador tela={tela} />;
    case "trilha":
      return <TelaTrilha key={`trilha-${tela.trilha.posicao}`} tela={tela} />;
    case "item":
      return <TelaItem key={tela.item.id} tela={tela} />;
    case "aviso":
      return <TelaAviso tela={tela} />;
    case "resumo":
      return <TelaResumo tela={tela} />;
    case "conclusao":
      return <TelaConclusao tela={tela} />;
  }
}
