"use client";

/**
 * Configurações do participante: estímulos, ritmo da apresentação, leitura em voz alta,
 * limites do esvanecimento e o último marcador escolhido (só para ver: quem escolhe é o
 * participante, no começo de cada sessão).
 *
 * Tudo à vista: botões lado a lado em vez de listas suspensas, e a escolha atual sempre
 * aparece. A prévia é a mesma tela de pergunta do participante, reduzida, dentro do MESMO
 * ProvedorSensorial: muda na hora, e nada vale para o participante antes de salvar.
 */
import Image from "next/image";
import { useState, type FormEvent, type ReactNode } from "react";

import { Alerta } from "@/componentes/Alerta";
import { Botao } from "@/componentes/Botao";
import { BarraProgresso } from "@/componentes/participante/BarraProgresso";
import { BotaoResposta } from "@/componentes/participante/BotaoResposta";
import { CaixaRetorno } from "@/componentes/participante/CaixaRetorno";
import { BotaoOuvir, ContextoLeitura, useVozLocal } from "@/componentes/participante/Leitura";
import { Api, comoErroApi, type Preferencias, type SituacaoTrilha } from "@/lib/api";
import { ROTULO_MARCADOR } from "@/lib/formatar";
import { ProvedorSensorial } from "@/sensorial/ProvedorSensorial";

import { Secao } from "./Secao";

type Opcoes<K extends keyof Preferencias> = readonly (readonly [Preferencias[K], string])[];

const INTENSIDADE: Opcoes<"intensidade"> = [
  ["media", "Média"],
  ["baixa", "Baixa"],
];
const ANIMACOES: Opcoes<"animacoes"> = [
  ["reduzidas", "Reduzidas"],
  ["desligadas", "Desligadas"],
];
const LIGADO: Opcoes<"som_ativo"> = [
  [false, "Desligado"],
  [true, "Ligado"],
];
const TAMANHO: Opcoes<"tamanho_texto"> = [
  ["padrao", "Padrão"],
  ["ampliado", "Ampliado"],
];
const CONTRASTE: Opcoes<"alto_contraste"> = [
  [false, "Desligado"],
  [true, "Ligado"],
];
const RITMO: Opcoes<"ritmo"> = [
  ["direto", "Direto"],
  ["com_mapa", "Com mapa entre as perguntas"],
];
const LEITURA: Opcoes<"leitura_voz"> = [
  [false, "Desligada"],
  [true, "Ligada"],
];

/** id que funciona no aria-labelledby (sem espaços nem acentos). */
function idDo(titulo: string): string {
  return `grupo-${titulo.normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^A-Za-z0-9]+/g, "-").toLowerCase()}`;
}

const BOTAO_OPCAO =
  "foco-visivel inline-flex min-h-12 cursor-pointer items-center rounded-controle border-solid borda-controle px-5 font-bold";

function Grupo({ titulo, dica, children }: { titulo: string; dica?: string; children: ReactNode }) {
  return (
    <div className="flex flex-col gap-2">
      <p id={idDo(titulo)} className="font-bold">
        {titulo}
      </p>
      {children}
      {dica ? <p className="text-texto-suave">{dica}</p> : null}
    </div>
  );
}

type Situacao = { tipo: "livre" } | { tipo: "salvando" } | { tipo: "salvo" } | { tipo: "erro"; mensagem: string };

export function FormularioPreferencias({
  participanteId,
  iniciais,
  aoSalvar,
}: {
  participanteId: string;
  iniciais: Preferencias;
  aoSalvar?: () => void;
}) {
  const [valores, setValores] = useState(iniciais);
  const [situacao, setSituacao] = useState<Situacao>({ tipo: "livre" });
  // A leitura usa a voz local deste aparelho; sem voz em pt-BR, o participante não vê "Ouvir".
  const vozLocal = useVozLocal();

  function alterar<K extends keyof Preferencias>(campo: K, valor: Preferencias[K]) {
    setValores((atuais) => ({ ...atuais, [campo]: valor }));
    setSituacao({ tipo: "livre" });
  }

  function segmentado<K extends keyof Preferencias>(titulo: string, campo: K, opcoes: Opcoes<K>) {
    return (
      <div role="radiogroup" aria-labelledby={idDo(titulo)} className="flex flex-wrap gap-2">
        {opcoes.map(([valor, rotulo]) => {
          const escolhido = valores[campo] === valor;
          return (
            <button
              key={String(valor)}
              type="button"
              role="radio"
              aria-checked={escolhido}
              onClick={() => alterar(campo, valor)}
              className={`${BOTAO_OPCAO} ${
                escolhido
                  ? "border-primaria bg-primaria text-sobre-primaria"
                  : "border-borda bg-superficie text-texto hover:border-texto"
              }`}
            >
              {rotulo}
            </button>
          );
        })}
      </div>
    );
  }

  function contador(campo: "limite_consolidacao" | "limite_manutencao", rotulo: string) {
    const valor = valores[campo];
    const minimo = campo === "limite_consolidacao" ? 1 : valores.limite_consolidacao + 1;
    const maximo = campo === "limite_consolidacao" ? valores.limite_manutencao - 1 : 30;
    const BOTAO = `${BOTAO_OPCAO} min-w-12 justify-center border-borda bg-superficie text-texto hover:border-texto disabled:cursor-not-allowed disabled:border-dashed disabled:bg-indisponivel disabled:text-texto-indisponivel`;
    return (
      <div className="flex flex-col gap-2">
        <p id={`contador-${campo}`}>{rotulo}</p>
        <div role="group" aria-labelledby={`contador-${campo}`} className="flex items-center gap-3">
          <button
            type="button"
            aria-label="Diminuir"
            disabled={valor <= minimo}
            onClick={() => alterar(campo, valor - 1)}
            className={BOTAO}
          >
            −
          </button>
          <output aria-live="polite" className="min-w-8 text-center text-resposta font-bold">
            {valor}
          </output>
          <button
            type="button"
            aria-label="Aumentar"
            disabled={valor >= maximo}
            onClick={() => alterar(campo, valor + 1)}
            className={BOTAO}
          >
            +
          </button>
          <span>acertos</span>
        </div>
      </div>
    );
  }

  async function salvar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    setSituacao({ tipo: "salvando" });
    try {
      setValores(await Api.gravarPreferencias(participanteId, valores));
      setSituacao({ tipo: "salvo" });
      aoSalvar?.();
    } catch (falha) {
      setSituacao({ tipo: "erro", mensagem: comoErroApi(falha).message });
    }
  }

  return (
    <div className="grid items-start gap-8 lg:grid-cols-2">
      <Secao>
        <form onSubmit={salvar} className="flex flex-col gap-6">
          <Grupo titulo="Intensidade dos estímulos" dica="Baixa reduz a saturação das cores e das ilustrações.">
            {segmentado("Intensidade dos estímulos", "intensidade", INTENSIDADE)}
          </Grupo>
          <Grupo titulo="Animações" dica="Se o aparelho pedir menos movimento, vale “Desligadas”.">
            {segmentado("Animações", "animacoes", ANIMACOES)}
          </Grupo>
          <Grupo
            titulo="Som"
            dica="Só um som suave na troca de tela. Nenhum som no acerto ou no erro. Volume com teto baixo."
          >
            {segmentado("Som", "som_ativo", LIGADO)}
          </Grupo>
          <Grupo titulo="Tamanho do texto" dica="Ampliado aumenta o texto em 20%.">
            {segmentado("Tamanho do texto", "tamanho_texto", TAMANHO)}
          </Grupo>
          <Grupo titulo="Alto contraste" dica="Fundo branco, texto preto e bordas mais grossas.">
            {segmentado("Alto contraste", "alto_contraste", CONTRASTE)}
          </Grupo>
          <Grupo
            titulo="Ritmo da apresentação"
            dica="Não há limite de tempo. O avanço é sempre pelo botão Continuar."
          >
            {segmentado("Ritmo da apresentação", "ritmo", RITMO)}
          </Grupo>
          <Grupo
            titulo="Leitura em voz alta"
            dica="Um botão “Ouvir” ao lado de cada texto. A leitura só começa com um toque."
          >
            {segmentado("Leitura em voz alta", "leitura_voz", LEITURA)}
            {vozLocal === null ? (
              <p role="status" className="font-bold text-texto">
                Este aparelho não tem voz em português instalada.
              </p>
            ) : null}
          </Grupo>

          <div className="flex flex-col gap-4 border-t border-divisoria pt-6">
            <p className="font-bold">Limites de acertos do retorno</p>
            <div className="grid gap-4 sm:grid-cols-2">
              {contador("limite_consolidacao", "Completo → breve depois de")}
              {contador("limite_manutencao", "Breve → mínimo depois de")}
            </div>
            <p className="text-texto-suave">
              Conta só o acerto na primeira resposta. Um erro volta uma etapa. O participante vê o
              aviso de mudança antes da pergunta seguinte.
            </p>
          </div>

          <p className="text-texto-suave">
            Último marcador escolhido pelo participante: {ROTULO_MARCADOR[valores.marcador]}. Ele
            escolhe no início de cada sessão.
          </p>

          <div className="flex flex-wrap items-center gap-4">
            <Botao type="submit" disabled={situacao.tipo === "salvando"}>
              {situacao.tipo === "salvando" ? "Salvando…" : "Salvar configuração"}
            </Botao>
            {situacao.tipo === "salvo" ? (
              <span role="status" className="text-correto">
                Configuração salva.
              </span>
            ) : null}
          </div>
          {situacao.tipo === "erro" ? <Alerta>{situacao.mensagem}</Alerta> : null}
        </form>
      </Secao>

      <div className="flex flex-col gap-3">
        <p className="font-bold">Como o participante vai ver</p>
        <PreviaPergunta preferencias={valores} />
        <p className="text-texto-suave">
          A prévia muda na hora. Nada é aplicado ao participante antes de salvar.
        </p>
      </div>
    </div>
  );
}

const TRILHA_PREVIA: SituacaoTrilha = {
  paradas: [
    ...Array.from({ length: 8 }, (_, i) => ({
      codigo: `E${i + 1}`,
      etapa_trilha: "A",
      nome_etapa: "Emoções",
      concluida: false,
    })),
    ...Array.from({ length: 6 }, (_, i) => ({
      codigo: `C${i + 1}`,
      etapa_trilha: "B",
      nome_etapa: "Civilidade",
      concluida: false,
    })),
  ],
  posicao: 0,
  etapas_concluidas: [],
  total_etapas: 2,
  proxima_etapa: "A",
  marcador: "folha",
};

/**
 * A mesma tela de pergunta do participante (barra, ilustração, respostas, caixa de retorno
 * e Continuar), com as preferências que estão sendo editadas, desenhada em tamanho real e
 * reduzida à metade. É só imagem: nada nela responde a clique ou teclado.
 */
function PreviaPergunta({ preferencias }: { preferencias: Preferencias }) {
  return (
    <div aria-hidden className="h-96 overflow-hidden rounded-cartao border border-divisoria">
      <div inert className="w-264 origin-top-left scale-50">
        <ContextoLeitura value={{ ativa: preferencias.leitura_voz, disponivel: true, falar: () => undefined }}>
        <ProvedorSensorial
          preferencias={{ ...preferencias, marcador: "folha" }}
          className="flex h-192 flex-col gap-6 bg-fundo px-14 pt-8 pb-6 font-sans text-corpo text-texto"
        >
          <div className="min-h-25">
            <BarraProgresso trilha={TRILHA_PREVIA} atual={0} rotulo="Emoções — pergunta 1 de 8" />
          </div>
          <div className="flex items-start gap-4">
            <p className="flex-1 text-titulo font-bold">Como o personagem está se sentindo?</p>
            <BotaoOuvir texto="Como o personagem está se sentindo?" rotulo="enunciado" />
          </div>
          <div className="grid flex-1 grid-cols-[2fr_3fr] items-start gap-12">
            <Image
              src="/estimulos/E1.png"
              alt=""
              width={1024}
              height={1024}
              sizes="220px"
              className="imagem-sensorial h-auto w-full rounded-cartao border border-divisoria"
            />
            <div className="flex flex-col gap-4">
              {(["Alegria", "Tristeza", "Medo"] as const).map((texto, i) => (
                <div key={texto} className="flex items-center gap-4">
                  <BotaoResposta texto={texto} estado={i === 0 ? "sua" : "livre"} disabled />
                  <BotaoOuvir texto={texto} rotulo={texto} />
                </div>
              ))}
              <CaixaRetorno
                acertou
                linhas={["Resposta certa. Ele está alegre: o sorriso é largo e as bochechas estão levantadas."]}
              />
            </div>
          </div>
          <div className="flex min-h-18 items-end justify-between">
            <span className="text-apoio text-texto-suave underline">Encerrar</span>
            <div className="flex flex-col items-end gap-2">
              <p className="text-apoio font-bold">Próxima: pergunta 2 de 8 de Emoções.</p>
              <Botao tamanho="tarefa" tabIndex={-1}>
                Continuar
              </Botao>
            </div>
          </div>
        </ProvedorSensorial>
        </ContextoLeitura>
      </div>
    </div>
  );
}
