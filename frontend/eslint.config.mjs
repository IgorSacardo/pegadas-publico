import { defineConfig, globalIgnores } from "eslint/config";
import nextVitals from "eslint-config-next/core-web-vitals";
import nextTs from "eslint-config-next/typescript";

const MENSAGEM_NAVEGACAO =
  "No modo participante não se navega por rota: a tela vem do servidor (backend/app/fluxo.py) " +
  "e toda troca passa pela tela da trilha, que a anuncia antes (RNF04). " +
  "Para sair ao painel, use useSairParaPainel() de src/lib/navegacao.ts.";

const eslintConfig = defineConfig([
  ...nextVitals,
  ...nextTs,
  {
    // Área do participante: proibido navegar por rota (a troca de tela vem do servidor).
    files: ["src/app/sessao/**/*.{ts,tsx}", "src/componentes/participante/**/*.{ts,tsx}"],
    rules: {
      "no-restricted-imports": [
        "error",
        {
          paths: [
            { name: "next/link", message: MENSAGEM_NAVEGACAO },
            {
              name: "next/navigation",
              importNames: ["useRouter", "redirect", "permanentRedirect"],
              message: MENSAGEM_NAVEGACAO,
            },
          ],
        },
      ],
      "no-restricted-properties": [
        "error",
        { object: "window", property: "location", message: MENSAGEM_NAVEGACAO },
      ],
    },
  },
  globalIgnores([".next/**", "out/**", "build/**", "next-env.d.ts", "src/lib/api-esquema.d.ts"]),
]);

export default eslintConfig;
