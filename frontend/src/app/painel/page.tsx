"use client";

/**
 * Lista de participantes. Cada um aparece só pelo código: nenhum nome, foto ou idade.
 * Sem comparação: a lista segue a ordem de cadastro e não ordena nem destaca desempenho.
 */
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";

import { Alerta } from "@/componentes/Alerta";
import { Botao } from "@/componentes/Botao";
import { CAMPO_PAINEL, CELULA } from "@/componentes/painel/Secao";
import { Api, comoErroApi, type Participante } from "@/lib/api";
import { data, posicaoNaTrilha, ROTULO_ETAPA_RETORNO } from "@/lib/formatar";
import { useRecurso } from "@/lib/useRecurso";

function etapas(p: Participante): string {
  const nome = (e: keyof typeof ROTULO_ETAPA_RETORNO | null | undefined) =>
    e ? ROTULO_ETAPA_RETORNO[e] : "—";
  return `${nome(p.etapas?.emocoes)} · ${nome(p.etapas?.civilidade)}`;
}

export default function ListaParticipantes() {
  const router = useRouter();
  const { dados, erro, carregando } = useRecurso("participantes", Api.listarParticipantes);
  const [busca, setBusca] = useState("");
  const [cadastrando, setCadastrando] = useState(false);
  const [falha, setFalha] = useState<string | null>(null);

  // Depois de cadastrar, abre direto a configuração do novo participante: o próximo passo
  // natural é ajustar os estímulos antes da primeira sessão.
  async function cadastrar() {
    setCadastrando(true);
    setFalha(null);
    try {
      const novo = await Api.criarParticipante();
      router.push(`/painel/participantes/${novo.id}/configuracoes`);
    } catch (e) {
      setFalha(comoErroApi(e).message);
      setCadastrando(false);
    }
  }

  const termo = busca.trim().toUpperCase().replaceAll(" ", "");
  const lista = (dados ?? []).filter((p) => p.codigo.replace("-", "").includes(termo.replace("-", "")));

  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <h1 className="text-titulo font-bold">Participantes</h1>
        <Botao onClick={cadastrar} disabled={cadastrando}>
          {cadastrando ? "Criando…" : "Novo participante"}
        </Botao>
      </div>

      <label className="flex max-w-md flex-col">
        <span className="sr-only">Buscar por código</span>
        <input
          type="search"
          placeholder="Buscar por código"
          value={busca}
          onChange={(e) => setBusca(e.target.value)}
          className={CAMPO_PAINEL}
        />
      </label>

      {falha ? <Alerta>{falha}</Alerta> : null}

      {carregando ? (
        <p className="text-texto-suave">Carregando.</p>
      ) : erro ? (
        <Alerta>{erro.message}</Alerta>
      ) : !dados?.length ? (
        <p className="text-texto-suave">Nenhum participante cadastrado.</p>
      ) : (
        <div className="relative overflow-x-auto rounded-cartao border border-divisoria bg-superficie">
          <table className="w-full min-w-2xl">
            <thead>
              <tr>
                {["Código", "Última sessão", "Posição na trilha", "Etapa de retorno (Emoções · Civilidade)"].map((t) => (
                  <th key={t} scope="col" className={`${CELULA} px-6 font-bold`}>
                    {t}
                  </th>
                ))}
                <th scope="col" className={CELULA}>
                  <span className="sr-only">Abrir</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {lista.length === 0 ? (
                <tr>
                  <td colSpan={5} className={`${CELULA} px-6 text-texto-suave`}>
                    Nenhum código encontrado.
                  </td>
                </tr>
              ) : (
                lista.map((p) => (
                  <tr key={p.id}>
                    <th scope="row" className={`${CELULA} px-6 font-bold tracking-wide`}>
                      {p.codigo}
                    </th>
                    <td className={`${CELULA} px-6`}>
                      {p.ultima_sessao_em ? data(p.ultima_sessao_em) : "Sem sessões"}
                    </td>
                    <td className={`${CELULA} px-6`}>{posicaoNaTrilha(p)}</td>
                    <td className={`${CELULA} px-6`}>{etapas(p)}</td>
                    <td className={`${CELULA} px-6 text-right`}>
                      <Link
                        href={`/painel/participantes/${p.id}`}
                        aria-label={`Abrir ${p.codigo}`}
                        className="foco-visivel inline-flex min-h-11 items-center rounded-controle px-1 font-bold text-primaria underline"
                      >
                        Abrir
                      </Link>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      )}
      <p className="text-apoio text-texto-suave">
        O código identifica o participante sem nenhum dado pessoal. Guarde a correspondência entre
        código e pessoa no prontuário, fora da plataforma.
      </p>
    </div>
  );
}
