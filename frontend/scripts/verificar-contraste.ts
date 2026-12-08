/**
 * Confere o contraste (WCAG 2.x) de todas as paletas de src/sensorial/tokens.ts.
 * Roda com: npm run verificar:contraste  (Node 22.18+ executa TypeScript direto)
 *
 * Mínimos usados: 4.5:1 para texto; 3:1 para bordas de controle, foco e botão contra o fundo.
 */
import { PALETA_ALTO_CONTRASTE, PALETAS, type Paleta } from "../src/sensorial/tokens.ts";

function luminancia(hex: string): number {
  const canais = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255);
  const [r, g, b] = canais.map((c) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4));
  return 0.2126 * r! + 0.7152 * g! + 0.0722 * b!;
}

function contraste(a: string, b: string): number {
  const [maior, menor] = [luminancia(a), luminancia(b)].sort((x, y) => y - x);
  return (maior! + 0.05) / (menor! + 0.05);
}

// [frente, fundo, mínimo, descrição]
const PARES: [keyof Paleta, keyof Paleta, number, string][] = [
  ["texto", "fundo", 4.5, "texto"],
  ["texto", "superficie", 4.5, "texto em cartão"],
  ["textoSuave", "fundo", 4.5, "texto de apoio"],
  ["textoSuave", "superficie", 4.5, "texto de apoio em cartão"],
  ["sobrePrimaria", "primaria", 4.5, "texto do botão principal"],
  ["texto", "primariaSuave", 4.5, "texto do botão secundário"],
  ["primaria", "fundo", 3, "botão principal contra o fundo"],
  ["borda", "superficie", 3, "borda de controle"],
  ["borda", "fundo", 3, "borda de controle no fundo"],
  ["foco", "fundo", 3, "indicador de foco"],
  ["foco", "superficie", 3, "indicador de foco em cartão"],
  ["correto", "corretoFundo", 4.5, "caixa e botão de acerto"],
  ["correto", "corretoFundo", 3, "borda de \"Sua resposta\""],
  ["incorreto", "incorretoFundo", 4.5, "caixa de pista e erro"],
  ["textoIndisponivel", "indisponivel", 4.5, "texto indisponível (\"Já tentada\")"],
  ["borda", "indisponivel", 3, "borda tracejada do indisponível"],
  ["primaria", "superficie", 3, "pílula de Emoções na barra"],
  ["paradaEtapaB", "superficie", 3, "pílula de Civilidade na barra"],
  ["sobrePrimaria", "paradaEtapaB", 4.5, "texto sobre Civilidade"],
  ["sobrePrimaria", "parada", 4.5, "número na parada concluída de Emoções"],
];

const paletas: [string, Paleta][] = [
  ...Object.entries(PALETAS),
  ["alto contraste", PALETA_ALTO_CONTRASTE],
];

let falhas = 0;
for (const [nome, paleta] of paletas) {
  for (const [frente, fundo, minimo, descricao] of PARES) {
    const valor = contraste(paleta[frente], paleta[fundo]);
    if (valor < minimo) {
      falhas++;
      console.error(
        `✗ ${nome}: ${descricao} (${frente} sobre ${fundo}) = ${valor.toFixed(2)}:1, mínimo ${minimo}:1`,
      );
    }
  }
}

if (falhas > 0) {
  console.error(`\n${falhas} par(es) abaixo do mínimo de contraste.`);
  process.exit(1);
}
console.log(`✓ Contraste ok em ${paletas.length} paletas × ${PARES.length} pares.`);
