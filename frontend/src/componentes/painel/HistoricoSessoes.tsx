"use client";

/**
 * Sessões do participante, com o "como você está" do começo de cada uma: o que o
 * participante respondeu e a observação do profissional (as mesmas seis opções, opcional).
 *
 * Só registro: nenhuma resposta ajusta a configuração, a trilha ou o esvanecimento.
 */
import { useState } from "react";

import { Alerta } from "@/componentes/Alerta";
import { Api, comoErroApi, type Sentimento, type Sessao } from "@/lib/api";
import { dataHora, ROTULO_SENTIMENTO, situacaoDaSessao } from "@/lib/formatar";
import { useRecurso } from "@/lib/useRecurso";

import { CAMPO_PAINEL, CELULA, Secao } from "./Secao";
const SENTIMENTOS = Object.keys(ROTULO_SENTIMENTO) as Sentimento[];

/** O que o participante disse: resposta, "Pulado" ou "Não registrado". */
function respostaDoParticipante(sessao: Sessao): string {
  const registro = sessao.registro_estado;
  if (!registro?.registrado_em) return "Não registrado";
  if (!registro.resposta_participante) return "Pulado";
  return ROTULO_SENTIMENTO[registro.resposta_participante];
}

function Observacao({ sessao }: { sessao: Sessao }) {
  const [valor, setValor] = useState<Sentimento | null>(
    sessao.registro_estado?.observacao_profissional ?? null,
  );
  const [situacao, setSituacao] = useState<"" | "salvando" | "salva">("");
  const [erro, setErro] = useState<string | null>(null);

  async function mudar(novo: Sentimento | null) {
    const anterior = valor;
    setValor(novo);
    setSituacao("salvando");
    setErro(null);
    try {
      await Api.registrarObservacao(sessao.id, novo);
      setSituacao("salva");
    } catch (falha) {
      setValor(anterior);
      setSituacao("");
      setErro(comoErroApi(falha).message);
    }
  }

  return (
    <div className="flex min-w-56 flex-col gap-1">
      <select
        aria-label={`Observação do profissional, sessão de ${dataHora(sessao.iniciada_em)}`}
        value={valor ?? ""}
        disabled={situacao === "salvando"}
        onChange={(e) => void mudar((e.target.value || null) as Sentimento | null)}
        className={`${CAMPO_PAINEL} w-full`}
      >
        <option value="">Sem observação</option>
        {SENTIMENTOS.map((s) => (
          <option key={s} value={s}>
            {ROTULO_SENTIMENTO[s]}
          </option>
        ))}
      </select>
      <span className="text-apoio text-texto-suave" aria-live="polite">
        {situacao === "salvando" ? "Salvando." : situacao === "salva" ? "Salvo." : " "}
      </span>
      {erro ? <Alerta>{erro}</Alerta> : null}
    </div>
  );
}

export function HistoricoSessoes({ participanteId, versao }: { participanteId: string; versao: string }) {
  const sessoes = useRecurso(`sessoes:${participanteId}:${versao}`, () =>
    Api.listarSessoes(participanteId),
  );

  return (
    <Secao
      titulo="Registros de estado por sessão"
      descricao="Resposta a “Como você está se sentindo agora?” ao lado da sua observação, com as mesmas seis opções. Só registro: nada é ajustado automaticamente."
    >
      {sessoes.erro ? (
        <Alerta>{sessoes.erro.message}</Alerta>
      ) : !sessoes.dados ? (
        <p className="text-texto-suave">Carregando.</p>
      ) : sessoes.dados.length === 0 ? (
        <p className="text-texto-suave">Nenhuma sessão ainda.</p>
      ) : (
        <div className="relative overflow-x-auto">
          <table className="w-full text-apoio">
            <thead>
              <tr>
                {["Sessão", "Situação", "Participante disse", "Observação do profissional"].map((t) => (
                  <th key={t} scope="col" className={`${CELULA} font-bold`}>
                    {t}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {sessoes.dados.map((sessao) => (
                <tr key={sessao.id}>
                  <td className={CELULA}>{dataHora(sessao.iniciada_em)}</td>
                  <td className={CELULA}>{situacaoDaSessao(sessao)}</td>
                  <td className={`${CELULA} font-bold`}>{respostaDoParticipante(sessao)}</td>
                  <td className={CELULA}>
                    <Observacao sessao={sessao} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </Secao>
  );
}
