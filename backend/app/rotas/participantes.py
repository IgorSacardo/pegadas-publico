"""Participantes do profissional logado."""

from fastapi import APIRouter
from sqlalchemy import and_, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.dependencias import BD, ParticipanteDoProfissional, ProfissionalAtual
from app.dominio import NOME_ETAPA, Atividade, StatusSessao
from app.erros import RESPOSTAS_COMUNS, erro
from app.esquemas import (
    AtualizacaoParticipante,
    CriacaoParticipante,
    EtapasAtuais,
    ParticipanteSaida,
    PosicaoTrilha,
    SessaoResumo,
)
from app.modelos import EstadoEsvanecimento, Item, Participante, Preferencias, Sessao
from app.seguranca import gerar_codigo_participante

roteador = APIRouter(
    prefix="/api/participantes", tags=["participantes"], responses=RESPOSTAS_COMUNS
)

TENTATIVAS_GERAR_CODIGO = 5


def _posicao(bd: Session, sessao: Sessao) -> PosicaoTrilha:
    """Onde a sessão está ou parou: "Emoções, 5 de 8", trilha concluída ou antes da 1ª
    pergunta."""
    item = sessao.item_atual
    if sessao.concluida or item is None:
        return PosicaoTrilha(concluida=sessao.concluida, nome_etapa=None, numero=None, total=None)
    total = bd.scalar(
        select(func.count()).where(Item.ativo.is_(True), Item.atividade == item.atividade)
    )
    return PosicaoTrilha(
        concluida=False, nome_etapa=NOME_ETAPA[item.atividade], numero=item.ordem, total=total
    )


def _montar_saida(
    bd: Session, participante: Participante, sessao_aberta: Sessao | None
) -> ParticipanteSaida:
    """Participante com o resumo da lista do painel: última sessão, onde parou e as etapas
    de retorno atuais. Não compara um participante com outro."""
    saida = ParticipanteSaida.model_validate(participante)
    saida.sessao_aberta = SessaoResumo.model_validate(sessao_aberta) if sessao_aberta else None
    ultima = bd.scalar(
        select(Sessao)
        .where(Sessao.participante_id == participante.id)
        .order_by(Sessao.iniciada_em.desc())
        .limit(1)
    )
    if ultima is not None:
        saida.ultima_sessao_em = ultima.iniciada_em
        saida.posicao_trilha = _posicao(bd, ultima)
    etapas = {
        e.atividade: e.etapa
        for e in bd.scalars(
            select(EstadoEsvanecimento).where(
                EstadoEsvanecimento.participante_id == participante.id
            )
        )
    }
    saida.etapas = EtapasAtuais(
        emocoes=etapas.get(Atividade.EMOCOES), civilidade=etapas.get(Atividade.CIVILIDADE)
    )
    return saida


def _sessao_aberta(bd: Session, participante: Participante) -> Sessao | None:
    return bd.scalar(
        select(Sessao).where(
            Sessao.participante_id == participante.id, Sessao.status != StatusSessao.ENCERRADA
        )
    )


@roteador.get("", response_model=list[ParticipanteSaida])
def listar_participantes(
    bd: BD, profissional: ProfissionalAtual, incluir_arquivados: bool = False
) -> list[ParticipanteSaida]:
    consulta = (
        select(Participante, Sessao)
        .outerjoin(
            Sessao,
            and_(
                Sessao.participante_id == Participante.id,
                Sessao.status != StatusSessao.ENCERRADA,
            ),
        )
        .where(Participante.profissional_id == profissional.id)
        .order_by(Participante.criado_em)
    )
    if not incluir_arquivados:
        consulta = consulta.where(Participante.ativo.is_(True))
    return [
        _montar_saida(bd, participante, sessao) for participante, sessao in bd.execute(consulta)
    ]


@roteador.post("", status_code=201, response_model=ParticipanteSaida)
def criar_participante(
    bd: BD, profissional: ProfissionalAtual, dados: CriacaoParticipante | None = None
) -> ParticipanteSaida:
    """Cria um participante com código gerado e preferências padrão.

    O corpo, se enviado, precisa ser {} — qualquer campo (ex.: "nome") é recusado com 422.
    """
    for _ in range(TENTATIVAS_GERAR_CODIGO):
        participante = Participante(
            profissional_id=profissional.id,
            codigo=gerar_codigo_participante(),
            preferencias=Preferencias(),
        )
        try:
            with bd.begin_nested():
                bd.add(participante)
        except IntegrityError:
            continue  # código repetido (quase nunca acontece): gera outro
        bd.commit()
        return _montar_saida(bd, participante, None)
    raise erro(500, "Não foi possível gerar um código único. Tente de novo.")


@roteador.get("/{participante_id}", response_model=ParticipanteSaida)
def obter_participante(participante: ParticipanteDoProfissional, bd: BD) -> ParticipanteSaida:
    return _montar_saida(bd, participante, _sessao_aberta(bd, participante))


@roteador.patch("/{participante_id}", response_model=ParticipanteSaida)
def atualizar_participante(
    dados: AtualizacaoParticipante, participante: ParticipanteDoProfissional, bd: BD
) -> ParticipanteSaida:
    """Arquiva (ativo=false) ou reativa. Arquivar preserva todo o histórico."""
    participante.ativo = dados.ativo
    bd.commit()
    return _montar_saida(bd, participante, _sessao_aberta(bd, participante))


@roteador.delete("/{participante_id}", status_code=204)
def excluir_participante(participante: ParticipanteDoProfissional, bd: BD) -> None:
    """Exclusão DEFINITIVA, em cascata: preferências, esvanecimento, sessões e tentativas.

    Existe para atender à retirada do consentimento pelo responsável (LGPD, art. 18).
    Para apenas tirar da lista, use PATCH com ativo=false.
    """
    bd.delete(participante)
    bd.commit()
