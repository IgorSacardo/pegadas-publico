import type { SituacaoTrilha } from "@/lib/api";

import { Marcador } from "./Marcador";

/**
 * Barra de progresso: uma única barra com dois trechos rotulados ("Emoções", 8 posições;
 * "Civilidade", 6), e acima dela só "Emoções — pergunta N de 8".
 *
 * - concluída = pílula preenchida (erro e acerto preenchem igual: a barra mostra posição,
 *   não acertos, e não tem pontuação);
 * - atual = o marcador escolhido pelo participante, dentro da pílula, com a altura dela
 *   (não invade as pílulas vizinhas);
 * - futura = pílula vazia.
 * Verde-petróleo para Emoções e violeta acinzentado para Civilidade, como no mapa.
 */
export function BarraProgresso({
  trilha,
  atual,
  rotulo,
  deslizou = false,
}: {
  trilha: SituacaoTrilha;
  /** Índice (0 a 13) da posição do marcador; null ou fora da barra = nenhum marcador. */
  atual: number | null;
  /** Ex.: "Emoções — pergunta 1 de 8" (só nas telas de pergunta). */
  rotulo?: string | null;
  /** O marcador acabou de andar uma posição nesta tela (retorno mínimo da Manutenção). */
  deslizou?: boolean;
}) {
  const trechos = [...new Set(trilha.paradas.map((p) => p.nome_etapa))].map((nome) => ({
    nome,
    paradas: trilha.paradas
      .map((parada, indice) => ({ parada, indice }))
      .filter(({ parada }) => parada.nome_etapa === nome),
  }));
  const concluidas = trilha.paradas.filter((p) => p.concluida).length;

  return (
    <div className="flex flex-col gap-2">
      {rotulo ? <p className="text-apoio font-bold">{rotulo}</p> : null}
      <div
        role="img"
        aria-label={`Progresso: ${concluidas} de ${trilha.paradas.length} perguntas concluídas.`}
        className="flex items-end gap-3 sm:gap-6"
      >
        {trechos.map(({ nome, paradas }, t) => (
          <div key={nome} className={`flex min-w-0 flex-col gap-1 ${t === 0 ? "flex-8" : "flex-6"}`}>
            <span className="text-apoio text-texto-suave">{nome}</span>
            <div className="flex gap-1 sm:gap-2">
              {paradas.map(({ parada, indice }, n) => {
                const emocoes = parada.etapa_trilha === "A";
                const cor = emocoes ? "border-parada" : "border-parada-etapa-b";
                const fundo = parada.concluida
                  ? emocoes
                    ? "bg-parada"
                    : "bg-parada-etapa-b"
                  : "bg-superficie";
                return (
                  <span
                    key={parada.codigo}
                    className={`relative h-6 min-w-0 flex-1 rounded-pilula border-solid borda-controle ${cor} ${fundo}`}
                  >
                    {indice === atual ? (
                      // Desliza só dentro do mesmo trecho (no primeiro de cada trecho, aparece).
                      <span
                        className={`absolute inset-0 flex items-center justify-center ${
                          deslizou && n > 0 ? "desliza-marcador" : ""
                        }`}
                      >
                        {/* Mesma altura da pílula, centralizado: não passa por cima das vizinhas. */}
                        <Marcador marcador={trilha.marcador} className="h-full w-auto shrink-0" />
                      </span>
                    ) : null}
                  </span>
                );
              })}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

/** Faixa de progresso das telas antes da trilha ("Antes da trilha") e da saída. */
export function RotuloTopo({ texto }: { texto: string }) {
  return <p className="text-apoio font-bold">{texto}</p>;
}
