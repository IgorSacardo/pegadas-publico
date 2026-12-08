import type { SituacaoTrilha } from "@/lib/api";

import { Marcador } from "./Marcador";
import { CAMINHO, LARGURA_MAPA, ALTURA_MAPA, LUGAR_ROTULO_ETAPA, LUGAR_SEPARACAO, POSICOES } from "./paradas";

/**
 * A trilha: um caminho desenhado em SVG, nas cores dos tokens, sobre fundo liso, com as 14
 * paradas por cima. Sem paisagem: o mapa segue o mesmo visual das outras telas. A imagem T1
 * continua no repositório, mas não é usada.
 *
 * - Emoções (Etapa A) = paradas redondas; Civilidade (Etapa B) = paradas quadradas, com
 *   outra cor. A forma separa as etapas até para quem não diferencia as cores.
 * - Numeração seguida de 1 a 14, e um tracejado marca a passagem de Emoções para Civilidade.
 * - Parada concluída: preenchida. Próxima parada: borda grossa.
 * - O marcador fica na posição atual, sem animação: o mapa só aparece nas viradas, e as
 *   únicas transições da interface são a caixa de retorno e o marcador na barra.
 */
export function Trilha({ trilha }: { trilha: SituacaoTrilha }) {
  const { paradas, posicao, marcador } = trilha;
  const descricao =
    `Trilha com ${paradas.length} paradas. ` +
    `${posicao} de ${paradas.length} concluídas. O marcador está ` +
    (posicao === 0 ? "no início do caminho." : `na parada ${posicao}.`);

  return (
    <figure className="relative mx-auto aspect-[1376/768] w-full max-w-3xl rounded-cartao border border-divisoria bg-superficie">
      {/* Um traço só, passando pelo início e pelas 14 paradas (posições de `paradas.ts`). */}
      <svg
        aria-hidden
        viewBox={`0 0 ${LARGURA_MAPA} ${ALTURA_MAPA}`}
        preserveAspectRatio="none"
        className="absolute inset-0 size-full"
      >
        <path
          d={CAMINHO}
          fill="none"
          strokeWidth={34}
          strokeLinecap="round"
          strokeLinejoin="round"
          className="stroke-divisoria"
        />
      </svg>
      <figcaption className="sr-only">{descricao}</figcaption>

      {(["A", "B"] as const).map((etapa) => (
        <span
          key={etapa}
          aria-hidden
          className={`absolute ${LUGAR_ROTULO_ETAPA[etapa]} -translate-x-1/2 -translate-y-1/2 rounded-controle border-solid borda-controle bg-superficie px-2 py-1 text-apoio font-bold ${
            etapa === "A" ? "border-parada text-parada" : "border-parada-etapa-b text-parada-etapa-b"
          }`}
        >
          {paradas.find((p) => p.etapa_trilha === etapa)?.nome_etapa}
        </span>
      ))}
      <span
        aria-hidden
        className={`absolute ${LUGAR_SEPARACAO} w-[8%] -translate-x-1/2 -translate-y-1/2 -rotate-12 border-t-4 border-dashed border-texto`}
      />

      {paradas.map((parada, i) => {
        const etapaA = parada.etapa_trilha === "A";
        const proxima = i === posicao;
        const cor = etapaA ? "border-parada" : "border-parada-etapa-b";
        const preenchida = parada.concluida
          ? `${etapaA ? "bg-parada" : "bg-parada-etapa-b"} text-sobre-primaria`
          : "bg-superficie text-texto";
        return (
          <span
            key={parada.codigo}
            aria-hidden
            className={`absolute ${POSICOES[i + 1]!.lugar} flex aspect-square w-[4.2%] -translate-x-1/2 -translate-y-1/2 items-center justify-center ${
              etapaA ? "rounded-full" : "rounded-controle"
            } border-solid ${proxima ? "border-4" : "borda-controle"} ${cor} ${preenchida}`}
          >
            <span className="hidden text-numero-parada font-bold sm:inline">{i + 1}</span>
          </span>
        );
      })}

      <span
        className={`absolute ${POSICOES[posicao]!.lugar} w-[6%] -translate-x-1/2 -translate-y-[85%]`}
      >
        <Marcador marcador={marcador} />
      </span>
    </figure>
  );
}
