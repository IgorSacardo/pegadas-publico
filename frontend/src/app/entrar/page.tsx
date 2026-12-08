"use client";

import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";

import { Alerta } from "@/componentes/Alerta";
import { Botao } from "@/componentes/Botao";
import { CAMPO_PAINEL } from "@/componentes/painel/Secao";
import { Api, comoErroApi } from "@/lib/api";

/**
 * Login do profissional. O participante nunca passa por aqui. Tem a mesma cara das telas do
 * participante: fundo, botão e borda iguais.
 *
 * "Esqueci a senha" não manda e-mail (não tem nenhum serviço de fora além do banco): explica
 * que quem troca a senha é quem administra a plataforma, com o comando redefinir-senha.
 */
export default function Entrar() {
  const router = useRouter();
  const [enviando, setEnviando] = useState(false);
  const [erro, setErro] = useState<string | null>(null);
  const [ajudaSenha, setAjudaSenha] = useState(false);

  async function aoEnviar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    const dados = new FormData(evento.currentTarget);
    setEnviando(true);
    setErro(null);
    try {
      await Api.entrar(String(dados.get("email")), String(dados.get("senha")));
      router.replace("/painel");
    } catch (falha) {
      setErro(comoErroApi(falha).message);
      setEnviando(false);
    }
  }

  return (
    <main className="flex min-h-dvh items-center justify-center px-4 py-12 text-apoio">
      <div className="w-full max-w-lg rounded-cartao border border-divisoria bg-superficie px-6 py-10 sm:px-10">
        <h1 className="text-mensagem font-bold">Pegadas</h1>
        <p className="mt-1 text-apoio text-texto-suave">Painel do profissional</p>

        <form onSubmit={aoEnviar} className="mt-8 flex flex-col gap-5">
          <label className="flex flex-col gap-2">
            <span className="font-bold">E-mail</span>
            <input name="email" type="email" autoComplete="username" required className={CAMPO_PAINEL} />
          </label>
          <label className="flex flex-col gap-2">
            <span className="font-bold">Senha</span>
            <input
              name="senha"
              type="password"
              autoComplete="current-password"
              required
              className={CAMPO_PAINEL}
            />
          </label>
          {erro ? <Alerta>{erro}</Alerta> : null}
          <Botao type="submit" disabled={enviando} className="w-full">
            {enviando ? "Entrando…" : "Entrar"}
          </Botao>
          {enviando ? (
            <p className="text-texto-suave">
              No primeiro acesso do dia, o servidor pode levar até um minuto para responder.
            </p>
          ) : null}
        </form>

        <button
          type="button"
          aria-expanded={ajudaSenha}
          onClick={() => setAjudaSenha((v) => !v)}
          className="foco-visivel mt-6 inline-flex min-h-11 cursor-pointer items-center rounded-controle px-1 text-texto-suave underline hover:text-texto"
        >
          Esqueci a senha
        </button>
        {ajudaSenha ? (
          <p className="mt-2 text-texto-suave">
            A plataforma não envia e-mail. Peça a quem administra a plataforma para trocar a sua
            senha com o comando <code>redefinir-senha</code>.
          </p>
        ) : null}
      </div>
    </main>
  );
}
