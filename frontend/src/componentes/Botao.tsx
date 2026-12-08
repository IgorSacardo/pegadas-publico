import type { ButtonHTMLAttributes } from "react";

/**
 * O único botão do app: mesma cara e mesmo comportamento em todas as telas.
 *
 * - "principal" (Continuar, Entrar, Salvar): preenchido com a cor de ação;
 * - "secundaria": fundo de superfície e borda;
 * - indisponível: tracejado, no MESMO lugar e do mesmo tamanho (nunca some da tela).
 * - tamanho "tarefa" (telas do participante): 60 px de altura e 220 px de largura mínima;
 *   "painel": 48 px de altura.
 * Sem hover chamativo: o hover só escurece a borda.
 */
type Props = ButtonHTMLAttributes<HTMLButtonElement> & {
  variante?: "principal" | "secundaria";
  tamanho?: "tarefa" | "painel";
};

const ESTILOS = {
  principal:
    "bg-primaria text-sobre-primaria border-primaria hover:border-texto disabled:bg-indisponivel disabled:text-texto-indisponivel disabled:border-borda disabled:border-dashed",
  secundaria:
    "bg-superficie text-texto border-borda hover:border-texto disabled:bg-indisponivel disabled:text-texto-indisponivel disabled:border-dashed",
} as const;

const TAMANHOS = {
  // 220 × 60 px. No celular a largura mínima diminui para caber ao lado dos links do rodapé.
  tarefa: "min-h-15 min-w-36 px-6 text-resposta sm:min-w-55 sm:px-8",
  painel: "min-h-12 px-5 text-apoio",
} as const;

export function Botao({ variante = "principal", tamanho = "painel", className = "", ...props }: Props) {
  return (
    <button
      type="button"
      className={`foco-visivel inline-flex cursor-pointer items-center justify-center rounded-controle border-solid borda-controle font-bold disabled:cursor-not-allowed ${TAMANHOS[tamanho]} ${ESTILOS[variante]} ${className}`}
      {...props}
    />
  );
}
