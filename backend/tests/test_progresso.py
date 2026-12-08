"""Progresso registrado e o que o painel mostra."""

from app.dominio import Atividade, EtapaRetorno
from app.modelos import EstadoEsvanecimento, Tentativa


def _responder(bd, sessao, participante, item, resposta, primeira=True):
    bd.add(
        Tentativa(
            sessao_id=sessao["id"],
            participante_id=participante["id"],
            item_id=item.id,
            resposta=resposta,
            acertou=resposta == item.indice_correto,
            primeira_resposta=primeira,
            etapa_retorno=EtapaRetorno.APRENDIZAGEM,
        )
    )
    bd.commit()


def test_progresso_sem_respostas_mostra_tudo_zerado(cliente_a, participante, conteudo):
    progresso = cliente_a.get(f"/api/participantes/{participante['id']}/progresso").json()
    assert [a["atividade"] for a in progresso["por_atividade"]] == ["emocoes", "civilidade"]
    assert [a["etapa_trilha"] for a in progresso["por_atividade"]] == ["A", "B"]
    assert len(progresso["por_tipo"]) == 7 and len(progresso["por_item"]) == 14
    assert progresso["por_item"][0]["codigo"] == "E1"
    assert progresso["por_item"][8]["codigo"] == "C1"
    assert all(t["respostas"] == 0 for t in progresso["por_tipo"])
    assert progresso["esvanecimento"] == [
        {
            "atividade": atividade,
            "etapa": "aprendizagem",
            "contagem": 0,
            "limite_consolidacao": 3,
            "limite_manutencao": 5,
        }
        for atividade in ("emocoes", "civilidade")
    ]


def test_progresso_por_atividade_tipo_e_item(bd, cliente_a, participante, sessao, conteudo):
    e1, e2, c1 = conteudo["E1"], conteudo["E2"], conteudo["C1"]
    _responder(bd, sessao, participante, e1, 2)  # erro (primeira resposta)
    _responder(bd, sessao, participante, e1, 1, primeira=False)  # acerto na nova tentativa
    _responder(bd, sessao, participante, e2, 2)  # acerto
    _responder(bd, sessao, participante, c1, 1)  # acerto
    bd.add(
        EstadoEsvanecimento(
            participante_id=participante["id"],
            atividade=Atividade.CIVILIDADE,
            etapa=EtapaRetorno.CONSOLIDACAO,
            contagem=3,
        )
    )
    bd.commit()

    progresso = cliente_a.get(f"/api/participantes/{participante['id']}/progresso").json()
    emocoes = progresso["por_atividade"][0]
    assert emocoes | {"atividade": "emocoes"} == {
        "atividade": "emocoes",
        "etapa_trilha": "A",
        "respostas": 3,
        "acertos": 2,
        "erros": 1,
        "primeiras_respostas": 2,
        "acertos_na_primeira": 1,
    }
    alegria = next(t for t in progresso["por_tipo"] if t["tipo"] == "alegria")
    assert (alegria["rotulo"], alegria["respostas"], alegria["acertos_na_primeira"]) == (
        "Alegria",
        3,
        1,
    )
    item_e1 = progresso["por_item"][0]
    assert (item_e1["respostas"], item_e1["erros"]) == (2, 1)
    assert item_e1["ultima_resposta_em"] is not None
    assert progresso["esvanecimento"][1]["etapa"] == "consolidacao"

    respostas = cliente_a.get(f"/api/participantes/{participante['id']}/tentativas").json()
    assert [r["codigo_item"] for r in respostas] == ["C1", "E2", "E1", "E1"]
    assert respostas[-1]["texto_resposta"] == "Tristeza"
    filtradas = cliente_a.get(
        f"/api/participantes/{participante['id']}/tentativas", params={"atividade": "civilidade"}
    ).json()
    assert [r["codigo_item"] for r in filtradas] == ["C1"]
