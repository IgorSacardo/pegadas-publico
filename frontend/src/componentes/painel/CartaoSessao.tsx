"use client";

/**
 * Iniciar, retomar ou encerrar a sessão de um participante, no topo da página de progresso.
 * Iniciar ou retomar passa esta aba para o modo participante. Para voltar ao painel, o
 * profissional usa o link "Encerrar" no rodapé e digita a senha.
 */
import { useRouter } from "next/navigation";
import { useState } from "react";

import { Alerta } from "@/componentes/Alerta";
import { Botao } from "@/componentes/Botao";
import { Api, comoErroApi, type Participante } from "@/lib/api";
import { dataHora, ROTULO_STATUS_SESSAO } from "@/lib/formatar";

type Props = { participante: Participante; aoMudar: () => void };

export function AcoesSessao({ participante, aoMudar }: Props) {
  const router = useRouter();
  const [ocupado, setOcupado] = useState(false);
  const [erro, setErro] = useState<string | null>(null);
  const aberta = participante.sessao_aberta;

  async function executar(acao: () => Promise<void>) {
    setOcupado(true);
    setErro(null);
    try {
      await acao();
    } catch (falha) {
      const e = comoErroApi(falha);
      setErro(e.message);
      if (e.status === 409) aoMudar(); // mudou em outra aba: atualiza a tela
    } finally {
      setOcupado(false);
    }
  }

  return (
    <div className="flex flex-col items-end gap-2">
      <div className="flex flex-wrap justify-end gap-3">
        {aberta ? (
          <>
            <Botao variante="secundaria" onClick={() => executar(async () => {
              await Api.encerrarSessao(aberta.id);
              aoMudar();
            })} disabled={ocupado}>
              Encerrar sessão
            </Botao>
            <Botao
              onClick={() =>
                executar(async () => {
                  await Api.retomarSessao(aberta.id);
                  router.push(`/sessao/${aberta.id}`);
                })
              }
              disabled={ocupado || !participante.ativo}
            >
              Retomar sessão
            </Botao>
          </>
        ) : (
          <Botao
            onClick={() =>
              executar(async () => {
                const sessao = await Api.iniciarSessao(participante.id);
                router.push(`/sessao/${sessao.id}`);
              })
            }
            disabled={ocupado || !participante.ativo}
          >
            Iniciar sessão
          </Botao>
        )}
      </div>
      {aberta ? (
        <p className="text-texto-suave">
          Sessão {ROTULO_STATUS_SESSAO[aberta.status]} · última atividade em{" "}
          {dataHora(aberta.atualizada_em)}
        </p>
      ) : null}
      {!participante.ativo ? (
        <p className="text-texto-suave">Arquivado: reative o cadastro para iniciar sessões.</p>
      ) : null}
      {erro ? <Alerta>{erro}</Alerta> : null}
    </div>
  );
}
