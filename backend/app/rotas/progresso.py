"""Progresso de cada participante, para o painel do profissional.

Tudo aqui é de UM participante por vez. Não existe rota que junte participantes: sem
ranking, sem competição, sem comparação. Isso é de propósito, não um filtro.
"""

from fastapi import APIRouter, Query
from sqlalchemy import ColumnElement, func, select
from sqlalchemy.orm import Session

from app.dependencias import BD, ParticipanteDoProfissional
from app.dominio import ETAPA_TRILHA, ORDEM_ATIVIDADES, TIPOS_POR_ATIVIDADE, Atividade
from app.erros import RESPOSTAS_COMUNS
from app.esquemas import (
    Contagem,
    EstadoEsvanecimentoSaida,
    ProgressoParticipante,
    ProgressoPorAtividade,
    ProgressoPorItem,
    ProgressoPorTipo,
    TentativaDetalhe,
)
from app.esvanecimento import estado_atual
from app.modelos import Item, Participante, Tentativa, TipoItem
from app.rotas.preferencias import garantir_preferencias

roteador = APIRouter(
    prefix="/api/participantes/{participante_id}", tags=["progresso"], responses=RESPOSTAS_COMUNS
)


def _contagens() -> tuple[ColumnElement[int], ...]:
    return (
        func.count().label("respostas"),
        func.count().filter(Tentativa.acertou).label("acertos"),
        func.count().filter(~Tentativa.acertou).label("erros"),
        func.count().filter(Tentativa.primeira_resposta).label("primeiras_respostas"),
        func.count()
        .filter(Tentativa.primeira_resposta, Tentativa.acertou)
        .label("acertos_na_primeira"),
    )


ZERO = Contagem(
    respostas=0, acertos=0, erros=0, primeiras_respostas=0, acertos_na_primeira=0
).model_dump()


def _agrupar(bd: Session, participante: Participante, *chaves) -> dict:
    linhas = bd.execute(
        select(*chaves, *_contagens())
        .join(Item, Item.id == Tentativa.item_id)
        .where(Tentativa.participante_id == participante.id)
        .group_by(*chaves)
    ).all()
    return {
        tuple(linha[: len(chaves)]) if len(chaves) > 1 else linha[0]: {
            campo: getattr(linha, campo) for campo in ZERO
        }
        for linha in linhas
    }


@roteador.get("/tentativas", response_model=list[TentativaDetalhe])
def listar_tentativas(
    participante: ParticipanteDoProfissional,
    bd: BD,
    atividade: Atividade | None = None,
    limite: int = Query(50, ge=1, le=200),
    deslocamento: int = Query(0, ge=0),
) -> list[TentativaDetalhe]:
    """Respostas individuais, da mais recente para a mais antiga."""
    consulta = (
        select(Tentativa, Item)
        .join(Item, Item.id == Tentativa.item_id)
        .where(Tentativa.participante_id == participante.id)
        .order_by(Tentativa.criado_em.desc(), Tentativa.id)
        .limit(limite)
        .offset(deslocamento)
    )
    if atividade is not None:
        consulta = consulta.where(Item.atividade == atividade)
    return [
        TentativaDetalhe(
            id=t.id,
            sessao_id=t.sessao_id,
            criado_em=t.criado_em,
            codigo_item=item.codigo,
            atividade=item.atividade,
            tipo=item.tipo,
            resposta=t.resposta,
            texto_resposta=item.alternativas[t.resposta - 1],
            acertou=t.acertou,
            primeira_resposta=t.primeira_resposta,
            etapa_retorno=t.etapa_retorno,
        )
        for t, item in bd.execute(consulta)
    ]


@roteador.get("/progresso", response_model=ProgressoParticipante)
def obter_progresso(participante: ParticipanteDoProfissional, bd: BD) -> ProgressoParticipante:
    """Agregados por atividade, por tipo e por item (RF04), e a etapa atual de retorno de
    cada atividade (RF05). Atividades, tipos e itens sem resposta aparecem com zeros."""
    por_atividade = _agrupar(bd, participante, Item.atividade)
    por_tipo = _agrupar(bd, participante, Item.tipo)
    por_item = _agrupar(bd, participante, Item.codigo)
    ultimas = dict(
        bd.execute(
            select(Item.codigo, func.max(Tentativa.criado_em))
            .join(Item, Item.id == Tentativa.item_id)
            .where(Tentativa.participante_id == participante.id)
            .group_by(Item.codigo)
        ).all()
    )
    rotulos = {t.codigo: t.rotulo for t in bd.scalars(select(TipoItem))}
    itens = list(
        bd.scalars(select(Item).where(Item.ativo.is_(True)).order_by(Item.atividade, Item.ordem))
    )
    itens.sort(key=lambda i: (ORDEM_ATIVIDADES.index(i.atividade), i.ordem))
    preferencias = garantir_preferencias(bd, participante)
    bd.commit()

    return ProgressoParticipante(
        participante_id=participante.id,
        por_atividade=[
            ProgressoPorAtividade(
                atividade=atividade,
                etapa_trilha=ETAPA_TRILHA[atividade],
                **por_atividade.get(atividade, ZERO),
            )
            for atividade in ORDEM_ATIVIDADES
        ],
        por_tipo=[
            ProgressoPorTipo(
                tipo=tipo,
                atividade=atividade,
                rotulo=rotulos.get(tipo, tipo.value.capitalize()),
                **por_tipo.get(tipo, ZERO),
            )
            for atividade in ORDEM_ATIVIDADES
            for tipo in TIPOS_POR_ATIVIDADE[atividade]
        ],
        por_item=[
            ProgressoPorItem(
                codigo=item.codigo,
                atividade=item.atividade,
                tipo=item.tipo,
                ultima_resposta_em=ultimas.get(item.codigo),
                **por_item.get(item.codigo, ZERO),
            )
            for item in itens
        ],
        esvanecimento=[
            EstadoEsvanecimentoSaida(
                atividade=atividade,
                etapa=estado.etapa,
                contagem=estado.contagem,
                limite_consolidacao=preferencias.limite_consolidacao,
                limite_manutencao=preferencias.limite_manutencao,
            )
            for atividade in ORDEM_ATIVIDADES
            for estado in [estado_atual(bd, participante.id, atividade)]
        ],
    )
