"use client";

/** Cabeçalho das páginas de um participante: voltar, código, página atual e abas. */
import Link from "next/link";
import type { ReactNode } from "react";

import type { Participante } from "@/lib/api";

const PAGINAS = [
  { chave: "progresso", rotulo: "Progresso", sufixo: "" },
  { chave: "configuracoes", rotulo: "Configurações", sufixo: "/configuracoes" },
] as const;

export function CabecalhoParticipante({
  participante,
  pagina,
  acoes,
}: {
  participante: Participante;
  pagina: (typeof PAGINAS)[number]["chave"];
  acoes?: ReactNode;
}) {
  const titulo = PAGINAS.find((p) => p.chave === pagina)!.rotulo;
  return (
    <div className="flex flex-col gap-4">
      <Link
        href="/painel"
        className="foco-visivel inline-flex min-h-11 items-center self-start rounded-controle px-1 text-texto-suave underline hover:text-texto"
      >
        Voltar para a lista
      </Link>
      <div className="flex flex-wrap items-start justify-between gap-4">
        <h1 className="text-titulo font-bold">
          {participante.codigo} · {titulo}
          {participante.ativo ? "" : " (arquivado)"}
        </h1>
        {acoes}
      </div>
      <nav aria-label="Páginas do participante" className="flex gap-6 border-b border-divisoria">
        {PAGINAS.map((p) => {
          const atual = p.chave === pagina;
          return (
            <Link
              key={p.chave}
              href={`/painel/participantes/${participante.id}${p.sufixo}`}
              aria-current={atual ? "page" : undefined}
              className={`foco-visivel -mb-px inline-flex min-h-11 items-center border-b-4 border-solid px-1 ${
                atual ? "border-primaria font-bold text-texto" : "border-transparent text-texto-suave hover:text-texto"
              }`}
            >
              {p.rotulo}
            </Link>
          );
        })}
      </nav>
    </div>
  );
}
