import { redirect } from "next/navigation";

/** A raiz leva ao painel. Sem login, o proxy (src/proxy.ts) manda para /entrar. */
export default function Inicio() {
  redirect("/painel");
}
