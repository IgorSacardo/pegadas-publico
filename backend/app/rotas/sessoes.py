"""Sessões de atendimento: iniciar, pausar, retomar e encerrar, e a observação do
profissional sobre como o participante estava no começo da sessão.

Ciclo de vida:  em_andamento ⇄ pausada → encerrada
- em_andamento que ninguém encerrou = sessão interrompida (o navegador fechou, por exemplo).
- Dá para retomar tanto em_andamento quanto pausada, do ponto onde parou.
- Só existe UMA sessão aberta por participante (o banco também garante).
- A trilha também encerra a sessão sozinha quando chega na conclusão (app/fluxo.py).
"""

import uuid

from fastapi import APIRouter
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.dependencias import BD, ParticipanteDoProfissional, SessaoDoProfissional
from app.dominio import StatusSessao
from app.erros import RESPOSTA_CONFLITO, RESPOSTAS_COMUNS, erro
from app.esquemas import EntradaObservacao, RegistroEstadoSaida, SessaoSaida
from app.modelos import AGORA, RegistroEstado, Sessao

roteador = APIRouter(tags=["sessões"], responses=RESPOSTAS_COMUNS)

# Ação → (status de origem permitidos, status de destino, mensagem quando não pode).
TRANSICOES: dict[str, tuple[frozenset[StatusSessao], StatusSessao, str]] = {
    "pausar": (
        frozenset({StatusSessao.EM_ANDAMENTO}),
        StatusSessao.PAUSADA,
        "Só uma sessão em andamento pode ser pausada.",
    ),
    "retomar": (
        frozenset({StatusSessao.EM_ANDAMENTO, StatusSessao.PAUSADA}),
        StatusSessao.EM_ANDAMENTO,
        "Esta sessão já foi encerrada. Inicie uma nova sessão.",
    ),
    "encerrar": (
        frozenset({StatusSessao.EM_ANDAMENTO, StatusSessao.PAUSADA}),
        StatusSessao.ENCERRADA,
        "Esta sessão já foi encerrada.",
    ),
}


def _sessao_aberta(bd: Session, participante_id: uuid.UUID) -> Sessao | None:
    return bd.scalar(
        select(Sessao).where(
            Sessao.participante_id == participante_id, Sessao.status != StatusSessao.ENCERRADA
        )
    )


def _exigir_em_andamento(sessao: Sessao) -> None:
    if sessao.status != StatusSessao.EM_ANDAMENTO:
        raise erro(409, "A sessão não está em andamento. Retome a sessão para continuar.")


def _aplicar_transicao(bd: Session, sessao: Sessao, acao: str) -> Sessao:
    origens, destino, mensagem = TRANSICOES[acao]
    if sessao.status not in origens:
        raise erro(409, mensagem)
    sessao.status = destino
    if destino == StatusSessao.ENCERRADA:
        sessao.encerrada_em = AGORA()
    sessao.atualizada_em = AGORA()
    bd.commit()
    bd.refresh(sessao)  # carrega os horários calculados pelo banco
    return sessao


@roteador.post(
    "/api/participantes/{participante_id}/sessoes",
    status_code=201,
    response_model=SessaoSaida,
    responses=RESPOSTA_CONFLITO,
)
def iniciar_sessao(participante: ParticipanteDoProfissional, bd: BD) -> Sessao:
    """O profissional inicia a sessão para o participante (que não faz login). A sessão
    começa na escolha do marcador (RNF08) e percorre a trilha desde a primeira parada.

    Se já houver sessão aberta, responde 409 com `sessao_id` para o painel oferecer
    "Retomar" — nunca duas atividades simultâneas para a mesma pessoa.
    """
    if not participante.ativo:
        raise erro(409, "Este participante está arquivado. Reative o cadastro para iniciar.")
    mensagem = "Já existe uma sessão aberta para este participante. Retome ou encerre essa sessão."
    aberta = _sessao_aberta(bd, participante.id)
    if aberta is not None:
        raise erro(409, mensagem, sessao_id=aberta.id)
    sessao = Sessao(participante_id=participante.id)
    bd.add(sessao)
    try:
        bd.commit()
    except IntegrityError:
        # Duas abas iniciando juntas: o índice único do banco barrou a segunda.
        bd.rollback()
        aberta = _sessao_aberta(bd, participante.id)
        raise erro(409, mensagem, sessao_id=aberta.id if aberta else None) from None
    bd.refresh(sessao)
    return sessao


@roteador.get("/api/participantes/{participante_id}/sessoes", response_model=list[SessaoSaida])
def listar_sessoes(participante: ParticipanteDoProfissional, bd: BD) -> list[Sessao]:
    """As 50 sessões mais recentes do participante, com o registro do estado (RF08)."""
    return list(
        bd.scalars(
            select(Sessao)
            .options(selectinload(Sessao.registro_estado), selectinload(Sessao.item_atual))
            .where(Sessao.participante_id == participante.id)
            .order_by(Sessao.iniciada_em.desc())
            .limit(50)
        )
    )


@roteador.get(
    "/api/participantes/{participante_id}/sessoes/aberta", response_model=SessaoSaida | None
)
def obter_sessao_aberta(participante: ParticipanteDoProfissional, bd: BD) -> Sessao | None:
    """Sessão em andamento ou pausada (para retomar), ou null se não houver."""
    return _sessao_aberta(bd, participante.id)


@roteador.get("/api/sessoes/{sessao_id}", response_model=SessaoSaida)
def obter_sessao(sessao: SessaoDoProfissional) -> Sessao:
    return sessao


@roteador.post(
    "/api/sessoes/{sessao_id}/pausar", response_model=SessaoSaida, responses=RESPOSTA_CONFLITO
)
def pausar_sessao(sessao: SessaoDoProfissional, bd: BD) -> Sessao:
    return _aplicar_transicao(bd, sessao, "pausar")


@roteador.post(
    "/api/sessoes/{sessao_id}/retomar", response_model=SessaoSaida, responses=RESPOSTA_CONFLITO
)
def retomar_sessao(sessao: SessaoDoProfissional, bd: BD) -> Sessao:
    """Volta para em_andamento. A tela do participante continua de onde parou."""
    return _aplicar_transicao(bd, sessao, "retomar")


@roteador.post(
    "/api/sessoes/{sessao_id}/encerrar", response_model=SessaoSaida, responses=RESPOSTA_CONFLITO
)
def encerrar_sessao(sessao: SessaoDoProfissional, bd: BD) -> Sessao:
    return _aplicar_transicao(bd, sessao, "encerrar")


@roteador.put("/api/sessoes/{sessao_id}/observacao", response_model=RegistroEstadoSaida)
def registrar_observacao(
    dados: EntradaObservacao, sessao: SessaoDoProfissional, bd: BD
) -> RegistroEstado:
    """Observação do profissional sobre o estado do participante (RF08), em qualquer
    sessão, aberta ou encerrada. null apaga. Não muda nada sozinha (configuração, trilha,
    esvanecimento)."""
    registro = sessao.registro_estado
    if registro is None:
        registro = RegistroEstado(sessao_id=sessao.id)
        bd.add(registro)
    registro.observacao_profissional = dados.observacao_profissional
    bd.commit()
    bd.refresh(registro)
    return registro
