"use client";

/**
 * Modo participante: a interface da trilha (separada do painel, mas no mesmo app).
 *
 * 1. Carrega a sessão, as preferências DO PARTICIPANTE e a tela atual (quem decide é o
 *    servidor, em backend/app/fluxo.py).
 * 2. Aplica o ProvedorSensorial com as preferências: daqui para frente, cor, contraste,
 *    tamanho de texto, animação e som seguem a configuração dele.
 * 3. Cada ação do participante vai para o servidor e volta com a tela nova. Nada anda
 *    sozinho, e toda troca de tela passa pela tela da trilha, que avisa antes.
 *    Recarregar a página volta exatamente para a mesma tela.
 *
 * O profissional sai pelo link discreto "Encerrar", no rodapé de toda tela, que pede a
 * senha (SaidaProfissional.tsx). Nenhuma tela do participante leva direto para o painel.
 */
import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";

import { LayoutTarefa, RodapeTarefa } from "@/componentes/LayoutTarefa";
import { Api, comoErroApi, type Marcador, type NomeTela, type Sentimento, type Tela } from "@/lib/api";
import { useRecurso } from "@/lib/useRecurso";
import { ProvedorSensorial } from "@/sensorial/ProvedorSensorial";
import { PERFIL_PAINEL } from "@/sensorial/tokens";
import { useSom } from "@/sensorial/useSom";

import { cancelarLeitura, ProvedorLeitura } from "./Leitura";
import { LinkEncerrar, TelaSaida } from "./SaidaProfissional";

type Acoes = {
  registrarEstado: (resposta: Sentimento) => void;
  pularEstado: () => void;
  escolherMarcador: (marcador: Marcador) => void;
  avancar: (de: NomeTela) => void;
  responder: (itemId: string, resposta: number) => void;
};

type ContextoFluxo = {
  tela: Tela;
  /** Uma ação em andamento: os botões ficam travados (sem clique duplo). */
  ocupado: boolean;
  /** Falha de conexão ou do servidor ao executar a última ação. */
  falha: string | null;
  acoes: Acoes;
};

const Contexto = createContext<ContextoFluxo | null>(null);

export function useFluxo(): ContextoFluxo {
  const contexto = useContext(Contexto);
  if (!contexto) throw new Error("useFluxo() precisa estar dentro do ModoParticipante.");
  return contexto;
}

const CLASSES_RAIZ = "min-h-dvh bg-fundo font-sans text-corpo text-texto";

/** Qual tela é (troca de tela = outra tela ou outra pergunta). */
function identidade(tela: Tela): string {
  return tela.tela === "item" ? `item:${tela.item.id}` : tela.tela;
}

export function ModoParticipante({ sessaoId, children }: { sessaoId: string; children: ReactNode }) {
  const { dados, erro, carregando } = useRecurso(`modo-participante:${sessaoId}`, async () => {
    const sessao = await Api.obterSessao(sessaoId);
    const [preferencias, tela] = await Promise.all([
      Api.lerPreferencias(sessao.participante_id),
      Api.obterTela(sessaoId),
    ]);
    return { sessao, preferencias, tela };
  });

  // Enquanto as preferências do participante não chegam, vale o perfil neutro do painel.
  return (
    <ProvedorSensorial preferencias={dados?.preferencias ?? PERFIL_PAINEL} className={CLASSES_RAIZ}>
      {carregando ? (
        <Aviso texto="Carregando." />
      ) : erro || !dados ? (
        <ErroAoAbrir detalhe={erro?.message} />
      ) : (
        // Leitura em voz alta: só se estiver ligada para este participante.
        <ProvedorLeitura ativa={dados.preferencias.leitura_voz}>
          <Fluxo
            sessaoId={sessaoId}
            participanteId={dados.sessao.participante_id}
            telaInicial={dados.tela}
          >
            {children}
          </Fluxo>
        </ProvedorLeitura>
      )}
    </ProvedorSensorial>
  );
}

function Fluxo({
  sessaoId,
  participanteId,
  telaInicial,
  children,
}: {
  sessaoId: string;
  participanteId: string;
  telaInicial: Tela;
  children: ReactNode;
}) {
  const [tela, setTela] = useState(telaInicial);
  const [ocupado, setOcupado] = useState(false);
  const [falha, setFalha] = useState<string | null>(null);
  const [saida, setSaida] = useState(false);
  const tocar = useSom();

  const executar = useCallback(async (acao: () => Promise<Tela>) => {
    setOcupado(true);
    setFalha(null);
    try {
      const nova = await acao();
      // O som suave (se ligado) só marca a troca de tela. Nenhum som no retorno, nem no
      // acerto nem no erro, para o som não virar prêmio.
      setTela((anterior) => {
        if (identidade(anterior) !== identidade(nova)) tocar("transicao");
        return nova;
      });
    } catch (e) {
      const erroApi = comoErroApi(e);
      setFalha(`${erroApi.message} Se continuar, chame o profissional.`);
      // A tela pode ter mudado em outra aba: busca a tela verdadeira.
      Api.obterTela(sessaoId).then(setTela, () => undefined);
    } finally {
      setOcupado(false);
    }
  }, [sessaoId, tocar]);

  const acoes = useMemo<Acoes>(
    () => ({
      registrarEstado: (resposta) => void executar(() => Api.registrarEstado(sessaoId, resposta)),
      pularEstado: () => void executar(() => Api.pularEstado(sessaoId)),
      escolherMarcador: (marcador) => void executar(() => Api.escolherMarcador(sessaoId, marcador)),
      avancar: (de) => void executar(() => Api.avancar(sessaoId, de)),
      responder: (itemId, resposta) => void executar(() => Api.responder(sessaoId, itemId, resposta)),
    }),
    [executar, sessaoId],
  );
  const valor = useMemo(() => ({ tela, ocupado, falha, acoes }), [tela, ocupado, falha, acoes]);

  // Trocar de tela (ou sair do modo participante) cancela qualquer leitura em voz alta.
  const telaVisivel = saida ? "saida" : identidade(tela);
  useEffect(() => {
    cancelarLeitura();
    return cancelarLeitura;
  }, [telaVisivel]);

  if (saida) {
    return (
      <TelaSaida
        sessaoId={sessaoId}
        participanteId={participanteId}
        status={tela.status}
        aoVoltar={() => setSaida(false)}
      />
    );
  }

  const concluida = tela.tela === "conclusao";
  let conteudo: ReactNode = children;
  if (tela.status === "pausada") {
    conteudo = <Aviso texto="Esta sessão está pausada. Chame o profissional." />;
  } else if (tela.status === "encerrada" && !concluida) {
    conteudo = <Aviso texto="Esta sessão foi encerrada. Chame o profissional." />;
  }

  return (
    <Contexto value={valor}>
      <RodapeTarefa value={<LinkEncerrar aoAcionar={() => setSaida(true)} />}>{conteudo}</RodapeTarefa>
    </Contexto>
  );
}

/** A sessão não abriu (sem conexão, sessão de outro profissional...). Só resta ir ao painel. */
function ErroAoAbrir({ detalhe }: { detalhe?: string }) {
  const [saida, setSaida] = useState(false);
  if (saida) return <TelaSaida aoVoltar={() => setSaida(false)} />;
  return (
    <RodapeTarefa value={<LinkEncerrar aoAcionar={() => setSaida(true)} />}>
      <Aviso texto="Não foi possível abrir a sessão. Chame o profissional." detalhe={detalhe} />
    </RodapeTarefa>
  );
}

function Aviso({ texto, detalhe }: { texto: string; detalhe?: string }) {
  return (
    <LayoutTarefa instrucao={texto}>
      {detalhe ? <p className="text-apoio text-texto-suave">{detalhe}</p> : null}
    </LayoutTarefa>
  );
}
