"""Modo participante: qual tela ele vê e o que cada ação faz.

Quem decide a tela é o SERVIDOR, que grava onde o participante parou a cada ação. Por isso,
se o navegador fechar, a sessão volta exatamente na mesma tela, até num retorno que a
pessoa ainda não leu.

Uma sessão percorre a trilha uma vez:

  estado → marcador → mapa → E1 → E2 → ... → E8 → mapa → resumo de Emoções → mapa →
  C1 → ... → C6 → mapa → resumo de Civilidade → mapa → conclusão (a sessão fecha)

O mapa da trilha aparece nas viradas: no começo, na troca de etapa e no fim. Entre uma
pergunta e outra, depende do ritmo do participante, e nenhum dos dois usa tempo: "direto"
vai direto para a próxima pergunta; "com_mapa" mostra o mapa depois de cada pergunta (se
tiver aviso, ele vem antes do mapa). Nada anda sozinho: só com a ação do participante.

Toda tela com Continuar traz `proxima_tela`, o anúncio da tela seguinte
("Próxima: pergunta 2 de 8 de Emoções."). O frontend só mostra o texto.

A tela do estado pergunta "Como você está se sentindo agora?". Não tem certo nem errado
nem retorno: depois da escolha, só "Registrado." e Continuar. O profissional pode pular
essa tela. A resposta não muda nada sozinha (configuração, trilha, esvanecimento).

O retorno aparece sempre na própria tela do item:
- acerto de primeira, conforme a etapa: Aprendizagem = "Resposta certa." e a explicação
  completa; Consolidação = "Resposta certa." e a pista; Manutenção = nenhum texto, só o
  marcador anda uma posição na barra;
- 1º erro: "Não é <alternativa>." e a pista. A alternativa escolhida fica bloqueada e o
  participante tenta de novo, sem perder nada. A queda de etapa acontece aqui;
- 2º erro: "É <alternativa>.", a explicação e "Escolha a opção destacada para continuar.".
  Só a alternativa certa fica liberada, destacada com "Escolha esta", e sem Continuar.
  O item só termina no acerto;
- acerto depois de um erro: "Isso." e Continuar. Fecha o item e o marcador anda, mas não
  soma na contagem.
A mudança de etapa de retorno ganha uma tela só dela (aviso), depois do item em que
aconteceu e antes da próxima pergunta, para não dividir espaço com o retorno.
"""

import uuid
from dataclasses import dataclass
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.dominio import (
    ERROS_ATE_MOSTRAR_RESPOSTA,
    ETAPA_TRILHA,
    NOME_ETAPA,
    ORDEM_ATIVIDADES,
    ROTULO_SENTIMENTO,
    TIPOS_POR_ATIVIDADE,
    Atividade,
    EtapaRetorno,
    Marcador,
    Ritmo,
    Sentimento,
    StatusSessao,
    Tela,
)
from app.erros import erro
from app.esquemas import (
    ItemPublico,
    LinhaResumo,
    OpcaoSentimento,
    Parada,
    Retorno,
    SituacaoTrilha,
    TelaAviso,
    TelaConclusao,
    TelaEstado,
    TelaItem,
    TelaMarcador,
    TelaResumo,
    TelaTrilha,
)
from app.esvanecimento import Estado, anuncio_da_mudanca, aplicar_resposta, estado_atual
from app.esvanecimento import gravar_estado as gravar_esvanecimento
from app.modelos import AGORA, Item, Preferencias, RegistroEstado, Sessao, Tentativa, TipoItem
from app.rotas.preferencias import garantir_preferencias

PERGUNTA_ESTADO = "Como você está se sentindo agora?"

ATIVIDADE_DA_ETAPA = {etapa: atividade for atividade, etapa in ETAPA_TRILHA.items()}

TelaSessao = (
    TelaEstado | TelaMarcador | TelaTrilha | TelaItem | TelaAviso | TelaResumo | TelaConclusao
)


# ----- Estado da trilha -----


def sequencia(bd: Session) -> list[Item]:
    """Itens ativos na ordem da trilha: Emoções (E1 a E8) e depois Civilidade (C1 a C6)."""
    itens = list(bd.scalars(select(Item).where(Item.ativo.is_(True))))
    itens.sort(key=lambda i: (ORDEM_ATIVIDADES.index(i.atividade), i.ordem))
    if not itens:
        raise erro(409, "Nenhum item carregado. Rode o comando carregar-conteudo.")
    return itens


def concluidos(bd: Session, sessao: Sessao) -> set[str]:
    """Códigos dos itens que já terminaram nesta sessão. Um item só termina no acerto (de
    primeira, depois da pista ou escolhendo a alternativa mostrada no 2º erro)."""
    return set(
        bd.scalars(
            select(Item.codigo)
            .join(Tentativa, Tentativa.item_id == Item.id)
            .where(Tentativa.sessao_id == sessao.id)
            .group_by(Item.codigo)
            .having(func.bool_or(Tentativa.acertou))
        )
    )


@dataclass
class SituacaoItem:
    """As respostas a um item nesta sessão."""

    tentativas: list[Tentativa]

    @property
    def erros(self) -> int:
        return sum(1 for t in self.tentativas if not t.acertou)

    @property
    def terminado(self) -> bool:
        return any(t.acertou for t in self.tentativas)

    @property
    def tentadas(self) -> list[int]:
        return sorted({t.resposta for t in self.tentativas if not t.acertou})


def situacao_do_item(bd: Session, sessao: Sessao, item: Item) -> SituacaoItem:
    return SituacaoItem(
        list(
            bd.scalars(
                select(Tentativa)
                .where(Tentativa.sessao_id == sessao.id, Tentativa.item_id == item.id)
                .order_by(Tentativa.criado_em, Tentativa.id)
            )
        )
    )


def _situacao(itens: list[Item], feitos: set[str], marcador: Marcador) -> SituacaoTrilha:
    etapas = list(dict.fromkeys(ETAPA_TRILHA[i.atividade] for i in itens))
    completas = [
        etapa
        for etapa in etapas
        if all(i.codigo in feitos for i in itens if ETAPA_TRILHA[i.atividade] == etapa)
    ]
    return SituacaoTrilha(
        paradas=[
            Parada(
                codigo=i.codigo,
                etapa_trilha=ETAPA_TRILHA[i.atividade],
                nome_etapa=NOME_ETAPA[i.atividade],
                concluida=i.codigo in feitos,
            )
            for i in itens
        ],
        posicao=sum(1 for i in itens if i.codigo in feitos),
        etapas_concluidas=completas,
        total_etapas=len(etapas),
        proxima_etapa=next((e for e in etapas if e not in completas), None),
        marcador=marcador,
    )


def _proximo_item(itens: list[Item], feitos: set[str]) -> Item | None:
    return next((i for i in itens if i.codigo not in feitos), None)


def _item_publico(item: Item, itens: list[Item]) -> ItemPublico:
    return ItemPublico(
        id=item.id,
        codigo=item.codigo,
        etapa_trilha=ETAPA_TRILHA[item.atividade],
        nome_etapa=NOME_ETAPA[item.atividade],
        numero_na_etapa=item.ordem,
        total_na_etapa=sum(1 for i in itens if i.atividade == item.atividade),
        imagem=item.imagem,
        enunciado=item.enunciado,
        alternativas=list(item.alternativas),
    )


def _anuncio_da_trilha(ponto: dict[str, Any], itens: list[Item], feitos: set[str]) -> str:
    if ponto["proxima"] == Tela.RESUMO:
        return f"Próxima: resumo de {NOME_ETAPA[ATIVIDADE_DA_ETAPA[ponto['etapa']]]}"
    if ponto["proxima"] == Tela.CONCLUSAO:
        return "Próxima: fim da trilha"
    item = _proximo_item(itens, feitos)
    assert item is not None
    publico = _item_publico(item, itens)
    return (
        f"Próxima: pergunta {publico.numero_na_etapa} de {publico.total_na_etapa}"
        f" de {publico.nome_etapa}"
    )


def _rotulo_da_proxima(sessao: Sessao, itens: list[Item], feitos: set[str]) -> str | None:
    """Rótulo da barra para a pergunta seguinte, se ela for da mesma etapa da trilha."""
    proximo = _proximo_item(itens, feitos)
    atual = sessao.item_atual
    if proximo is None or atual is None or proximo.atividade != atual.atividade:
        return None
    publico = _item_publico(proximo, itens)
    return f"{publico.nome_etapa} — pergunta {publico.numero_na_etapa} de {publico.total_na_etapa}"


def _sem_inicial_maiuscula(texto: str) -> str:
    return texto[:1].lower() + texto[1:]


def montar_retorno(item: Item, situacao: SituacaoItem, tentativa: Tentativa) -> Retorno:
    """Texto do retorno de uma tentativa, conforme a vez dela no item e a etapa que valia
    quando o participante respondeu."""
    anteriores = situacao.tentativas[: situacao.tentativas.index(tentativa) + 1]
    numero_do_erro = sum(1 for t in anteriores if not t.acertou)
    correta = item.alternativas[item.indice_correto - 1]
    resposta_esperada = None
    marcador_andou = False

    if tentativa.acertou and tentativa.primeira_resposta:
        if tentativa.etapa_retorno == EtapaRetorno.APRENDIZAGEM:
            linhas = [item.explicacao_acerto]
        elif tentativa.etapa_retorno == EtapaRetorno.CONSOLIDACAO:
            linhas = [f"Resposta certa. {item.pista}"]
        else:
            # Manutenção: o único retorno é o marcador andar uma posição na barra.
            linhas, marcador_andou = [], True
        final = True
    elif tentativa.acertou:
        linhas, final = ["Isso."], True
    elif numero_do_erro < ERROS_ATE_MOSTRAR_RESPOSTA:
        escolhida = item.alternativas[tentativa.resposta - 1]
        linhas = [f"Não é {_sem_inicial_maiuscula(escolhida)}. {item.pista}"]
        final = False
    else:
        # 2º erro: vem a explicação e o pedido para escolher a certa, que fica destacada e
        # é a única liberada. O item ainda não terminou.
        resposta_esperada = item.indice_correto
        linhas = [
            f"É {_sem_inicial_maiuscula(correta)}. {item.explicacao_erro}"
            " Escolha a opção destacada para continuar."
        ]
        final = False

    return Retorno(
        tentativa_id=tentativa.id,
        acertou=tentativa.acertou,
        resposta=tentativa.resposta,
        resposta_esperada=resposta_esperada,
        etapa_retorno=tentativa.etapa_retorno,
        linhas=linhas,
        final=final,
        marcador_andou=marcador_andou,
    )


INTRODUCAO_RESUMO = {
    Atividade.EMOCOES: "Nesta etapa, você viu estas emoções:",
    Atividade.CIVILIDADE: "Nesta etapa, você praticou:",
}


def _linhas_resumo(bd: Session, atividade: Atividade) -> list[LinhaResumo]:
    """Todos os tipos da atividade, sempre na mesma ordem, com a justificativa. Sem
    contagem: o resumo não dá nota ao participante, os números ficam no painel."""
    tipos = {t.codigo: t for t in bd.scalars(select(TipoItem))}
    return [
        LinhaResumo(tipo=tipo, rotulo=tipos[tipo].rotulo, justificativa=tipos[tipo].justificativa)
        for tipo in TIPOS_POR_ATIVIDADE[atividade]
        if tipo in tipos
    ]


# ----- Próxima tela -----

PROXIMA_MARCADOR = "Próxima: escolha do marcador."
PROXIMA_MAPA = "Próxima: mapa da trilha."
PROXIMA_AVISO = "Próxima: aviso sobre a confirmação."


def _proxima_depois_do_item(item: Item, itens: list[Item], feitos: set[str], ritmo: Ritmo) -> str:
    """O que vem depois de um item terminado (sem aviso pendente). Tem que bater com
    `_seguir_depois_do_item`."""
    etapa_terminou = all(i.codigo in feitos for i in itens if i.atividade == item.atividade)
    if etapa_terminou or ritmo == Ritmo.COM_MAPA:
        return PROXIMA_MAPA
    proximo = _proximo_item(itens, feitos)
    assert proximo is not None
    publico = _item_publico(proximo, itens)
    return (
        f"Próxima: pergunta {publico.numero_na_etapa} de {publico.total_na_etapa}"
        f" de {publico.nome_etapa}."
    )


def tela_atual(bd: Session, sessao: Sessao) -> TelaSessao:
    """A tela em que o participante está, montada a partir do ponto de parada."""
    itens = sequencia(bd)
    feitos = concluidos(bd, sessao)
    preferencias = garantir_preferencias(bd, sessao.participante)
    base = {
        "sessao_id": sessao.id,
        "status": sessao.status,
        "trilha": _situacao(itens, feitos, preferencias.marcador),
    }
    ponto = sessao.ponto_parada
    tela = Tela(ponto["tela"])

    if tela == Tela.ESTADO:
        registro = sessao.registro_estado
        return TelaEstado(
            **base,
            proxima_tela=PROXIMA_MARCADOR if _respondido(sessao) else None,
            pergunta=PERGUNTA_ESTADO,
            opcoes=[OpcaoSentimento(valor=s, rotulo=r) for s, r in ROTULO_SENTIMENTO.items()],
            registrado=registro.resposta_participante if registro else None,
        )
    if tela == Tela.MARCADOR:
        return TelaMarcador(**base, proxima_tela=PROXIMA_MAPA)
    if tela == Tela.TRILHA:
        return TelaTrilha(
            **base,
            anuncio=_anuncio_da_trilha(ponto, itens, feitos),
            posicao_anterior=ponto.get("posicao_anterior", base["trilha"].posicao),
        )
    if tela == Tela.ITEM:
        item = sessao.item_atual
        assert item is not None, "Tela de item sem item atual."
        situacao = situacao_do_item(bd, sessao, item)
        retorno = None
        if ponto.get("tentativa_id"):
            tentativa = bd.get(Tentativa, uuid.UUID(ponto["tentativa_id"]))
            assert tentativa is not None
            retorno = montar_retorno(item, situacao, tentativa)
        proxima = None
        if situacao.terminado:
            proxima = (
                PROXIMA_AVISO
                if ponto.get("anuncio")
                else _proxima_depois_do_item(item, itens, feitos, preferencias.ritmo)
            )
        return TelaItem(
            **base,
            proxima_tela=proxima,
            item=_item_publico(item, itens),
            tentadas=situacao.tentadas,
            retorno=retorno,
        )
    if tela == Tela.AVISO:
        assert sessao.item_atual is not None
        return TelaAviso(
            **base,
            proxima_tela=_proxima_depois_do_item(
                sessao.item_atual, itens, feitos, preferencias.ritmo
            ),
            anuncio=ponto["anuncio"],
            rotulo_barra=_rotulo_da_proxima(sessao, itens, feitos),
        )
    if tela == Tela.RESUMO:
        atividade = ATIVIDADE_DA_ETAPA[ponto["etapa"]]
        return TelaResumo(
            **base,
            proxima_tela=PROXIMA_MAPA,
            etapa_trilha=ponto["etapa"],
            nome_etapa=NOME_ETAPA[atividade],
            introducao=INTRODUCAO_RESUMO[atividade],
            linhas=_linhas_resumo(bd, atividade),
        )
    return TelaConclusao(**base)


# ----- Ações -----


def _travar(bd: Session, sessao: Sessao) -> None:
    """Uma ação por vez na mesma sessão (clique duplo, duas abas): trava a linha."""
    bd.refresh(sessao, with_for_update=True)
    if sessao.status != StatusSessao.EM_ANDAMENTO:
        raise erro(409, "A sessão não está em andamento. Chame o profissional.")


def _ir_para(sessao: Sessao, ponto: dict[str, Any], item: Item | None = None) -> None:
    sessao.ponto_parada = ponto
    if item is not None:
        sessao.item_atual_id = item.id
    sessao.atualizada_em = AGORA()


def _seguir_depois_do_item(
    sessao: Sessao, item: Item, itens: list[Item], feitos: set[str], preferencias: Preferencias
) -> None:
    """Depois de terminar um item (e do aviso, se teve): se a etapa da trilha acabou, vai
    para o mapa anunciando o resumo. Se não, conforme o ritmo, vai direto para a próxima
    pergunta ou para o mapa anunciando ela."""
    etapa_terminou = all(i.codigo in feitos for i in itens if i.atividade == item.atividade)
    posicao = sum(1 for i in itens if i.codigo in feitos)
    if etapa_terminou:
        _ir_para(
            sessao,
            {
                "tela": Tela.TRILHA,
                "proxima": Tela.RESUMO,
                "etapa": ETAPA_TRILHA[item.atividade],
                "posicao_anterior": posicao,
            },
        )
        return
    if preferencias.ritmo == Ritmo.COM_MAPA:
        _ir_para(sessao, {"tela": Tela.TRILHA, "proxima": Tela.ITEM, "posicao_anterior": posicao})
        return
    proximo = _proximo_item(itens, feitos)
    assert proximo is not None
    _ir_para(sessao, {"tela": Tela.ITEM}, proximo)


def _registro(bd: Session, sessao: Sessao) -> RegistroEstado:
    """O "como você está" da sessão. Cria a linha se ainda não existir."""
    if sessao.registro_estado is None:
        sessao.registro_estado = RegistroEstado(sessao_id=sessao.id)
        bd.flush()
    return sessao.registro_estado


def _respondido(sessao: Sessao) -> bool:
    registro = sessao.registro_estado
    return registro is not None and registro.resposta_participante is not None


def registrar_estado(bd: Session, sessao: Sessao, resposta: Sentimento) -> TelaSessao:
    """O participante escolheu como está se sentindo. Só registra: sem retorno e sem mexer
    na trilha, na contagem ou na etapa de retorno."""
    _travar(bd, sessao)
    if Tela(sessao.ponto_parada["tela"]) != Tela.ESTADO:
        # Clique atrasado ou outra aba: devolve a tela de verdade.
        return tela_atual(bd, sessao)
    if _respondido(sessao):
        raise erro(409, "A resposta já foi registrada. Aperte Continuar.")
    registro = _registro(bd, sessao)
    registro.resposta_participante = resposta
    registro.registrado_em = AGORA()
    sessao.atualizada_em = AGORA()
    bd.commit()
    bd.refresh(sessao)
    return tela_atual(bd, sessao)


def pular_estado(bd: Session, sessao: Sessao) -> TelaSessao:
    """O profissional pulou a tela do estado: fica registrado como pulada (data e hora sem
    resposta) e a sessão segue para a escolha do marcador."""
    _travar(bd, sessao)
    if Tela(sessao.ponto_parada["tela"]) != Tela.ESTADO:
        return tela_atual(bd, sessao)
    if not _respondido(sessao):
        _registro(bd, sessao).registrado_em = AGORA()
    _ir_para(sessao, {"tela": Tela.MARCADOR})
    bd.commit()
    bd.refresh(sessao)
    return tela_atual(bd, sessao)


def escolher_marcador(bd: Session, sessao: Sessao, marcador: Marcador) -> TelaSessao:
    """Começo de cada sessão: o participante escolhe o marcador."""
    _travar(bd, sessao)
    if Tela(sessao.ponto_parada["tela"]) != Tela.MARCADOR:
        return tela_atual(bd, sessao)
    garantir_preferencias(bd, sessao.participante).marcador = marcador
    itens = sequencia(bd)
    feitos = concluidos(bd, sessao)
    posicao = sum(1 for i in itens if i.codigo in feitos)
    proxima = Tela.ITEM if _proximo_item(itens, feitos) else Tela.CONCLUSAO
    _ir_para(sessao, {"tela": Tela.TRILHA, "proxima": proxima, "posicao_anterior": posicao})
    bd.commit()
    return tela_atual(bd, sessao)


def avancar(bd: Session, sessao: Sessao, de: Tela) -> TelaSessao:
    """O participante apertou Continuar na tela `de`."""
    _travar(bd, sessao)
    ponto = sessao.ponto_parada
    tela = Tela(ponto["tela"])
    if de != tela:
        # Clique duplo ou aba desatualizada: não faz nada e devolve a tela de verdade.
        return tela_atual(bd, sessao)

    itens = sequencia(bd)
    feitos = concluidos(bd, sessao)
    preferencias = garantir_preferencias(bd, sessao.participante)

    if tela == Tela.TRILHA:
        if ponto["proxima"] == Tela.ITEM:
            proximo = _proximo_item(itens, feitos)
            assert proximo is not None
            _ir_para(sessao, {"tela": Tela.ITEM}, proximo)
        elif ponto["proxima"] == Tela.RESUMO:
            _ir_para(sessao, {"tela": Tela.RESUMO, "etapa": ponto["etapa"]})
        else:
            _ir_para(sessao, {"tela": Tela.CONCLUSAO})
            sessao.status = StatusSessao.ENCERRADA
            sessao.concluida = True
            sessao.encerrada_em = AGORA()
    elif tela == Tela.ITEM:
        if sessao.item_atual is None or sessao.item_atual.codigo not in feitos:
            raise erro(409, "Responda à pergunta antes de continuar.")
        if ponto.get("anuncio"):
            # Mudança de etapa de retorno: tela própria antes da pergunta seguinte.
            _ir_para(sessao, {"tela": Tela.AVISO, "anuncio": ponto["anuncio"]})
        else:
            _seguir_depois_do_item(sessao, sessao.item_atual, itens, feitos, preferencias)
    elif tela == Tela.AVISO:
        assert sessao.item_atual is not None
        _seguir_depois_do_item(sessao, sessao.item_atual, itens, feitos, preferencias)
    elif tela == Tela.RESUMO:
        posicao = sum(1 for i in itens if i.codigo in feitos)
        proxima = Tela.ITEM if _proximo_item(itens, feitos) else Tela.CONCLUSAO
        _ir_para(sessao, {"tela": Tela.TRILHA, "proxima": proxima, "posicao_anterior": posicao})
    elif tela == Tela.ESTADO:
        if not _respondido(sessao):
            raise erro(409, "Escolha uma resposta antes de continuar.")
        _ir_para(sessao, {"tela": Tela.MARCADOR})
    elif tela == Tela.MARCADOR:
        raise erro(409, "Escolha o marcador antes de continuar.")
    else:
        raise erro(409, "A trilha desta sessão terminou.")

    bd.commit()
    bd.refresh(sessao)
    return tela_atual(bd, sessao)


def responder(bd: Session, sessao: Sessao, item_id: uuid.UUID, resposta: int) -> TelaSessao:
    """Registra a resposta, atualiza o esvanecimento e devolve a tela já com o retorno."""
    _travar(bd, sessao)
    if Tela(sessao.ponto_parada["tela"]) != Tela.ITEM or sessao.item_atual_id != item_id:
        raise erro(409, "Esta pergunta não é a da tela atual. Recarregue a página.")
    item = sessao.item_atual
    assert item is not None
    situacao = situacao_do_item(bd, sessao, item)
    if situacao.terminado:
        raise erro(409, "Esta pergunta já terminou. Aperte Continuar.")
    if resposta in situacao.tentadas:
        raise erro(409, "Esta resposta já foi tentada. Escolha outra.")

    preferencias = garantir_preferencias(bd, sessao.participante)
    registro = estado_atual(bd, sessao.participante_id, item.atividade)
    antes = Estado(registro.etapa, registro.contagem)
    primeira = not situacao.tentativas
    acertou = resposta == item.indice_correto
    tentativa = Tentativa(
        sessao_id=sessao.id,
        participante_id=sessao.participante_id,
        item_id=item.id,
        resposta=resposta,
        acertou=acertou,
        primeira_resposta=primeira,
        etapa_retorno=antes.etapa,
    )
    bd.add(tentativa)

    # Só a primeira resposta ao item mexe no esvanecimento: acerto soma e erro derruba uma
    # etapa (já no 1º erro). As tentativas seguintes não mudam nada.
    depois = aplicar_resposta(
        antes,
        acertou=acertou,
        primeira_resposta=primeira,
        limite_consolidacao=preferencias.limite_consolidacao,
        limite_manutencao=preferencias.limite_manutencao,
    )
    if depois != antes:
        gravar_esvanecimento(bd, sessao.participante_id, item.atividade, depois)
    bd.flush()

    # O anúncio da mudança (decidido na 1ª resposta) fica guardado até o item terminar e
    # vira uma tela só dele depois do item (em avancar), antes da próxima pergunta.
    anuncio = anuncio_da_mudanca(antes, depois) if primeira else sessao.ponto_parada.get("anuncio")
    _ir_para(sessao, {"tela": Tela.ITEM, "tentativa_id": str(tentativa.id), "anuncio": anuncio})
    bd.commit()
    bd.refresh(sessao)
    return tela_atual(bd, sessao)
