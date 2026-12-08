/**
 * Posições das paradas no mapa (em % da largura e da altura do mapa, proporção 1376 × 768).
 *
 * A especificação pede que a posição das paradas NÃO dependa da imagem: elas ficam aqui,
 * no código, e a interface desenha. Os valores vieram do caminho da antiga imagem T1
 * (14 paradas, com um vão entre a 8ª e a 9ª para separar as etapas A e B). Hoje o próprio
 * caminho é desenhado a partir deles (`CAMINHO`).
 *
 * As classes estão escritas por extenso de propósito: o Tailwind só gera as classes que
 * encontra escritas no código.
 */
export type PosicaoTrilha = {
  /** Classes de posição (left/top) do centro do ponto. */
  lugar: string;
};

/** Índice 0 = início do caminho (antes da 1ª parada). Índices 1 a 14 = paradas. */
export const POSICOES: readonly PosicaoTrilha[] = [
  { lugar: "left-[4.5%] top-[94%]" },
  { lugar: "left-[9.7%] top-[88%]" },
  { lugar: "left-[15.9%] top-[76.6%]" },
  { lugar: "left-[20.5%] top-[62.9%]" },
  { lugar: "left-[28.8%] top-[58.1%]" },
  { lugar: "left-[36.7%] top-[65.2%]" },
  { lugar: "left-[44.3%] top-[73.6%]" },
  { lugar: "left-[52.9%] top-[71.9%]" },
  { lugar: "left-[54.3%] top-[57.3%]" },
  { lugar: "left-[47.5%] top-[32.7%]" },
  { lugar: "left-[54.9%] top-[24.6%]" },
  { lugar: "left-[64%] top-[25.1%]" },
  { lugar: "left-[72.9%] top-[27%]" },
  { lugar: "left-[81.4%] top-[22.4%]" },
  { lugar: "left-[86.8%] top-[10.2%]" },
];

/** Rótulos das etapas (fora do caminho) e o tracejado que separa a A da B (sobre ele). */
export const LUGAR_ROTULO_ETAPA: Record<string, string> = {
  A: "left-[22%] top-[91%]",
  B: "left-[37%] top-[30%]",
};
export const LUGAR_SEPARACAO = "left-[51%] top-[45%]";

/** Proporção do mapa (a mesma da antiga imagem T1, para as posições valerem). */
export const LARGURA_MAPA = 1376;
export const ALTURA_MAPA = 768;

/** Lê o centro (em %) de uma posição a partir das próprias classes: uma fonte só. */
function centro({ lugar }: PosicaoTrilha): [number, number] {
  const achado = /left-\[([\d.]+)%\] top-\[([\d.]+)%\]/.exec(lugar);
  if (!achado) throw new Error(`Posição sem left/top em %: "${lugar}".`);
  return [(Number(achado[1]) * LARGURA_MAPA) / 100, (Number(achado[2]) * ALTURA_MAPA) / 100];
}

/**
 * Traçado do caminho (atributo `d` do SVG): uma curva suave que passa pelo início e pelas
 * 14 paradas, na ordem (Catmull-Rom convertida em curvas de Bézier).
 */
export const CAMINHO: string = (() => {
  const p = POSICOES.map(centro);
  const f = (n: number) => n.toFixed(1);
  let d = `M ${f(p[0]![0])} ${f(p[0]![1])}`;
  for (let i = 0; i < p.length - 1; i += 1) {
    const [p0, p1, p2, p3] = [p[i - 1] ?? p[i]!, p[i]!, p[i + 1]!, p[i + 2] ?? p[i + 1]!];
    const c1 = [p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6];
    const c2 = [p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6];
    d += ` C ${f(c1[0]!)} ${f(c1[1]!)}, ${f(c2[0]!)} ${f(c2[1]!)}, ${f(p2[0])} ${f(p2[1])}`;
  }
  return d;
})();
