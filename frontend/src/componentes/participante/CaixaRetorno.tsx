import { BotaoOuvir } from "./Leitura";

/**
 * Caixa de retorno. Ocupa uma área fixa de 150 px, mesmo vazia, então nada muda de lugar
 * quando ela aparece. Acerto em sálvia, pista e erro em azul acinzentado, com o mesmo peso
 * visual. Sem ícone de X, sem vermelho, sem tremor: a caixa só informa. Com as animações
 * reduzidas, ela aparece aos poucos (150 ms). Com a leitura em voz alta ligada, o "Ouvir"
 * fica ao lado da caixa (no retorno mínimo não tem texto, e o botão não aparece).
 */
export function CaixaRetorno({
  linhas,
  acertou,
  chave,
}: {
  linhas: string[];
  acertou: boolean;
  /** Muda a cada tentativa, para a caixa aparecer de novo. */
  chave?: string;
}) {
  return (
    <div className="flex items-start gap-4">
      {/* Na vertical, a imagem fica com a altura que sobra, por isso a caixa já tem espaço
          para o retorno mais longo do conteúdo (4 linhas, com texto padrão ou ampliado): a
          imagem e as respostas não mudam quando o retorno aparece. Na horizontal, a caixa
          fica abaixo das respostas e não empurra nada. */}
      <div aria-live="polite" className="min-h-[calc(2.5rem+6px+4lh)] min-w-0 flex-1 text-corpo lg:min-h-37.5">
      {linhas.length > 0 ? (
        <div
          key={chave}
          className={`aparecer flex flex-col gap-2 rounded-controle borda-retorno border-texto px-6 py-5 text-corpo ${
            acertou ? "bg-correto-fundo text-correto" : "bg-incorreto-fundo text-incorreto"
          }`}
        >
          {linhas.map((linha) => (
            <p key={linha}>{linha}</p>
          ))}
        </div>
      ) : null}
      </div>
      <BotaoOuvir texto={linhas.length > 0 ? linhas.join(" ") : null} rotulo="retorno" />
    </div>
  );
}
