"use client";

/**
 * Provedor das configurações sensoriais.
 *
 * Recebe as preferências do participante, transforma em tokens e:
 * - aplica as variáveis CSS (--ts-*) no elemento raiz da área, então cor, contraste,
 *   tamanho de texto e duração de animação mudam em TODOS os componentes de uma vez;
 * - entrega os tokens que o JavaScript precisa (som, ritmo, recompensa) pelo useTokens().
 *
 * Os componentes não recebem cor, duração ou volume por props: eles usam os tokens.
 */
import {
  createContext,
  useContext,
  useMemo,
  useSyncExternalStore,
  type CSSProperties,
  type ReactNode,
} from "react";

import { resolverTokens, variaveisCss, type Preferencias, type Tokens } from "./tokens";

const ContextoSensorial = createContext<Tokens | null>(null);

const CONSULTA_MENOS_MOVIMENTO = "(prefers-reduced-motion: reduce)";

function assinarMenosMovimento(aoMudar: () => void) {
  const consulta = window.matchMedia(CONSULTA_MENOS_MOVIMENTO);
  consulta.addEventListener("change", aoMudar);
  return () => consulta.removeEventListener("change", aoMudar);
}

/** Preferência do sistema operacional por menos movimento (o mais restritivo vence). */
function usePrefereMenosMovimento(): boolean {
  return useSyncExternalStore(
    assinarMenosMovimento,
    () => window.matchMedia(CONSULTA_MENOS_MOVIMENTO).matches,
    // No servidor não dá para saber. A regra @media do globals.css cobre a primeira tela.
    () => false,
  );
}

type Props = {
  preferencias: Preferencias;
  children: ReactNode;
  className?: string;
};

export function ProvedorSensorial({ preferencias, children, className }: Props) {
  const menosMovimento = usePrefereMenosMovimento();
  const tokens = useMemo(
    () => resolverTokens(preferencias, menosMovimento),
    [preferencias, menosMovimento],
  );
  return (
    <ContextoSensorial value={tokens}>
      <div
        data-ts-sensorial=""
        style={variaveisCss(tokens) as CSSProperties}
        className={className}
      >
        {children}
      </div>
    </ContextoSensorial>
  );
}

export function useTokens(): Tokens {
  const tokens = useContext(ContextoSensorial);
  if (!tokens) throw new Error("useTokens() precisa estar dentro de <ProvedorSensorial>.");
  return tokens;
}
