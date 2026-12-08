import type { ReactNode } from "react";

/** Cartão do painel: fundo de superfície, contorno fino, sem sombra. */
export function Secao({
  titulo,
  descricao,
  faixa,
  children,
  className = "",
}: {
  titulo?: string;
  descricao?: string;
  /** Faixa de cor no topo (etapa de retorno de Emoções ou de Civilidade). */
  faixa?: "emocoes" | "civilidade";
  children: ReactNode;
  className?: string;
}) {
  return (
    <section
      className={`overflow-hidden rounded-cartao border border-divisoria bg-superficie ${className}`}
    >
      {faixa ? (
        <div aria-hidden className={`h-1.5 ${faixa === "emocoes" ? "bg-parada" : "bg-parada-etapa-b"}`} />
      ) : null}
      <div className="p-6">
        {titulo ? <h2 className="text-corpo font-bold">{titulo}</h2> : null}
        {descricao ? <p className="mt-1 text-apoio text-texto-suave">{descricao}</p> : null}
        <div className={titulo || descricao ? "mt-4" : ""}>{children}</div>
      </div>
    </section>
  );
}

/** Célula de tabela do painel. */
export const CELULA = "border-b border-divisoria px-3 py-3 text-left align-middle";
/** Campo de formulário do painel. */
export const CAMPO_PAINEL =
  "foco-visivel min-h-12 rounded-controle border-solid borda-controle border-borda bg-superficie px-4 text-apoio text-texto";
