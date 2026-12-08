import type { Participante, Sessao } from "./api";

const DATA_HORA = new Intl.DateTimeFormat("pt-BR", { dateStyle: "short", timeStyle: "short" });
const DATA = new Intl.DateTimeFormat("pt-BR", { dateStyle: "short" });

export function dataHora(iso: string): string {
  return DATA_HORA.format(new Date(iso));
}

export function data(iso: string): string {
  return DATA.format(new Date(iso));
}

export const ROTULO_STATUS_SESSAO = {
  em_andamento: "em andamento",
  pausada: "pausada",
  encerrada: "encerrada",
} as const;

export const ROTULO_ATIVIDADE = {
  emocoes: "Reconhecimento de emoções",
  civilidade: "Civilidade",
} as const;

/** Nome curto, o mesmo que o participante vê na barra e no mapa. */
export const NOME_ATIVIDADE = {
  emocoes: "Emoções",
  civilidade: "Civilidade",
} as const;

/** O efeito de cada etapa de retorno na tela do participante. */
export const RETORNO_CURTO = {
  aprendizagem: "retorno completo",
  consolidacao: "retorno breve",
  manutencao: "retorno mínimo",
} as const;

/** Onde a última sessão parou, para a lista do painel. */
export function posicaoNaTrilha(p: Participante): string {
  const posicao = p.posicao_trilha;
  if (!posicao) return "Não iniciada";
  if (posicao.concluida) return "Trilha concluída";
  if (!posicao.nome_etapa) return "Início da trilha";
  return `${posicao.nome_etapa}, ${posicao.numero} de ${posicao.total}`;
}

/** Situação de uma sessão: "Trilha concluída", "Pausada em E5", "Em andamento no início". */
export function situacaoDaSessao(s: Sessao): string {
  if (s.concluida) return "Trilha concluída";
  const status = { em_andamento: "Em andamento", pausada: "Pausada", encerrada: "Encerrada" }[
    s.status
  ];
  return s.item_atual_codigo ? `${status} em ${s.item_atual_codigo}` : `${status} no início`;
}

export const ROTULO_ETAPA_RETORNO = {
  aprendizagem: "Aprendizagem",
  consolidacao: "Consolidação",
  manutencao: "Manutenção",
} as const;

/** O que o participante recebe depois de um acerto em cada etapa (texto para o painel). */
export const RETORNO_DA_ETAPA = {
  aprendizagem: "explicação completa",
  consolidacao: "confirmação e pista",
  manutencao: "só o marcador anda na trilha",
} as const;

/** As seis opções do "como você está", sempre nessa ordem. */
export const ROTULO_SENTIMENTO = {
  alegre: "Alegre",
  triste: "Triste",
  com_raiva: "Com raiva",
  com_medo: "Com medo",
  calmo: "Calmo",
  nao_sei: "Não sei",
} as const;

export const ROTULO_MARCADOR = {
  pegada: "Pegada",
  folha: "Folha",
  pedrinha: "Pedrinha",
} as const;

export const IMAGEM_MARCADOR = {
  pegada: "/estimulos/M1.png",
  folha: "/estimulos/M2.png",
  pedrinha: "/estimulos/M3.png",
} as const;
