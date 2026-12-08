"""O "como você está" do começo da sessão: a pergunta, o registro sem retorno, o "Pular",
a observação do profissional e a garantia de que nada disso mexe na trilha."""

import pytest

from app.modelos import RegistroEstado
from tests.test_fluxo import Participante

OPCOES = ["Alegre", "Triste", "Com raiva", "Com medo", "Calmo", "Não sei"]


@pytest.fixture
def p(cliente_a, sessao, conteudo) -> Participante:
    return Participante(cliente_a, sessao["id"], conteudo)


def _registro(cliente, sessao_id: str) -> dict | None:
    return cliente.get(f"/api/sessoes/{sessao_id}").json()["registro_estado"]


def test_primeira_tela_e_a_pergunta_com_as_seis_opcoes_em_ordem_fixa(p):
    tela = p.tela()
    assert tela["tela"] == "estado"
    assert tela["pergunta"] == "Como você está se sentindo agora?"
    assert [o["rotulo"] for o in tela["opcoes"]] == OPCOES
    assert tela["registrado"] is None


def test_resposta_so_registra_sem_retorno_e_segue_para_o_marcador(p, cliente_a, sessao):
    tela = p.estado("com_medo")
    # Sem certo ou errado: a tela continua a mesma, só com a escolha registrada.
    assert tela["tela"] == "estado" and tela["registrado"] == "com_medo"
    campos = {"tela", "sessao_id", "status", "trilha", "pergunta", "opcoes", "registrado"}
    assert set(tela) == campos | {"proxima_tela"}
    # Nenhum retorno sobre o sentimento: só o anúncio da próxima tela.
    assert tela["proxima_tela"] == "Próxima: escolha do marcador."
    registro = _registro(cliente_a, sessao["id"])
    assert registro["resposta_participante"] == "com_medo"
    assert registro["registrado_em"] is not None
    assert registro["observacao_profissional"] is None
    assert p.avancar("estado")["tela"] == "marcador"


def test_resposta_nao_muda_depois_de_registrada(p, cliente_a):
    p.estado("alegre")
    segunda = cliente_a.post(f"{p.base}/estado", json={"resposta": "triste"})
    assert segunda.status_code == 409
    assert p.tela()["registrado"] == "alegre"


def test_continuar_sem_responder_e_recusado(p, cliente_a):
    resposta = cliente_a.post(f"{p.base}/avancar", json={"de": "estado"})
    assert resposta.status_code == 409
    assert resposta.json()["detail"]["mensagem"] == "Escolha uma resposta antes de continuar."


def test_pular_registra_data_sem_resposta(p, cliente_a, sessao):
    assert p.pular_estado()["tela"] == "marcador"
    registro = _registro(cliente_a, sessao["id"])
    assert registro["resposta_participante"] is None and registro["registrado_em"] is not None


def test_pular_depois_de_responder_mantem_a_resposta(p, cliente_a, sessao):
    p.estado("calmo")
    assert p.pular_estado()["tela"] == "marcador"
    assert _registro(cliente_a, sessao["id"])["resposta_participante"] == "calmo"


def test_acoes_fora_da_tela_do_estado_nao_mudam_nada(p, cliente_a, sessao):
    p.pular_estado()
    marcador = p.tela()
    # Clique atrasado de outra aba: devolve a tela atual e o registro continua "pulado".
    assert p.estado("triste") == marcador
    assert p.pular_estado() == marcador
    assert _registro(cliente_a, sessao["id"])["resposta_participante"] is None


def test_retomada_volta_ao_estado_registrado(p, cliente_a):
    antes = p.estado("nao_sei")
    cliente_a.post(f"{p.base}/pausar")
    assert cliente_a.post(f"{p.base}/estado/pular").status_code == 409
    cliente_a.post(f"{p.base}/retomar")
    assert p.tela() == antes


def test_valor_fora_das_opcoes_e_recusado(p, cliente_a):
    for corpo in ({"resposta": "feliz"}, {"resposta": None}, {"resposta": "alegre", "nota": "x"}):
        assert cliente_a.post(f"{p.base}/estado", json=corpo).status_code == 422
    obs = {"observacao_profissional": "ansioso"}
    assert cliente_a.put(f"{p.base}/observacao", json=obs).status_code == 422


def test_resposta_nao_afeta_configuracao_trilha_nem_esvanecimento(p, cliente_a, participante):
    url = f"/api/participantes/{participante['id']}"
    antes = (cliente_a.get(f"{url}/preferencias").json(), cliente_a.get(f"{url}/progresso").json())
    p.estado("com_raiva")
    p.avancar("estado")
    depois = (cliente_a.get(f"{url}/preferencias").json(), cliente_a.get(f"{url}/progresso").json())
    assert depois == antes
    assert p.tela()["trilha"]["posicao"] == 0


def test_observacao_do_profissional_em_sessao_aberta_e_encerrada(p, cliente_a, sessao):
    url = f"{p.base}/observacao"
    # Antes de o participante passar pela tela: a linha nasce só com a observação.
    resposta = cliente_a.put(url, json={"observacao_profissional": "triste"})
    assert resposta.status_code == 200
    assert resposta.json() == {
        "resposta_participante": None,
        "observacao_profissional": "triste",
        "registrado_em": None,
    }
    # O participante responde depois: a observação continua.
    p.estado("alegre")
    registro = _registro(cliente_a, sessao["id"])
    assert registro["resposta_participante"] == "alegre"
    assert registro["observacao_profissional"] == "triste"
    # Sessão encerrada: a observação ainda pode ser mudada e apagada.
    cliente_a.post(f"{p.base}/encerrar")
    assert cliente_a.put(url, json={"observacao_profissional": "calmo"}).status_code == 200
    apagada = cliente_a.put(url, json={"observacao_profissional": None}).json()
    assert apagada["observacao_profissional"] is None
    assert apagada["resposta_participante"] == "alegre"


def test_lista_de_sessoes_traz_o_registro_de_cada_sessao(p, cliente_a, participante):
    p.estado("calmo")
    cliente_a.post(f"{p.base}/encerrar")
    url = f"/api/participantes/{participante['id']}/sessoes"
    nova = cliente_a.post(url).json()
    Participante(cliente_a, nova["id"], p.conteudo).pular_estado()
    sessoes = cliente_a.get(url).json()
    assert [s["registro_estado"]["resposta_participante"] for s in sessoes] == [None, "calmo"]
    assert all(s["registro_estado"]["registrado_em"] for s in sessoes)


def test_registro_sai_junto_com_a_sessao(p, cliente_a, participante, bd):
    p.estado("alegre")
    assert cliente_a.delete(f"/api/participantes/{participante['id']}").status_code == 204
    bd.expire_all()
    assert bd.query(RegistroEstado).count() == 0
