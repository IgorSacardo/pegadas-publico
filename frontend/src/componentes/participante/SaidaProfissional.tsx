"use client";

/**
 * Saída do profissional do modo participante.
 *
 * - `LinkEncerrar`: link discreto no rodapé de toda tela do participante, sempre no mesmo
 *   lugar, à esquerda, longe do Continuar para ninguém tocar sem querer.
 * - `TelaSaida`: pede a senha do profissional antes de qualquer ação. A senha não é uma
 *   barreira de segurança (o login já vale neste navegador). Ela só evita que o
 *   participante encerre a sessão ou chegue no painel sem querer.
 *
 * Além de encerrar, a tela tem "Pausar e ir ao painel". Sem isso, sair no meio sempre
 * recomeçaria a trilha na sessão seguinte e a retomada nunca seria usada.
 */
import { useState, type FormEvent } from "react";

import { Alerta } from "@/componentes/Alerta";
import { CLASSE_LINK_RODAPE, LayoutTarefa } from "@/componentes/LayoutTarefa";
import { Api, comoErroApi, type Tela } from "@/lib/api";
import { useSairParaPainel } from "@/lib/navegacao";

import { RotuloTopo } from "./BarraProgresso";

const CAMPO =
  "foco-visivel min-h-14 rounded-controle border-solid borda-controle border-borda bg-superficie px-4 text-corpo text-texto";
const LINK_ACAO =
  "foco-visivel inline-flex min-h-11 cursor-pointer items-center self-start rounded-controle px-1 text-apoio text-texto underline disabled:cursor-not-allowed";

export function LinkEncerrar({ aoAcionar }: { aoAcionar: () => void }) {
  return (
    <button type="button" onClick={aoAcionar} className={CLASSE_LINK_RODAPE}>
      Encerrar
    </button>
  );
}

type Props = {
  /** Ausente quando a sessão nem chegou a abrir: só resta ir ao painel. */
  sessaoId?: string;
  participanteId?: string;
  status?: Tela["status"];
  aoVoltar: () => void;
};

export function TelaSaida({ sessaoId, participanteId, status, aoVoltar }: Props) {
  const sairParaPainel = useSairParaPainel();
  const [senha, setSenha] = useState("");
  const [ocupado, setOcupado] = useState(false);
  const [erro, setErro] = useState<string | null>(null);
  const destino = participanteId ? `/painel/participantes/${participanteId}` : "/painel";
  const aberta = sessaoId !== undefined && (status === "em_andamento" || status === "pausada");

  /** Confere a senha, executa a ação (se houver) e vai ao painel. */
  async function sair(acao?: () => Promise<unknown>) {
    if (!senha) {
      setErro("Digite a senha.");
      return;
    }
    setOcupado(true);
    setErro(null);
    try {
      await Api.confirmarSenha(senha);
      if (acao) await acao();
      sairParaPainel(destino);
    } catch (falha) {
      setErro(comoErroApi(falha).message);
      setSenha("");
      setOcupado(false);
    }
  }

  const principal = aberta
    ? { rotulo: "Encerrar sessão", aoAcionar: () => void sair(() => Api.encerrarSessao(sessaoId)) }
    : { rotulo: "Ir ao painel", aoAcionar: () => void sair() };

  function aoEnviar(evento: FormEvent) {
    // Enter no campo de senha = ação principal.
    evento.preventDefault();
    principal.aoAcionar();
  }

  return (
    <LayoutTarefa
      topo={<RotuloTopo texto="Área do profissional" />}
      instrucao="Saída do profissional."
      acaoPrincipal={{ ...principal, desabilitada: ocupado }}
      acaoSecundaria={{ rotulo: "Voltar para a sessão", aoAcionar: aoVoltar, desabilitada: ocupado }}
    >
      <form onSubmit={aoEnviar} className="flex max-w-md flex-col gap-5">
        <label className="flex flex-col gap-2">
          <span className="text-apoio font-bold">Senha do profissional</span>
          <input
            name="senha"
            type="password"
            autoComplete="current-password"
            value={senha}
            onChange={(e) => setSenha(e.target.value)}
            disabled={ocupado}
            className={CAMPO}
          />
        </label>
        {erro ? <Alerta>{erro}</Alerta> : null}
        <p className="text-apoio text-texto-suave">
          {aberta
            ? "Encerrar finaliza a sessão; a próxima começa a trilha do início. Pausar guarda a tela atual para retomar depois."
            : status === "encerrada"
              ? "Esta sessão já foi encerrada."
              : "A sessão não abriu."}
        </p>
        {aberta && status === "em_andamento" ? (
          <button
            type="button"
            disabled={ocupado}
            onClick={() => void sair(() => Api.pausarSessao(sessaoId))}
            className={LINK_ACAO}
          >
            Pausar e ir ao painel
          </button>
        ) : null}
        {aberta && status === "pausada" ? (
          <button
            type="button"
            disabled={ocupado}
            onClick={() => void sair()}
            className={LINK_ACAO}
          >
            Ir ao painel sem encerrar
          </button>
        ) : null}
      </form>
    </LayoutTarefa>
  );
}
