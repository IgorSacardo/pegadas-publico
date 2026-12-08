"""Participantes: sem dado pessoal identificável, sempre do profissional logado."""

import re

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.dominio import Atividade, EtapaRetorno
from app.modelos import (
    REGEX_CODIGO,
    EstadoEsvanecimento,
    Participante,
    Preferencias,
    Sessao,
    Tentativa,
)


def test_criar_gera_codigo_e_preferencias_padrao(cliente_a, participante):
    assert re.fullmatch(REGEX_CODIGO.strip("^$"), participante["codigo"])
    assert participante["ativo"] is True
    assert participante["sessao_aberta"] is None
    preferencias = cliente_a.get(f"/api/participantes/{participante['id']}/preferencias")
    assert preferencias.status_code == 200


@pytest.mark.parametrize(
    "corpo",
    [
        {"nome": "Maria"},
        {"data_nascimento": "2015-01-01"},
        {"codigo": "ABC-DEF"},
        {"observacao": "x"},
    ],
)
def test_criacao_recusa_qualquer_campo(cliente_a, corpo):
    assert cliente_a.post("/api/participantes", json=corpo).status_code == 422


def test_banco_recusa_codigo_fora_do_formato(bd, profissional):
    # Mesmo que alguém pule a API, o banco não aceita nome no lugar do código.
    with pytest.raises(IntegrityError), bd.begin_nested():
        bd.add(Participante(profissional_id=profissional.id, codigo="Maria"))


def test_lista_so_os_participantes_do_profissional(cliente_a, cliente_b):
    for _ in range(2):
        cliente_a.post("/api/participantes")
    cliente_b.post("/api/participantes")
    assert len(cliente_a.get("/api/participantes").json()) == 2
    assert len(cliente_b.get("/api/participantes").json()) == 1


def test_arquivar_e_reativar(cliente_a, participante):
    url = f"/api/participantes/{participante['id']}"
    assert cliente_a.patch(url, json={"ativo": False}).json()["ativo"] is False
    assert cliente_a.get("/api/participantes").json() == []
    arquivados = cliente_a.get("/api/participantes", params={"incluir_arquivados": True}).json()
    assert [p["id"] for p in arquivados] == [participante["id"]]
    assert cliente_a.patch(url, json={"ativo": True}).json()["ativo"] is True


def test_lista_mostra_sessao_aberta(cliente_a, participante, sessao):
    [item] = cliente_a.get("/api/participantes").json()
    assert item["sessao_aberta"]["id"] == sessao["id"]
    assert item["sessao_aberta"]["status"] == "em_andamento"


def test_lista_resume_ultima_sessao_posicao_e_etapas(cliente_a, participante, conteudo):
    [novo] = cliente_a.get("/api/participantes").json()
    assert novo["ultima_sessao_em"] is None and novo["posicao_trilha"] is None
    assert novo["etapas"] == {"emocoes": None, "civilidade": None}

    sessao = cliente_a.post(f"/api/participantes/{participante['id']}/sessoes").json()
    base = f"/api/sessoes/{sessao['id']}"
    [antes] = cliente_a.get("/api/participantes").json()
    assert antes["posicao_trilha"] == {
        "concluida": False,
        "nome_etapa": None,
        "numero": None,
        "total": None,
    }
    cliente_a.post(f"{base}/estado/pular")
    cliente_a.post(f"{base}/marcador", json={"marcador": "folha"})
    cliente_a.post(f"{base}/avancar", json={"de": "trilha"})
    corpo = {"item_id": str(conteudo["E1"].id), "resposta": 1}
    cliente_a.post(f"{base}/respostas", json=corpo)
    cliente_a.post(f"{base}/avancar", json={"de": "item"})
    cliente_a.post(f"{base}/pausar")

    [item] = cliente_a.get("/api/participantes").json()
    assert item["ultima_sessao_em"] == sessao["iniciada_em"]
    assert item["posicao_trilha"] == {
        "concluida": False,
        "nome_etapa": "Emoções",
        "numero": 2,
        "total": 8,
    }
    assert item["etapas"] == {"emocoes": "aprendizagem", "civilidade": None}
    [registro] = cliente_a.get(f"/api/participantes/{participante['id']}/sessoes").json()
    assert registro["item_atual_codigo"] == "E2" and registro["status"] == "pausada"


def test_excluir_apaga_tudo_em_cascata(cliente_a, participante, sessao, conteudo, bd):
    bd.add_all(
        [
            Tentativa(
                sessao_id=sessao["id"],
                participante_id=participante["id"],
                item_id=conteudo["E1"].id,
                resposta=1,
                acertou=True,
                primeira_resposta=True,
                etapa_retorno=EtapaRetorno.APRENDIZAGEM,
            ),
            EstadoEsvanecimento(
                participante_id=participante["id"], atividade=Atividade.EMOCOES, contagem=1
            ),
        ]
    )
    bd.commit()
    url = f"/api/participantes/{participante['id']}"
    assert cliente_a.delete(url).status_code == 204
    assert cliente_a.get(url).status_code == 404
    for modelo in (Sessao, Tentativa, Preferencias, EstadoEsvanecimento):
        quantidade = bd.scalar(
            select(func.count())
            .select_from(modelo)
            .where(modelo.participante_id == participante["id"])
        )
        assert quantidade == 0, modelo.__name__
