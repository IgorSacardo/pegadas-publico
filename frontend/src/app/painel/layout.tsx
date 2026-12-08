"use client";

/** Painel do profissional: uma interface só dele, separada da usada nas atividades. */
import { useRouter } from "next/navigation";
import { useEffect } from "react";

import { Alerta } from "@/componentes/Alerta";
import { Botao } from "@/componentes/Botao";
import { Api } from "@/lib/api";
import { useRecurso } from "@/lib/useRecurso";

export default function LayoutPainel({ children }: LayoutProps<"/painel">) {
  const router = useRouter();
  const { dados: profissional, erro } = useRecurso("profissional-logado", Api.eu);

  useEffect(() => {
    if (erro?.status === 401) router.replace("/entrar");
  }, [erro, router]);

  async function sair() {
    await Api.sair().catch(() => undefined);
    router.replace("/entrar");
  }

  return (
    <div className="min-h-dvh text-apoio">
      <header className="border-b border-divisoria bg-superficie">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-6 py-4 sm:px-10">
          <p className="flex flex-wrap items-baseline gap-x-3">
            <span className="text-corpo font-bold">Pegadas</span>
            <span className="text-apoio text-texto-suave">Painel do profissional</span>
          </p>
          {profissional ? (
            <div className="flex items-center gap-5">
              <span className="text-apoio text-texto-suave">{profissional.nome}</span>
              <Botao variante="secundaria" onClick={sair}>
                Sair
              </Botao>
            </div>
          ) : null}
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-6 py-8 sm:px-10">
        {erro && erro.status !== 401 ? <Alerta>{erro.message}</Alerta> : children}
      </main>
    </div>
  );
}
