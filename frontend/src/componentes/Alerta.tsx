import type { ReactNode } from "react";

/** Mensagem de erro com o mesmo visual em toda a aplicação. */
export function Alerta({ children }: { children: ReactNode }) {
  return (
    <p role="alert" className="rounded-controle bg-incorreto-fundo px-4 py-3 text-incorreto">
      {children}
    </p>
  );
}
