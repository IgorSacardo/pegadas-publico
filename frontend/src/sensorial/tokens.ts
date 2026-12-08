/**
 * Tokens de design: o ÚNICO lugar com cores, contraste, animação, tamanho de texto e som.
 *
 * Caminho: preferências do participante (API) → resolverTokens() → variáveis CSS
 * (--ts-*) no elemento raiz da área → classes do Tailwind com nomes que dizem o uso
 * (bg-fundo, text-texto...), definidas em globals.css.
 *
 * A paleta padrão do Tailwind está DESLIGADA em globals.css: `bg-blue-500` nem existe.
 * Cor fora deste arquivo é erro, e o `npm run verificar:tokens` acusa.
 *
 * Detalhe técnico: este arquivo não pode importar valores (só `import type`), porque o
 * Node também lê ele direto em scripts/verificar-contraste.ts.
 */
import type { components } from "@/lib/api-esquema";

export type Preferencias = components["schemas"]["Preferencias"];
type Intensidade = Preferencias["intensidade"];

export type Paleta = {
  /** Fundo da tela inteira, liso (sem gradiente, textura ou sombra). */
  fundo: string;
  superficie: string;
  /** Borda de controles (campo, botão, resposta): contraste mínimo 3:1. */
  borda: string;
  /** Linhas de tabela e contorno de cartões do painel (decorativo, sem mínimo). */
  divisoria: string;
  texto: string;
  textoSuave: string;
  /** Ação principal (Continuar) e trecho de Emoções na barra e no mapa. */
  primaria: string;
  sobrePrimaria: string;
  primariaSuave: string;
  /** Indicador de foco do teclado. */
  foco: string;
  /** Retorno. A cor NUNCA é o único sinal: o texto sempre diz o resultado. */
  correto: string;
  corretoFundo: string;
  /** Pista e erro: azul acinzentado, não vermelho de alarme. Mesmo peso visual do acerto. */
  incorreto: string;
  incorretoFundo: string;
  /** Indisponível: Continuar antes da resposta e alternativa "Já tentada" (tracejados). */
  indisponivel: string;
  textoIndisponivel: string;
  /** Trechos da barra e paradas do mapa: Emoções (A) e Civilidade (B). */
  parada: string;
  paradaEtapaB: string;
};

/**
 * Paletas por intensidade: tons pastel tirados das ilustrações (bege, sálvia, azul
 * acinzentado). Na intensidade baixa, a saturação das cores de apoio cai pela metade, mas o
 * texto mantém o contraste. Todos os pares de texto passam de 4,5:1 (verificar:contraste).
 */
export const PALETAS: Record<Intensidade, Paleta> = {
  media: {
    fundo: "#F4F2EE",
    superficie: "#FFFFFF",
    borda: "#78807E",
    divisoria: "#DDD9D2",
    texto: "#1F2A29",
    textoSuave: "#4A5654",
    primaria: "#2F6B6A",
    sobrePrimaria: "#FFFFFF",
    primariaSuave: "#DCE8E6",
    foco: "#1F3A5F",
    correto: "#2A482D",
    corretoFundo: "#E2EDDE",
    incorreto: "#2F3F5D",
    incorretoFundo: "#E4E9F1",
    indisponivel: "#ECEAE5",
    textoIndisponivel: "#585F5E",
    parada: "#2F6B6A",
    paradaEtapaB: "#5B5088",
  },
  baixa: {
    fundo: "#F3F2F0",
    superficie: "#FFFFFF",
    borda: "#7A7F7E",
    divisoria: "#DCDAD6",
    texto: "#222827",
    textoSuave: "#4E5554",
    primaria: "#4C6361",
    sobrePrimaria: "#FFFFFF",
    primariaSuave: "#E1E7E6",
    foco: "#2A3A50",
    correto: "#2F3C30",
    corretoFundo: "#E8ECE6",
    incorreto: "#383F4F",
    incorretoFundo: "#E9EBEE",
    indisponivel: "#EDECEA",
    textoIndisponivel: "#585D5D",
    parada: "#4C6361",
    paradaEtapaB: "#5C586C",
  },
};

/**
 * Alto contraste (desligado por padrão) substitui a paleta inteira: fundo branco, texto
 * preto, bordas de 3 px. "Sua resposta" ganha borda de 6 px, então o estado não depende
 * de cor.
 */
export const PALETA_ALTO_CONTRASTE: Paleta = {
  fundo: "#FFFFFF",
  superficie: "#FFFFFF",
  borda: "#000000",
  divisoria: "#000000",
  texto: "#000000",
  textoSuave: "#000000",
  primaria: "#0B3F3E",
  sobrePrimaria: "#FFFFFF",
  primariaSuave: "#FFFFFF",
  foco: "#000000",
  correto: "#000000",
  corretoFundo: "#FFFFFF",
  incorreto: "#000000",
  incorretoFundo: "#FFFFFF",
  indisponivel: "#EFEFEF",
  textoIndisponivel: "#1A1A1A",
  parada: "#0B3F3E",
  paradaEtapaB: "#2C2258",
};

/** Ampliado: +20% em toda a escala, e a pergunta não muda de lugar. */
const ESCALA_TEXTO: Record<Preferencias["tamanho_texto"], number> = {
  padrao: 1,
  ampliado: 1.2,
};

/**
 * Animações. "Reduzidas": só existem duas transições, a caixa de retorno aparecendo aos
 * poucos (150 ms) e o marcador deslizando para a próxima posição da barra (200 ms, sem
 * pulo). "Desligadas": nada se mexe, e a tela final fica igual.
 */
const ANIMACOES: Record<Preferencias["animacoes"], { duracaoMs: number; marcadorMs: number }> = {
  desligadas: { duracaoMs: 0, marcadorMs: 0 },
  reduzidas: { duracaoMs: 150, marcadorMs: 200 },
};

/** Espessura das bordas: no alto contraste, 3 px nos controles e 6 px em "Sua resposta". */
type Bordas = { controle: number; destaque: number; retorno: number };
const BORDAS: Bordas = { controle: 2, destaque: 2, retorno: 0 };
const BORDAS_ALTO_CONTRASTE: Bordas = { controle: 3, destaque: 6, retorno: 3 };

/**
 * Volume com teto baixo e fixo: com o som ligado, toca sempre nesse ganho (nenhum som pode
 * ser alto). O campo `volume` das preferências não é mais usado pela interface.
 */
const GANHO_SOM = 0.1;

export type Tokens = {
  cores: Paleta;
  bordas: Bordas;
  /** Saturação das ilustrações: na intensidade baixa, 50%. */
  saturacaoImagem: number;
  escalaTexto: number;
  animacao: { duracaoMs: number; marcadorMs: number };
  som: { ativo: boolean; ganho: number };
};

/**
 * Transforma as preferências em tokens.
 * @param sistemaPedeMenosMovimento preferência do sistema operacional. Vale o mais
 *   restritivo: se o sistema pede menos movimento, não tem animação.
 */
export function resolverTokens(p: Preferencias, sistemaPedeMenosMovimento = false): Tokens {
  const somAtivo = p.som_ativo;
  return {
    cores: p.alto_contraste ? PALETA_ALTO_CONTRASTE : PALETAS[p.intensidade],
    bordas: p.alto_contraste ? BORDAS_ALTO_CONTRASTE : BORDAS,
    saturacaoImagem: p.intensidade === "baixa" ? 0.5 : 1,
    escalaTexto: ESCALA_TEXTO[p.tamanho_texto],
    animacao: sistemaPedeMenosMovimento ? ANIMACOES.desligadas : ANIMACOES[p.animacoes],
    som: { ativo: somAtivo, ganho: somAtivo ? GANHO_SOM : 0 },
  };
}

/** Tokens → variáveis CSS no elemento raiz (o globals.css usa elas). */
export function variaveisCss(t: Tokens): Record<`--ts-${string}`, string> {
  const c = t.cores;
  return {
    "--ts-cor-fundo": c.fundo,
    "--ts-cor-superficie": c.superficie,
    "--ts-cor-borda": c.borda,
    "--ts-cor-divisoria": c.divisoria,
    "--ts-cor-texto": c.texto,
    "--ts-cor-texto-suave": c.textoSuave,
    "--ts-cor-primaria": c.primaria,
    "--ts-cor-sobre-primaria": c.sobrePrimaria,
    "--ts-cor-primaria-suave": c.primariaSuave,
    "--ts-cor-foco": c.foco,
    "--ts-cor-correto": c.correto,
    "--ts-cor-correto-fundo": c.corretoFundo,
    "--ts-cor-incorreto": c.incorreto,
    "--ts-cor-incorreto-fundo": c.incorretoFundo,
    "--ts-cor-indisponivel": c.indisponivel,
    "--ts-cor-texto-indisponivel": c.textoIndisponivel,
    "--ts-cor-parada": c.parada,
    "--ts-cor-parada-etapa-b": c.paradaEtapaB,
    "--ts-borda-controle": `${t.bordas.controle}px`,
    "--ts-borda-destaque": `${t.bordas.destaque}px`,
    "--ts-borda-retorno": `${t.bordas.retorno}px`,
    "--ts-escala-texto": String(t.escalaTexto),
    "--ts-saturacao-imagem": String(t.saturacaoImagem),
    "--ts-duracao-transicao": `${t.animacao.duracaoMs}ms`,
    "--ts-duracao-marcador": `${t.animacao.marcadorMs}ms`,
  };
}

/**
 * Perfil fixo da tela do PROFISSIONAL (painel, login): a paleta média, com a mesma cara
 * da do participante. Não é o padrão do participante: esse vem do banco e é o mais calmo
 * (intensidade baixa, sem animação, sem som).
 */
export const PERFIL_PAINEL: Preferencias = {
  intensidade: "media",
  animacoes: "desligadas",
  alto_contraste: false,
  tamanho_texto: "padrao",
  som_ativo: false,
  volume: 0,
  ritmo: "direto",
  leitura_voz: false,
  marcador: "pegada",
  limite_consolidacao: 3,
  limite_manutencao: 5,
};
