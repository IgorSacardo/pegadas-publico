"""Modo participante: a tela atual e as ações (as regras estão em app/fluxo.py).

Todas as rotas pedem o login do profissional: o participante não tem conta, e a sessão
roda no navegador em que o profissional abriu.
"""

from fastapi import APIRouter

from app import fluxo
from app.dependencias import BD, SessaoDoProfissional
from app.erros import RESPOSTA_CONFLITO, RESPOSTAS_COMUNS
from app.esquemas import (
    EntradaAvancar,
    EntradaEstado,
    EntradaMarcador,
    EntradaResposta,
    TelaSessao,
)

roteador = APIRouter(
    prefix="/api/sessoes/{sessao_id}",
    tags=["modo participante"],
    responses=RESPOSTAS_COMUNS | RESPOSTA_CONFLITO,
)


@roteador.get("/tela", response_model=TelaSessao)
def obter_tela(sessao: SessaoDoProfissional, bd: BD) -> fluxo.TelaSessao:
    """Tela em que o participante está. Retomar a sessão volta exatamente aqui (RF06)."""
    return fluxo.tela_atual(bd, sessao)


@roteador.post("/estado", response_model=TelaSessao)
def registrar_estado(
    dados: EntradaEstado, sessao: SessaoDoProfissional, bd: BD
) -> fluxo.TelaSessao:
    """Resposta a "Como você está se sentindo agora?" (RF08). Só registra: sem retorno e
    sem efeito na trilha, na contagem ou na etapa de retorno."""
    return fluxo.registrar_estado(bd, sessao, dados.resposta)


@roteador.post("/estado/pular", response_model=TelaSessao)
def pular_estado(sessao: SessaoDoProfissional, bd: BD) -> fluxo.TelaSessao:
    """O profissional pula a tela do estado. Fica registrado que foi pulada."""
    return fluxo.pular_estado(bd, sessao)


@roteador.post("/marcador", response_model=TelaSessao)
def escolher_marcador(
    dados: EntradaMarcador, sessao: SessaoDoProfissional, bd: BD
) -> fluxo.TelaSessao:
    """Escolha do marcador no início da sessão (RNF08). Fica salvo para a próxima sessão."""
    return fluxo.escolher_marcador(bd, sessao, dados.marcador)


@roteador.post("/avancar", response_model=TelaSessao)
def avancar(dados: EntradaAvancar, sessao: SessaoDoProfissional, bd: BD) -> fluxo.TelaSessao:
    """O participante apertou Continuar. Se `de` não for a tela atual, nada muda."""
    return fluxo.avancar(bd, sessao, dados.de)


@roteador.post("/respostas", response_model=TelaSessao)
def responder(dados: EntradaResposta, sessao: SessaoDoProfissional, bd: BD) -> fluxo.TelaSessao:
    """Registra a resposta e devolve a tela com o retorno imediato (RF03, RF04, RF07)."""
    return fluxo.responder(bd, sessao, dados.item_id, dados.resposta)
