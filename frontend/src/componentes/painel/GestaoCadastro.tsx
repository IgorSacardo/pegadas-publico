"use client";

/** Arquivar (guarda o histórico) ou excluir de vez (quando tiram o consentimento). */
import { useRouter } from "next/navigation";
import { useState } from "react";

import { Alerta } from "@/componentes/Alerta";
import { Botao } from "@/componentes/Botao";
import { Api, comoErroApi, type Participante } from "@/lib/api";

import { Secao } from "./Secao";

type Props = { participante: Participante; aoMudar: () => void };

export function GestaoCadastro({ participante, aoMudar }: Props) {
  const router = useRouter();
  const [confirmandoExclusao, setConfirmandoExclusao] = useState(false);
  const [ocupado, setOcupado] = useState(false);
  const [erro, setErro] = useState<string | null>(null);

  async function executar(acao: () => Promise<void>) {
    setOcupado(true);
    setErro(null);
    try {
      await acao();
    } catch (falha) {
      setErro(comoErroApi(falha).message);
    } finally {
      setOcupado(false);
    }
  }

  return (
    <Secao
      titulo="Cadastro"
      descricao="Arquivar tira o participante da lista e preserva o histórico. Excluir apaga tudo, sem volta — use quando o responsável retirar o consentimento."
    >
      <div className="flex flex-wrap gap-3">
        <Botao
          variante="secundaria"
          disabled={ocupado}
          onClick={() =>
            executar(async () => {
              await Api.arquivarParticipante(participante.id, !participante.ativo);
              aoMudar();
            })
          }
        >
          {participante.ativo ? "Arquivar participante" : "Reativar participante"}
        </Botao>
        {confirmandoExclusao ? (
          <>
            <Botao
              disabled={ocupado}
              onClick={() =>
                executar(async () => {
                  await Api.excluirParticipante(participante.id);
                  router.replace("/painel");
                })
              }
            >
              Confirmar exclusão definitiva
            </Botao>
            <Botao variante="secundaria" onClick={() => setConfirmandoExclusao(false)}>
              Cancelar
            </Botao>
          </>
        ) : (
          <Botao variante="secundaria" onClick={() => setConfirmandoExclusao(true)}>
            Excluir definitivamente
          </Botao>
        )}
      </div>
      {erro ? (
        <div className="mt-4">
          <Alerta>{erro}</Alerta>
        </div>
      ) : null}
    </Secao>
  );
}
