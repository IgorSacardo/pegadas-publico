"use client";

/**
 * Carrega um recurso da API ao montar (e quando `chave` muda).
 * `recarregar()` busca de novo mantendo os dados anteriores na tela (sem piscar).
 */
import { useCallback, useEffect, useEffectEvent, useState } from "react";

import { comoErroApi, type ErroApi } from "./api";

type Estado<T> = { chave: string; dados?: T; erro?: ErroApi };

export function useRecurso<T>(chave: string, carregar: () => Promise<T>) {
  const [versao, setVersao] = useState(0);
  const [estado, setEstado] = useState<Estado<T> | null>(null);
  const executar = useEffectEvent(carregar);

  useEffect(() => {
    let vigente = true;
    executar().then(
      (dados) => vigente && setEstado({ chave, dados }),
      (erro: unknown) => vigente && setEstado({ chave, erro: comoErroApi(erro) }),
    );
    return () => {
      vigente = false;
    };
  }, [chave, versao]);

  const recarregar = useCallback(() => setVersao((v) => v + 1), []);
  const atual = estado?.chave === chave ? estado : null;
  return {
    dados: atual?.dados,
    erro: atual?.erro,
    carregando: atual === null,
    recarregar,
  };
}
