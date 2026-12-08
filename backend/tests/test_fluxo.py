"""Modo participante de ponta a ponta pela API: trilha, retorno, esvanecimento, resumo,
conclusão e retomada exata."""

import re

import pytest

from app.dominio import Atividade, EtapaRetorno
from app.modelos import EstadoEsvanecimento
from tests.conftest import ler_conteudo

ORDEM = [*(f"E{n}" for n in range(1, 9)), *(f"C{n}" for n in range(1, 7))]


class Participante:
    """Atalhos para o modo participante de uma sessão."""

    def __init__(self, cliente, sessao_id: str, conteudo):
        self.cliente, self.base, self.conteudo = cliente, f"/api/sessoes/{sessao_id}", conteudo

    def tela(self) -> dict:
        resposta = self.cliente.get(f"{self.base}/tela")
        assert resposta.status_code == 200, resposta.text
        return resposta.json()

    def estado(self, resposta="calmo") -> dict:
        return self._ok(self.cliente.post(f"{self.base}/estado", json={"resposta": resposta}))

    def pular_estado(self) -> dict:
        return self._ok(self.cliente.post(f"{self.base}/estado/pular"))

    def marcador(self, marcador="pegada") -> dict:
        return self._ok(self.cliente.post(f"{self.base}/marcador", json={"marcador": marcador}))

    def avancar(self, de: str) -> dict:
        return self._ok(self.cliente.post(f"{self.base}/avancar", json={"de": de}))

    def responder(self, codigo: str, certa: bool = True, resposta: int | None = None) -> dict:
        item = self.conteudo[codigo]
        if resposta is None:
            resposta = item.indice_correto if certa else item.indice_correto % 3 + 1
        corpo = {"item_id": str(item.id), "resposta": resposta}
        return self._ok(self.cliente.post(f"{self.base}/respostas", json=corpo))

    def ate_o_item(self) -> dict:
        """Sai da tela atual (estado, marcador, trilha, retorno de acerto, resumo) até o
        próximo item."""
        tela = self.tela()
        while tela["tela"] != "item" or (tela["retorno"] or {}).get("final"):
            if tela["tela"] == "estado":
                tela = self.pular_estado()
            elif tela["tela"] == "marcador":
                tela = self.marcador()
            else:
                tela = self.avancar(tela["tela"])
        return tela

    @staticmethod
    def _ok(resposta) -> dict:
        assert resposta.status_code == 200, resposta.text
        return resposta.json()


@pytest.fixture
def p(cliente_a, sessao, conteudo) -> Participante:
    return Participante(cliente_a, sessao["id"], conteudo)


def test_sessao_comeca_no_estado_e_segue_para_o_marcador_com_o_ultimo_escolhido(
    p, cliente_a, participante
):
    assert p.tela()["tela"] == "estado"
    p.estado("alegre")
    tela = p.avancar("estado")
    assert tela["tela"] == "marcador" and tela["trilha"]["marcador"] == "pegada"
    assert tela["trilha"]["posicao"] == 0 and len(tela["trilha"]["paradas"]) == 14
    trilha = p.marcador("folha")
    assert trilha["tela"] == "trilha" and trilha["trilha"]["marcador"] == "folha"
    assert trilha["anuncio"] == "Próxima: pergunta 1 de 8 de Emoções"
    url = f"/api/participantes/{participante['id']}/preferencias"
    assert cliente_a.get(url).json()["marcador"] == "folha"


def test_item_chega_sem_gabarito(p):
    tela = p.ate_o_item()
    assert tela["item"]["codigo"] == "E1" and tela["retorno"] is None
    assert tela["item"]["alternativas"] == ["Alegria", "Tristeza", "Medo"]
    assert tela["item"]["imagem"] == "/estimulos/E1.png"
    texto = str(tela)
    assert "indice_correto" not in texto and "explicacao" not in texto and "pista" not in texto


def test_acerto_na_aprendizagem_explica_trava_e_segue_direto_para_a_proxima(p, conteudo):
    p.ate_o_item()
    tela = p.responder("E1")
    retorno = tela["retorno"]
    assert retorno["acertou"] and retorno["etapa_retorno"] == "aprendizagem"
    assert retorno["linhas"] == [conteudo["E1"].explicacao_acerto]
    assert retorno["linhas"][0].startswith("Resposta certa. ")
    assert retorno["resposta_esperada"] is None and not retorno["marcador_andou"]
    # Item concluído: não aceita outra resposta.
    corpo = {"item_id": str(conteudo["E1"].id), "resposta": 2}
    assert p.cliente.post(f"{p.base}/respostas", json=corpo).status_code == 409

    # Entre perguntas da mesma etapa não há mapa: Continuar leva direto à próxima.
    proxima = p.avancar("item")
    assert proxima["tela"] == "item" and proxima["item"]["codigo"] == "E2"
    assert proxima["trilha"]["posicao"] == 1
    assert proxima["trilha"]["paradas"][0]["concluida"] is True


def _participante_id(p, cliente) -> str:
    return cliente.get(p.base).json()["participante_id"]


def test_primeiro_erro_da_pista_e_desabilita_a_alternativa(p, conteudo, cliente_a):
    p.ate_o_item()
    tela = p.responder("E1", resposta=2)  # Tristeza
    retorno = tela["retorno"]
    assert retorno["linhas"] == ["Não é tristeza. Repare no sorriso."]
    assert not retorno["final"] and retorno["resposta_esperada"] is None
    assert tela["tentadas"] == [2]
    # A alternativa errada não pode ser escolhida de novo, e não dá para pular.
    corpo = {"item_id": str(conteudo["E1"].id), "resposta": 2}
    assert p.cliente.post(f"{p.base}/respostas", json=corpo).status_code == 409
    assert p.cliente.post(f"{p.base}/avancar", json={"de": "item"}).status_code == 409

    # Acerto depois da pista: "Isso.", conclui o item, não soma na contagem.
    tela = p.responder("E1")
    assert tela["retorno"]["linhas"] == ["Isso."] and tela["retorno"]["final"]
    pid = _participante_id(p, cliente_a)
    respostas = cliente_a.get(f"/api/participantes/{pid}/tentativas").json()
    assert [(r["acertou"], r["primeira_resposta"]) for r in respostas] == [
        (True, False),
        (False, True),
    ]
    progresso = cliente_a.get(f"/api/participantes/{pid}/progresso").json()
    assert (progresso["esvanecimento"][0]["etapa"], progresso["esvanecimento"][0]["contagem"]) == (
        "aprendizagem",
        0,
    )
    proxima = p.avancar("item")
    assert proxima["item"]["codigo"] == "E2" and proxima["trilha"]["posicao"] == 1


def test_segundo_erro_explica_e_so_a_correta_fica_disponivel(p, conteudo, cliente_a):
    p.ate_o_item()
    p.responder("E1", resposta=2)  # Tristeza
    tela = p.responder("E1", resposta=3)  # Medo
    retorno = tela["retorno"]
    assert retorno["linhas"] == [
        "É alegria. O sorriso largo e as bochechas levantadas mostram alegria."
        " Escolha a opção destacada para continuar."
    ]
    assert not retorno["final"] and retorno["resposta_esperada"] == 1
    # As duas erradas ficam indisponíveis: só a correta pode ser escolhida.
    assert tela["tentadas"] == [2, 3]
    corpo = {"item_id": str(conteudo["E1"].id), "resposta": 3}
    assert p.cliente.post(f"{p.base}/respostas", json=corpo).status_code == 409
    # Sem Continuar: o item só termina quando a correta é escolhida.
    assert p.cliente.post(f"{p.base}/avancar", json={"de": "item"}).status_code == 409
    # Recarregar no meio volta para o mesmo retorno.
    assert p.tela() == tela

    tela = p.responder("E1")
    assert tela["retorno"]["linhas"] == ["Isso."] and tela["retorno"]["final"]
    assert tela["retorno"]["resposta_esperada"] is None
    proxima = p.avancar("item")
    assert proxima["item"]["codigo"] == "E2"
    assert proxima["trilha"]["paradas"][0]["concluida"] is True
    # A tentativa fica registrada, mas não soma na contagem nem derruba de novo a etapa.
    pid = _participante_id(p, cliente_a)
    respostas = cliente_a.get(f"/api/participantes/{pid}/tentativas").json()
    assert [(r["acertou"], r["primeira_resposta"]) for r in respostas] == [
        (True, False),
        (False, False),
        (False, True),
    ]
    esvanecimento = cliente_a.get(f"/api/participantes/{pid}/progresso").json()["esvanecimento"]
    assert (esvanecimento[0]["etapa"], esvanecimento[0]["contagem"]) == ("aprendizagem", 0)


def test_segundo_erro_em_civilidade(p, conteudo):
    for codigo in ORDEM[:10]:  # E1 a C2
        p.ate_o_item()
        p.responder(codigo)
    assert p.ate_o_item()["item"]["codigo"] == "C3"
    p.responder("C3", resposta=1)
    tela = p.responder("C3", resposta=2)
    # A última frase é a mesma em Emoções e em Civilidade: não repete a alternativa longa.
    assert tela["retorno"]["linhas"] == [
        "É dizer “Obrigado!”. "
        + conteudo["C3"].explicacao_erro
        + " Escolha a opção destacada para continuar."
    ]


def test_civilidade_verificacao_literal(p, conteudo):
    for codigo in ORDEM[:8]:
        p.ate_o_item()
        p.responder(codigo)
    p.ate_o_item()
    tela = p.responder("C1", resposta=2)
    assert tela["item"]["nome_etapa"] == "Civilidade"
    assert tela["retorno"]["linhas"] == ["Não é dizer “Obrigado!”. Ela acenou para ele."]


def test_esvanecimento_ao_longo_da_etapa_a(p, conteudo):
    retornos, depois = {}, {}
    for codigo in ORDEM[:7]:
        p.ate_o_item()
        retornos[codigo] = p.responder(codigo)
        depois[codigo] = p.avancar("item")
    # 1º e 2º acertos: explicação completa, e Continuar leva direto à próxima pergunta.
    assert retornos["E2"]["retorno"]["linhas"] == [conteudo["E2"].explicacao_acerto]
    assert depois["E2"]["tela"] == "item"
    # O 3º acerto ainda explica; a mudança ganha tela própria antes da pergunta seguinte.
    assert retornos["E3"]["retorno"]["linhas"] == [conteudo["E3"].explicacao_acerto]
    assert depois["E3"]["tela"] == "aviso"
    assert depois["E3"]["anuncio"] == "A partir de agora, a confirmação vai ser mais curta."
    assert depois["E3"]["rotulo_barra"] == "Emoções — pergunta 4 de 8"
    # Consolidação: confirmação + pista, numa linha. O 5º acerto avisa da Manutenção.
    assert retornos["E4"]["retorno"]["linhas"] == ["Resposta certa. Repare nos cantos da boca."]
    assert depois["E4"]["tela"] == "item"
    assert retornos["E5"]["retorno"]["etapa_retorno"] == "consolidacao"
    assert "marcador só anda" in depois["E5"]["anuncio"]
    # Manutenção: o acerto fica na tela da pergunta, sem texto; só o marcador anda na barra.
    e6 = retornos["E6"]
    assert e6["tela"] == "item" and e6["retorno"]["etapa_retorno"] == "manutencao"
    assert e6["retorno"]["linhas"] == [] and e6["retorno"]["marcador_andou"]
    assert e6["retorno"]["final"] and e6["trilha"]["paradas"][5]["concluida"]
    assert depois["E6"]["tela"] == "item" and depois["E6"]["item"]["codigo"] == "E7"


def _comecar_em(bd, participante, etapa: EtapaRetorno, contagem: int) -> None:
    bd.add(
        EstadoEsvanecimento(
            participante_id=participante["id"],
            atividade=Atividade.EMOCOES,
            etapa=etapa,
            contagem=contagem,
        )
    )
    bd.commit()


def test_erro_na_manutencao_cai_no_primeiro_erro_e_avisa_depois_do_item(
    p, bd, participante, conteudo
):
    _comecar_em(bd, participante, EtapaRetorno.MANUTENCAO, 6)
    p.ate_o_item()
    tela = p.responder("E1", certa=False)
    assert tela["retorno"]["etapa_retorno"] == "manutencao"
    # A queda acontece já no 1º erro...
    estado = bd.get(EstadoEsvanecimento, (participante["id"], Atividade.EMOCOES))
    bd.refresh(estado)
    assert (estado.etapa, estado.contagem) == (EtapaRetorno.CONSOLIDACAO, 3)
    # ...mas o aviso só vem depois que o item termina, nunca junto com a pista.
    assert p.tela()["tela"] == "item"
    tela = p.responder("E1")
    assert tela["retorno"]["linhas"] == ["Isso."]
    aviso = p.avancar("item")
    assert aviso["tela"] == "aviso"
    assert aviso["anuncio"] == "A partir de agora, a confirmação vai ter uma pista."
    # Recarregar no aviso volta para o aviso, e Continuar leva para a próxima pergunta.
    assert p.tela() == aviso
    assert p.avancar("aviso")["item"]["codigo"] == "E2"
    bd.refresh(estado)
    assert estado.contagem == 3


def test_aviso_da_queda_tambem_vem_depois_do_segundo_erro(p, bd, participante):
    _comecar_em(bd, participante, EtapaRetorno.CONSOLIDACAO, 4)
    p.ate_o_item()
    p.responder("E1", resposta=2)
    p.responder("E1", resposta=3)
    tela = p.responder("E1")
    assert tela["retorno"]["final"]
    aviso = p.avancar("item")
    assert aviso["anuncio"] == "A partir de agora, a confirmação vai ter a explicação completa."


def test_mapa_so_nas_viradas(p):
    """O mapa aparece no início, na troca de etapa e no fim; nunca entre duas perguntas."""
    telas = []
    tela = p.tela()
    while tela["tela"] != "conclusao":
        telas.append(tela)
        if tela["tela"] == "estado":
            tela = p.pular_estado()
        elif tela["tela"] == "marcador":
            tela = p.marcador()
        elif tela["tela"] == "item" and not tela["retorno"]:
            tela = p.responder(tela["item"]["codigo"])
        else:
            tela = p.avancar(tela["tela"])
    anuncios = [t["anuncio"] for t in telas if t["tela"] == "trilha"]
    assert anuncios == [
        "Próxima: pergunta 1 de 8 de Emoções",
        "Próxima: resumo de Emoções",
        "Próxima: pergunta 1 de 6 de Civilidade",
        "Próxima: resumo de Civilidade",
        "Próxima: fim da trilha",
    ]


def test_trilha_completa_resumos_conclusao_e_nova_sessao(p, cliente_a, participante, conteudo):
    erros = {"E1", "C3"}
    resumos = {}
    for codigo in ORDEM:
        tela = p.ate_o_item()
        assert tela["item"]["codigo"] == codigo
        if codigo in erros:
            p.responder(codigo, certa=False)
        tela = p.responder(codigo)
        if codigo in ("E8", "C6"):
            tela = p.avancar("item")
            if tela["tela"] == "aviso":
                tela = p.avancar("aviso")
            assert (
                tela["anuncio"]
                == f"Próxima: resumo de {'Emoções' if codigo == 'E8' else 'Civilidade'}"
            )
            resumo = p.avancar("trilha")
            assert resumo["tela"] == "resumo"
            resumos[resumo["etapa_trilha"]] = resumo

    # Resumo sem contagem: todos os tipos, em ordem fixa, com a justificativa.
    assert [linha["tipo"] for linha in resumos["A"]["linhas"]] == [
        "alegria",
        "tristeza",
        "raiva",
        "medo",
    ]
    assert resumos["A"]["linhas"][0]["justificativa"].startswith("Sorriso largo")
    assert resumos["A"]["trilha"]["etapas_concluidas"] == ["A"]
    assert resumos["A"]["trilha"]["proxima_etapa"] == "B"
    assert [linha["tipo"] for linha in resumos["B"]["linhas"]] == [
        "cumprimentar",
        "agradecer",
        "pedir",
    ]

    trilha = p.avancar("resumo")
    assert trilha["anuncio"] == "Próxima: fim da trilha"
    assert trilha["trilha"]["etapas_concluidas"] == ["A", "B"]
    fim = p.avancar("trilha")
    assert fim["tela"] == "conclusao" and fim["status"] == "encerrada"
    assert p.tela()["tela"] == "conclusao"
    sessao = cliente_a.get(p.base).json()
    assert sessao["concluida"] is True and sessao["encerrada_em"] is not None

    # Sessão seguinte: a trilha recomeça do início; o esvanecimento continua.
    nova = cliente_a.post(f"/api/participantes/{participante['id']}/sessoes").json()
    p2 = Participante(cliente_a, nova["id"], conteudo)
    assert p2.tela()["tela"] == "estado" and p2.tela()["trilha"]["posicao"] == 0
    assert p2.ate_o_item()["item"]["codigo"] == "E1"
    progresso = cliente_a.get(f"/api/participantes/{participante['id']}/progresso").json()
    # Emoções: erro no E1, depois 7 acertos (E2-E8) → Manutenção. Civilidade: erro no C3
    # zera; C4-C6 são 3 acertos → Consolidação.
    assert [(e["etapa"], e["contagem"]) for e in progresso["esvanecimento"]] == [
        ("manutencao", 7),
        ("consolidacao", 3),
    ]


def test_retomada_exatamente_no_retorno_nao_lido(p, cliente_a, participante, conteudo):
    p.ate_o_item()
    antes = p.responder("E1", certa=False)
    # Navegador fechou: a tela volta igual, com o mesmo retorno.
    assert p.tela() == antes
    # Pausada: a tela é a mesma, mas nenhuma ação vale até retomar.
    cliente_a.post(f"{p.base}/pausar")
    corpo = {"item_id": str(conteudo["E1"].id), "resposta": 1}
    assert cliente_a.post(f"{p.base}/respostas", json=corpo).status_code == 409
    assert p.tela()["retorno"] == antes["retorno"]
    cliente_a.post(f"{p.base}/retomar")
    assert p.tela() == antes | {"status": "em_andamento"}


def test_continuar_de_tela_antiga_nao_muda_nada(p):
    p.pular_estado()
    trilha = p.marcador()
    item = p.avancar("trilha")
    # Clique duplo em Continuar na trilha: a segunda chamada só devolve a tela atual.
    assert p.avancar("trilha") == item
    assert trilha["tela"] == "trilha" and item["tela"] == "item"


def test_resposta_de_outro_item_e_recusada(p, conteudo):
    p.ate_o_item()
    corpo = {"item_id": str(conteudo["E2"].id), "resposta": 2}
    assert p.cliente.post(f"{p.base}/respostas", json=corpo).status_code == 409
    corpo = {"item_id": str(conteudo["E1"].id), "resposta": 4}
    assert p.cliente.post(f"{p.base}/respostas", json=corpo).status_code == 422


def test_sem_conteudo_carregado_a_tela_explica(cliente_a, sessao):
    resposta = cliente_a.get(f"/api/sessoes/{sessao['id']}/tela")
    assert resposta.status_code == 409
    assert "carregar-conteudo" in resposta.json()["detail"]["mensagem"]


# ----- Próxima tela, ritmo e resumo sem contagem -----


def _definir_ritmo(cliente, participante_id: str, ritmo: str) -> None:
    url = f"/api/participantes/{participante_id}/preferencias"
    preferencias = cliente.get(url).json() | {"ritmo": ritmo}
    assert cliente.put(url, json=preferencias).status_code == 200


def _anuncia(texto: str | None, seguinte: dict) -> bool:
    """O texto de `proxima_tela` corresponde à tela que de fato veio depois?"""
    if texto == "Próxima: escolha do marcador.":
        return seguinte["tela"] == "marcador"
    if texto == "Próxima: mapa da trilha.":
        return seguinte["tela"] == "trilha"
    if texto == "Próxima: aviso sobre a confirmação.":
        return seguinte["tela"] == "aviso"
    pergunta = re.fullmatch(r"Próxima: pergunta (\d+) de (\d+) de (\w+)\.", texto or "")
    if pergunta:
        item = seguinte.get("item") or {}
        return (
            seguinte["tela"] == "item"
            and (
                str(item.get("numero_na_etapa")),
                str(item.get("total_na_etapa")),
                item.get("nome_etapa"),
            )
            == pergunta.groups()
        )
    return False


def _percorrer(p: Participante, erros=frozenset()) -> list[dict]:
    """Percorre a trilha inteira, do estado à conclusão. Em toda tela com Continuar
    disponível, confere que `proxima_tela` anuncia a tela que vem de fato depois; com
    Continuar indisponível, no mapa e na conclusão, `proxima_tela` é nulo."""
    telas = []
    tela = p.tela()
    while tela["tela"] != "conclusao":
        telas.append(tela)
        if tela["tela"] == "estado" and tela["registrado"] is None:
            assert tela["proxima_tela"] is None
            tela = p.estado("calmo")
            continue
        if tela["tela"] == "item" and not (tela["retorno"] or {}).get("final"):
            assert tela["proxima_tela"] is None
            codigo = tela["item"]["codigo"]
            tela = p.responder(codigo, certa=codigo not in erros or tela["retorno"] is not None)
            continue
        if tela["tela"] == "trilha":
            assert tela["proxima_tela"] is None
            tela = p.avancar("trilha")
            continue
        seguinte = p.marcador() if tela["tela"] == "marcador" else p.avancar(tela["tela"])
        assert _anuncia(tela["proxima_tela"], seguinte), (
            tela["tela"],
            tela["proxima_tela"],
            seguinte["tela"],
        )
        tela = seguinte
    assert tela["proxima_tela"] is None
    return telas


@pytest.mark.parametrize("ritmo", ["direto", "com_mapa"])
def test_proxima_tela_anuncia_a_tela_seguinte_em_toda_a_trilha(p, cliente_a, participante, ritmo):
    _definir_ritmo(cliente_a, participante["id"], ritmo)
    telas = _percorrer(p, erros={"C3"})
    tipos = [t["tela"] for t in telas]
    # Com três acertos seguidos em Emoções, a mudança de etapa ganha um aviso.
    assert "aviso" in tipos
    assert any(t.get("proxima_tela") == "Próxima: aviso sobre a confirmação." for t in telas)
    # Direto: mapa só nas 5 viradas. Com mapa: mais um entre cada par de perguntas (7 + 5).
    assert tipos.count("trilha") == (5 if ritmo == "direto" else 17)
    if ritmo == "com_mapa":
        # Com aviso, a ordem é aviso, mapa e pergunta.
        i = tipos.index("aviso")
        assert tipos[i + 1 : i + 3] == ["trilha", "item"]


def test_ritmo_nao_muda_contagem_etapa_nem_registro(cliente_a, conteudo):
    resultados = {}
    for ritmo in ("direto", "com_mapa"):
        participante = cliente_a.post("/api/participantes", json={}).json()
        _definir_ritmo(cliente_a, participante["id"], ritmo)
        sessao = cliente_a.post(f"/api/participantes/{participante['id']}/sessoes").json()
        _percorrer(Participante(cliente_a, sessao["id"], conteudo), erros={"E2", "C3"})
        base = f"/api/participantes/{participante['id']}"
        progresso = cliente_a.get(f"{base}/progresso").json()
        tentativas = cliente_a.get(f"{base}/tentativas?limite=50").json()
        resultados[ritmo] = (
            [(e["etapa"], e["contagem"]) for e in progresso["esvanecimento"]],
            progresso["por_atividade"],
            [
                (t["codigo_item"], t["acertou"], t["primeira_resposta"], t["etapa_retorno"])
                for t in tentativas
            ],
        )
    assert resultados["direto"] == resultados["com_mapa"]


def test_resumo_lista_todos_os_tipos_sem_contagem(p):
    # E1 e E2 errados na primeira: alegria não teve acerto na 1ª e aparece mesmo assim.
    telas = _percorrer(p, erros={"E1", "E2"})
    resumos = {t["etapa_trilha"]: t for t in telas if t["tela"] == "resumo"}
    assert resumos["A"]["introducao"] == "Nesta etapa, você viu estas emoções:"
    assert resumos["B"]["introducao"] == "Nesta etapa, você praticou:"
    tipos, _ = ler_conteudo()
    justificativas = {t["codigo"]: (t["rotulo"], t["justificativa"]) for t in tipos}
    assert [linha["tipo"] for linha in resumos["A"]["linhas"]] == [
        "alegria",
        "tristeza",
        "raiva",
        "medo",
    ]
    assert [linha["tipo"] for linha in resumos["B"]["linhas"]] == [
        "cumprimentar",
        "agradecer",
        "pedir",
    ]
    for linha in resumos["A"]["linhas"] + resumos["B"]["linhas"]:
        assert set(linha) == {"tipo", "rotulo", "justificativa"}  # nenhuma contagem
        assert (linha["rotulo"], linha["justificativa"]) == justificativas[linha["tipo"]]
