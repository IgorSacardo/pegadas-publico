import { NextResponse, type NextRequest } from "next/server";

// Mesmo nome usado pela API (backend/app/config.py: NOME_COOKIE).
const NOME_COOKIE = "ts_acesso";

/**
 * Checagem rápida: sem cookie de login, nem tenta abrir painel ou sessão.
 * Quem confere de verdade é a API (responde 401 para token inválido ou vencido).
 * (No Next 16, o "middleware" passou a se chamar "proxy".)
 */
export function proxy(request: NextRequest) {
  if (request.cookies.has(NOME_COOKIE)) return NextResponse.next();
  return NextResponse.redirect(new URL("/entrar", request.url));
}

export const config = {
  matcher: ["/painel/:caminho*", "/sessao/:caminho*"],
};
