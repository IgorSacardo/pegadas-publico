"""Um profissional nunca alcança dados de outro (nem descobre que existem)."""

from tests.test_preferencias import PADROES


def test_profissional_nao_acessa_nada_de_outro(cliente_a, cliente_b, participante, sessao):
    p, s = participante["id"], sessao["id"]
    tentativas_de_b = [
        ("GET", f"/api/participantes/{p}", None),
        ("PATCH", f"/api/participantes/{p}", {"ativo": False}),
        ("DELETE", f"/api/participantes/{p}", None),
        ("GET", f"/api/participantes/{p}/preferencias", None),
        ("PUT", f"/api/participantes/{p}/preferencias", PADROES),
        ("POST", f"/api/participantes/{p}/sessoes", None),
        ("GET", f"/api/participantes/{p}/sessoes", None),
        ("GET", f"/api/participantes/{p}/sessoes/aberta", None),
        ("GET", f"/api/participantes/{p}/tentativas", None),
        ("GET", f"/api/participantes/{p}/progresso", None),
        ("GET", f"/api/sessoes/{s}", None),
        ("POST", f"/api/sessoes/{s}/pausar", None),
        ("POST", f"/api/sessoes/{s}/retomar", None),
        ("POST", f"/api/sessoes/{s}/encerrar", None),
        ("GET", f"/api/sessoes/{s}/tela", None),
        ("POST", f"/api/sessoes/{s}/estado", {"resposta": "alegre"}),
        ("POST", f"/api/sessoes/{s}/estado/pular", None),
        ("PUT", f"/api/sessoes/{s}/observacao", {"observacao_profissional": "calmo"}),
        ("POST", f"/api/sessoes/{s}/marcador", {"marcador": "folha"}),
        ("POST", f"/api/sessoes/{s}/avancar", {"de": "marcador"}),
        ("POST", f"/api/sessoes/{s}/respostas", {"item_id": s, "resposta": 1}),
    ]
    for metodo, url, corpo in tentativas_de_b:
        resposta = cliente_b.request(metodo, url, json=corpo)
        # 404, não 403: B não fica sabendo que o registro existe.
        assert resposta.status_code == 404, f"{metodo} {url} -> {resposta.status_code}"

    # E nada do que B tentou mudou os dados de A.
    assert cliente_a.get(f"/api/participantes/{p}").json()["ativo"] is True
    assert cliente_a.get(f"/api/sessoes/{s}").json()["status"] == "em_andamento"
    assert cliente_a.get(f"/api/participantes/{p}/tentativas").json() == []
    assert cliente_a.get(f"/api/sessoes/{s}").json()["registro_estado"] is None
