"""Ciclo de vida das sessões de atendimento: iniciar, pausar, retomar, encerrar."""

import pytest
from sqlalchemy.exc import IntegrityError

from app.dominio import StatusSessao
from app.modelos import Sessao


def test_iniciar_sessao(sessao, participante):
    assert sessao["status"] == "em_andamento"
    assert sessao["participante_id"] == participante["id"]
    assert sessao["encerrada_em"] is None and sessao["concluida"] is False


def test_segunda_sessao_aberta_conflita_e_indica_qual_retomar(cliente_a, participante, sessao):
    resposta = cliente_a.post(f"/api/participantes/{participante['id']}/sessoes")
    assert resposta.status_code == 409
    assert resposta.json()["detail"]["sessao_id"] == sessao["id"]


@pytest.mark.parametrize("status", [StatusSessao.EM_ANDAMENTO, StatusSessao.PAUSADA])
def test_banco_impede_duas_sessoes_abertas(bd, cliente_a, participante, sessao, status):
    # O próprio banco garante isso (índice único parcial), sem depender da API.
    with pytest.raises(IntegrityError), bd.begin_nested():
        bd.add(Sessao(participante_id=participante["id"], status=status))


def test_pausar_e_retomar(cliente_a, sessao, participante):
    base = f"/api/sessoes/{sessao['id']}"
    assert cliente_a.post(f"{base}/pausar").json()["status"] == "pausada"
    assert cliente_a.post(f"{base}/pausar").status_code == 409
    aberta = cliente_a.get(f"/api/participantes/{participante['id']}/sessoes/aberta").json()
    assert aberta["id"] == sessao["id"] and aberta["status"] == "pausada"
    assert cliente_a.post(f"{base}/retomar").json()["status"] == "em_andamento"


def test_encerrar_libera_nova_sessao(cliente_a, sessao, participante):
    base = f"/api/sessoes/{sessao['id']}"
    encerrada = cliente_a.post(f"{base}/encerrar").json()
    assert encerrada["status"] == "encerrada" and encerrada["encerrada_em"] is not None
    assert cliente_a.post(f"{base}/encerrar").status_code == 409
    assert cliente_a.post(f"{base}/retomar").status_code == 409
    assert cliente_a.get(f"/api/participantes/{participante['id']}/sessoes/aberta").json() is None
    assert cliente_a.post(f"/api/participantes/{participante['id']}/sessoes").status_code == 201


def test_lista_sessoes_mais_recente_primeiro(cliente_a, participante, sessao):
    cliente_a.post(f"/api/sessoes/{sessao['id']}/encerrar")
    nova = cliente_a.post(f"/api/participantes/{participante['id']}/sessoes").json()
    ids = [
        s["id"] for s in cliente_a.get(f"/api/participantes/{participante['id']}/sessoes").json()
    ]
    assert ids == [nova["id"], sessao["id"]]


def test_participante_arquivado_nao_inicia_sessao(cliente_a, participante):
    cliente_a.patch(f"/api/participantes/{participante['id']}", json={"ativo": False})
    assert cliente_a.post(f"/api/participantes/{participante['id']}/sessoes").status_code == 409
