"use client";

/**
 * Progresso, sempre de UM participante: não compara com ninguém, e esses números nunca
 * aparecem para o participante.
 *
 * - Etapa de retorno atual de cada atividade: o nome técnico e o que ela muda na tela do
 *   participante ("retorno completo", "breve", "mínimo").
 * - Desempenho por atividade e por tipo: respostas e "certas na 1ª" (a primeira resposta a
 *   cada item numa sessão é a que conta para o esvanecimento e para o resumo).
 * - Detalhes por item e últimas respostas ficam recolhidos, com "Mostrar"/"Ocultar".
 * - Participante sem nenhuma resposta: cada cartão diz só "Sem respostas ainda." (em vez de
 *   tabelas cheias de "0 de 0"). As tabelas aparecem a partir da primeira resposta.
 */
import { Alerta } from "@/componentes/Alerta";
import { Api, type Progresso } from "@/lib/api";
import { dataHora, NOME_ATIVIDADE, RETORNO_CURTO, ROTULO_ETAPA_RETORNO } from "@/lib/formatar";
import { useRecurso } from "@/lib/useRecurso";

import { CELULA, Secao } from "./Secao";

type Estado = Progresso["esvanecimento"][number];

function proximoPasso(e: Estado): string {
  if (e.etapa === "aprendizagem")
    return `Contagem ${e.contagem} de ${e.limite_consolidacao} para passar ao retorno breve.`;
  if (e.etapa === "consolidacao")
    return `Contagem ${e.contagem} de ${e.limite_manutencao} para passar ao retorno mínimo.`;
  return "Última etapa. Um erro volta para o retorno breve.";
}

/** Fração de certas na 1ª, desenhada em SVG (largura por atributo, cor por token). */
function Medidor({ certas, total, atividade }: { certas: number; total: number; atividade: Estado["atividade"] }) {
  const largura = total > 0 ? (certas / total) * 100 : 0;
  return (
    <svg aria-hidden viewBox="0 0 100 8" preserveAspectRatio="none" className="h-2 w-28 shrink-0">
      <rect width="100" height="8" rx="4" className="fill-indisponivel" />
      {largura > 0 ? (
        <rect
          width={largura}
          height="8"
          rx="4"
          className={atividade === "emocoes" ? "fill-parada" : "fill-parada-etapa-b"}
        />
      ) : null}
    </svg>
  );
}

export function ResumoProgresso({ participanteId, versao }: { participanteId: string; versao: string }) {
  const progresso = useRecurso(`progresso:${participanteId}:${versao}`, () =>
    Api.obterProgresso(participanteId),
  );
  const tentativas = useRecurso(`tentativas:${participanteId}:${versao}`, () =>
    Api.listarTentativas(participanteId, 10),
  );
  const erro = progresso.erro ?? tentativas.erro;
  if (erro) return <Alerta>{erro.message}</Alerta>;
  if (!progresso.dados || !tentativas.dados) return <p className="text-texto-suave">Carregando.</p>;
  const dados = progresso.dados;
  const semRespostas = dados.por_atividade.every((a) => a.respostas === 0);
  const vazio = <p className="text-texto-suave">Sem respostas ainda.</p>;

  return (
    <>
      <div className="grid gap-6 md:grid-cols-2">
        {dados.esvanecimento.map((e) => (
          <Secao key={e.atividade} faixa={e.atividade}>
            <p className="text-texto-suave">{NOME_ATIVIDADE[e.atividade]} · etapa de retorno atual</p>
            <p className="mt-1 text-resposta font-bold">
              {ROTULO_ETAPA_RETORNO[e.etapa]} · {RETORNO_CURTO[e.etapa]}
            </p>
            <p className="mt-1">{proximoPasso(e)}</p>
          </Secao>
        ))}
      </div>

      <div className="grid items-start gap-6 md:grid-cols-2">
        <Secao titulo="Desempenho por atividade">
          {semRespostas ? (
            vazio
          ) : (
            <table className="w-full">
              <thead>
                <tr>
                  {["Atividade", "Respostas", "Certas na 1ª"].map((t) => (
                    <th key={t} scope="col" className={`${CELULA} font-bold`}>
                      {t}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {dados.por_atividade.map((a) => (
                  <tr key={a.atividade}>
                    <th scope="row" className={`${CELULA} font-bold`}>
                      {NOME_ATIVIDADE[a.atividade]}
                    </th>
                    <td className={CELULA}>{a.respostas}</td>
                    <td className={CELULA}>
                      {a.acertos_na_primeira} de {a.primeiras_respostas}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </Secao>

        <Secao titulo="Desempenho por tipo">
          {semRespostas ? (
            vazio
          ) : (
            <table className="w-full">
              <thead>
                <tr>
                  {["Tipo", "Respostas", "Certas na 1ª"].map((t) => (
                    <th key={t} scope="col" className={`${CELULA} font-bold`}>
                      {t}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {dados.por_tipo.map((t) => (
                  <tr key={t.tipo}>
                    <th scope="row" className={`${CELULA} font-bold`}>
                      {t.rotulo}
                    </th>
                    <td className={CELULA}>{t.respostas}</td>
                    <td className={CELULA}>
                      <span className="flex items-center gap-3">
                        <Medidor certas={t.acertos_na_primeira} total={t.primeiras_respostas} atividade={t.atividade} />
                        {t.acertos_na_primeira} de {t.primeiras_respostas}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </Secao>
      </div>

      {semRespostas ? (
        <Secao titulo="Por item e últimas respostas">{vazio}</Secao>
      ) : (
        <Secao>
          {/* Recolhido, mas com sinal visível de que abre ("Mostrar"/"Ocultar"). O <summary> é
              focável e abre com Enter ou Espaço; o leitor de tela anuncia aberto/fechado. */}
          <details className="group">
            <summary className="foco-visivel flex min-h-11 cursor-pointer list-none items-center justify-between gap-4 rounded-controle px-1 font-bold [&::-webkit-details-marker]:hidden">
              <span>Por item e últimas respostas</span>
              <span aria-hidden className="text-apoio font-normal text-texto-suave underline">
                <span className="group-open:hidden">Mostrar</span>
                <span className="hidden group-open:inline">Ocultar</span>
              </span>
            </summary>
            <div className="mt-4 flex flex-col gap-8 overflow-x-auto">
              <table className="w-full">
                <caption className="pb-2 text-left font-bold">Por item</caption>
                <thead>
                  <tr>
                    {["Item", "Respostas", "Acertos", "Erros", "Certas na 1ª"].map((t) => (
                      <th key={t} scope="col" className={`${CELULA} font-bold`}>
                        {t}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {dados.por_item.map((i) => (
                    <tr key={i.codigo}>
                      <th scope="row" className={`${CELULA} font-bold`}>
                        {i.codigo}
                      </th>
                      <td className={CELULA}>{i.respostas}</td>
                      <td className={CELULA}>{i.acertos}</td>
                      <td className={CELULA}>{i.erros}</td>
                      <td className={CELULA}>
                        {i.acertos_na_primeira} de {i.primeiras_respostas}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <table className="w-full">
                <caption className="pb-2 text-left font-bold">Últimas respostas</caption>
                <thead>
                  <tr>
                    {["Quando", "Item", "Resposta", "Resultado", "Etapa de retorno"].map((t) => (
                      <th key={t} scope="col" className={`${CELULA} font-bold`}>
                        {t}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {tentativas.dados.length === 0 ? (
                    <tr>
                      <td colSpan={5} className={`${CELULA} text-texto-suave`}>
                        Nenhuma resposta registrada.
                      </td>
                    </tr>
                  ) : (
                    tentativas.dados.map((t) => (
                      <tr key={t.id}>
                        <td className={CELULA}>{dataHora(t.criado_em)}</td>
                        <td className={CELULA}>{t.codigo_item}</td>
                        <td className={CELULA}>{t.texto_resposta}</td>
                        <td className={CELULA}>
                          {t.acertou ? "Acerto" : "Erro"}
                          {t.primeira_resposta ? "" : " (nova tentativa)"}
                        </td>
                        <td className={CELULA}>{ROTULO_ETAPA_RETORNO[t.etapa_retorno]}</td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </details>
        </Secao>
      )}
    </>
  );
}
