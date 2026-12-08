/**
 * Regras de arquitetura que o compilador não pega. Roda com: npm run verificar:tokens
 *
 * 1. Cor literal (hex, rgb(), hsl(), oklch()...) só em src/sensorial/tokens.ts
 * 2. Nada de valor arbitrário de cor/tempo no Tailwind: bg-[...], text-[...], duration-[...]
 * 3. Nada de duração/atraso fixo (duration-300, delay-150): duração vem do token de movimento
 * 4. Nada de animate-*: só as utilidades aparecer e desliza-marcador, que respeitam o token
 *    de movimento
 * 5. Nada de style={{...}}: estilo vem das classes semânticas
 * 6. Nenhum temporizador em lugar nenhum: setTimeout, setInterval,
 *    requestAnimationFrame (nada anda sozinho: o participante clica em Continuar)
 */
import { readdirSync, readFileSync, statSync } from "node:fs";
import { join, relative, sep } from "node:path";
import { fileURLToPath } from "node:url";

const RAIZ = fileURLToPath(new URL("..", import.meta.url));
const IGNORAR = new Set(["src/lib/api-esquema.d.ts"]);

const REGRAS = [
  {
    nome: "cor literal fora de src/sensorial/tokens.ts",
    padrao: /#[0-9a-fA-F]{3,8}\b|\b(?:rgba?|hsla?|hwb|lab|lch|oklab|oklch)\(/g,
    permitido: new Set(["src/sensorial/tokens.ts"]),
  },
  {
    nome: "valor arbitrário de cor/tempo no Tailwind",
    padrao:
      /\b(?:bg|text|border|ring|outline|fill|stroke|from|via|to|shadow|decoration|accent|caret|divide|placeholder|duration|delay|ease|animate)-\[[^\]]*\]/g,
  },
  { nome: "duração ou atraso fixo", padrao: /\b(?:duration|delay)-\d+\b/g },
  { nome: "animação fixa (use aparecer ou desliza-marcador)", padrao: /\banimate-[a-z]/g },
  { nome: "estilo inline style={{...}}", padrao: /style=\{\{/g },
  {
    nome: "temporizador (proibido pelo RNF02)",
    padrao: /\b(?:set(?:Timeout|Interval)|requestAnimationFrame)\s*\(/g,
  },
];

function arquivos(diretorio) {
  return readdirSync(diretorio).flatMap((nome) => {
    const caminho = join(diretorio, nome);
    if (statSync(caminho).isDirectory()) return arquivos(caminho);
    return /\.(tsx?|css|mjs)$/.test(nome) ? [caminho] : [];
  });
}

let violacoes = 0;
for (const caminho of arquivos(join(RAIZ, "src"))) {
  const rel = relative(RAIZ, caminho).split(sep).join("/");
  if (IGNORAR.has(rel)) continue;
  const linhas = readFileSync(caminho, "utf8").split("\n");
  for (const regra of REGRAS) {
    if (regra.permitido?.has(rel)) continue;
    linhas.forEach((linha, i) => {
      for (const achado of linha.matchAll(regra.padrao)) {
        violacoes++;
        console.error(`✗ ${rel}:${i + 1}  ${regra.nome}: "${achado[0]}"`);
      }
    });
  }
}

if (violacoes > 0) {
  console.error(`\n${violacoes} violação(ões). Use os tokens de src/sensorial/tokens.ts.`);
  process.exit(1);
}
console.log("✓ Nenhum valor fixo de cor, tempo ou estilo fora dos tokens.");
