"use client";

/**
 * Progresso do participante: etapa de retorno atual de cada atividade, desempenho por
 * atividade e por tipo, e o "como você está" de cada sessão. Iniciar ou retomar a sessão
 * fica no topo da página.
 */
import { useParams } from "next/navigation";

import { Alerta } from "@/componentes/Alerta";
import { CabecalhoParticipante } from "@/componentes/painel/CabecalhoParticipante";
import { AcoesSessao } from "@/componentes/painel/CartaoSessao";
import { HistoricoSessoes } from "@/componentes/painel/HistoricoSessoes";
import { ResumoProgresso } from "@/componentes/painel/ResumoProgresso";
import { Api } from "@/lib/api";
import { useRecurso } from "@/lib/useRecurso";

export default function PaginaProgresso() {
  const { id } = useParams<{ id: string }>();
  const participante = useRecurso(`participante:${id}`, () => Api.obterParticipante(id));

  if (participante.erro) return <Alerta>{participante.erro.message}</Alerta>;
  if (!participante.dados) return <p className="text-texto-suave">Carregando.</p>;
  const p = participante.dados;
  // Muda quando a sessão aberta muda: recarrega progresso e registros.
  const versao = `${p.sessao_aberta?.id ?? ""}:${p.sessao_aberta?.status ?? ""}`;

  return (
    <div className="flex flex-col gap-6">
      <CabecalhoParticipante
        participante={p}
        pagina="progresso"
        acoes={<AcoesSessao participante={p} aoMudar={participante.recarregar} />}
      />
      <ResumoProgresso participanteId={id} versao={versao} />
      <HistoricoSessoes participanteId={id} versao={versao} />
    </div>
  );
}
