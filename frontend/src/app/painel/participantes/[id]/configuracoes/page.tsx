"use client";

/** Configurações do participante: estímulos, limites do retorno e cadastro. */
import { useParams } from "next/navigation";

import { Alerta } from "@/componentes/Alerta";
import { CabecalhoParticipante } from "@/componentes/painel/CabecalhoParticipante";
import { FormularioPreferencias } from "@/componentes/painel/FormularioPreferencias";
import { GestaoCadastro } from "@/componentes/painel/GestaoCadastro";
import { Api } from "@/lib/api";
import { useRecurso } from "@/lib/useRecurso";

export default function PaginaConfiguracoes() {
  const { id } = useParams<{ id: string }>();
  const participante = useRecurso(`participante:${id}`, () => Api.obterParticipante(id));
  const preferencias = useRecurso(`preferencias:${id}`, () => Api.lerPreferencias(id));

  if (participante.erro) return <Alerta>{participante.erro.message}</Alerta>;
  if (!participante.dados) return <p className="text-texto-suave">Carregando.</p>;

  return (
    <div className="flex flex-col gap-6">
      <CabecalhoParticipante participante={participante.dados} pagina="configuracoes" />
      {preferencias.erro ? (
        <Alerta>{preferencias.erro.message}</Alerta>
      ) : preferencias.dados ? (
        <FormularioPreferencias participanteId={id} iniciais={preferencias.dados} />
      ) : (
        <p className="text-texto-suave">Carregando.</p>
      )}
      <GestaoCadastro participante={participante.dados} aoMudar={participante.recarregar} />
    </div>
  );
}
