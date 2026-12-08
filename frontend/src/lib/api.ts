/**
 * Cliente da API. O navegador chama /api/* NO PRÓPRIO DOMÍNIO, e o Next.js repassa para o
 * FastAPI (next.config.ts). Os tipos vêm do contrato OpenAPI (api-esquema.d.ts, gerado com
 * `npm run gerar:tipos`. Não edite esse arquivo na mão).
 */
import type { components } from "./api-esquema";

type Esquemas = components["schemas"];
export type Profissional = Esquemas["ProfissionalSaida"];
export type Participante = Esquemas["ParticipanteSaida"];
export type Preferencias = Esquemas["Preferencias"];
export type Sessao = Esquemas["SessaoSaida"];
export type Progresso = Esquemas["ProgressoParticipante"];
export type TentativaDetalhe = Esquemas["TentativaDetalhe"];
export type Marcador = Esquemas["Marcador"];
export type Atividade = Esquemas["Atividade"];
export type EtapaRetorno = Esquemas["EtapaRetorno"];
export type Sentimento = Esquemas["Sentimento"];
export type RegistroEstado = Esquemas["RegistroEstadoSaida"];

/** Tela do modo participante, decidida pelo servidor (backend/app/fluxo.py). */
export type Tela =
  | Esquemas["TelaEstado"]
  | Esquemas["TelaMarcador"]
  | Esquemas["TelaTrilha"]
  | Esquemas["TelaItem"]
  | Esquemas["TelaAviso"]
  | Esquemas["TelaResumo"]
  | Esquemas["TelaConclusao"];
export type NomeTela = Tela["tela"];
export type SituacaoTrilha = Esquemas["SituacaoTrilha"];

export class ErroApi extends Error {
  readonly status: number;
  /** Presente no 409 de "já existe sessão aberta": qual sessão retomar. */
  readonly sessaoId?: string;

  constructor(status: number, mensagem: string, sessaoId?: string) {
    super(mensagem);
    this.status = status;
    this.sessaoId = sessaoId;
  }
}

type Metodo = "GET" | "POST" | "PUT" | "PATCH" | "DELETE";

function extrairErro(dados: unknown, status: number): { mensagem: string; sessaoId?: string } {
  const detalhe = (dados as { detail?: unknown } | null)?.detail;
  if (detalhe && typeof detalhe === "object" && "mensagem" in detalhe) {
    const d = detalhe as { mensagem: string; sessao_id?: string };
    return { mensagem: d.mensagem, sessaoId: d.sessao_id };
  }
  if (Array.isArray(detalhe)) return { mensagem: "Os dados enviados estão fora do formato esperado." };
  if (status >= 500) return { mensagem: "O servidor teve um problema. Tente de novo." };
  return { mensagem: "Não foi possível concluir a ação." };
}

async function api<T>(metodo: Metodo, caminho: `/${string}`, corpo?: unknown): Promise<T> {
  let resposta: Response;
  try {
    resposta = await fetch(`/api${caminho}`, {
      method: metodo,
      headers: corpo === undefined ? undefined : { "Content-Type": "application/json" },
      body: corpo === undefined ? undefined : JSON.stringify(corpo),
      credentials: "same-origin",
      cache: "no-store",
    });
  } catch {
    throw new ErroApi(0, "Sem conexão com o servidor. Confira a internet e tente de novo.");
  }
  if (resposta.status === 204) return undefined as T;
  const dados: unknown = await resposta.json().catch(() => null);
  if (!resposta.ok) {
    const { mensagem, sessaoId } = extrairErro(dados, resposta.status);
    throw new ErroApi(resposta.status, mensagem, sessaoId);
  }
  return dados as T;
}

export function comoErroApi(erro: unknown): ErroApi {
  return erro instanceof ErroApi ? erro : new ErroApi(0, "Erro inesperado. Tente de novo.");
}

export const Api = {
  entrar: (email: string, senha: string) =>
    api<Profissional>("POST", "/autenticacao/entrar", { email, senha }),
  sair: () => api<void>("POST", "/autenticacao/sair"),
  eu: () => api<Profissional>("GET", "/autenticacao/eu"),
  /** Senha do profissional logado, pedida antes de sair do modo participante. */
  confirmarSenha: (senha: string) => api<void>("POST", "/autenticacao/confirmar-senha", { senha }),

  listarParticipantes: () => api<Participante[]>("GET", "/participantes"),
  criarParticipante: () => api<Participante>("POST", "/participantes", {}),
  obterParticipante: (id: string) => api<Participante>("GET", `/participantes/${id}`),
  arquivarParticipante: (id: string, ativo: boolean) =>
    api<Participante>("PATCH", `/participantes/${id}`, { ativo }),
  excluirParticipante: (id: string) => api<void>("DELETE", `/participantes/${id}`),

  lerPreferencias: (id: string) => api<Preferencias>("GET", `/participantes/${id}/preferencias`),
  gravarPreferencias: (id: string, preferencias: Preferencias) =>
    api<Preferencias>("PUT", `/participantes/${id}/preferencias`, preferencias),

  iniciarSessao: (participanteId: string) =>
    api<Sessao>("POST", `/participantes/${participanteId}/sessoes`),
  obterSessao: (id: string) => api<Sessao>("GET", `/sessoes/${id}`),
  retomarSessao: (id: string) => api<Sessao>("POST", `/sessoes/${id}/retomar`),
  pausarSessao: (id: string) => api<Sessao>("POST", `/sessoes/${id}/pausar`),
  encerrarSessao: (id: string) => api<Sessao>("POST", `/sessoes/${id}/encerrar`),
  listarSessoes: (participanteId: string) =>
    api<Sessao[]>("GET", `/participantes/${participanteId}/sessoes`),
  /** Observação do profissional sobre como o participante estava na sessão. null apaga. */
  registrarObservacao: (sessaoId: string, observacao: Sentimento | null) =>
    api<RegistroEstado>("PUT", `/sessoes/${sessaoId}/observacao`, {
      observacao_profissional: observacao,
    }),

  // Modo participante: cada ação devolve a nova tela.
  obterTela: (sessaoId: string) => api<Tela>("GET", `/sessoes/${sessaoId}/tela`),
  registrarEstado: (sessaoId: string, resposta: Sentimento) =>
    api<Tela>("POST", `/sessoes/${sessaoId}/estado`, { resposta }),
  pularEstado: (sessaoId: string) => api<Tela>("POST", `/sessoes/${sessaoId}/estado/pular`),
  escolherMarcador: (sessaoId: string, marcador: Marcador) =>
    api<Tela>("POST", `/sessoes/${sessaoId}/marcador`, { marcador }),
  avancar: (sessaoId: string, de: NomeTela) =>
    api<Tela>("POST", `/sessoes/${sessaoId}/avancar`, { de }),
  responder: (sessaoId: string, itemId: string, resposta: number) =>
    api<Tela>("POST", `/sessoes/${sessaoId}/respostas`, { item_id: itemId, resposta }),

  obterProgresso: (participanteId: string) =>
    api<Progresso>("GET", `/participantes/${participanteId}/progresso`),
  listarTentativas: (participanteId: string, limite = 20) =>
    api<TentativaDetalhe[]>("GET", `/participantes/${participanteId}/tentativas?limite=${limite}`),
};
