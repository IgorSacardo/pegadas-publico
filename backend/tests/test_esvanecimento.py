"""Regras do esvanecimento do retorno, do jeito que decidimos para o projeto."""

import pytest

from app.dominio import EtapaRetorno
from app.esvanecimento import ESTADO_INICIAL, Estado, anuncio_da_mudanca, aplicar_resposta

A, C, M = EtapaRetorno.APRENDIZAGEM, EtapaRetorno.CONSOLIDACAO, EtapaRetorno.MANUTENCAO


def responder(estado, *respostas, primeira=True, limites=(3, 5)):
    """Aplica uma sequência de respostas (True = acerto) e devolve o estado final."""
    for acertou in respostas:
        estado = aplicar_resposta(
            estado,
            acertou=acertou,
            primeira_resposta=primeira,
            limite_consolidacao=limites[0],
            limite_manutencao=limites[1],
        )
    return estado


def test_tres_acertos_levam_a_consolidacao_e_cinco_a_manutencao():
    assert responder(ESTADO_INICIAL, True, True) == Estado(A, 2)
    assert responder(ESTADO_INICIAL, True, True, True) == Estado(C, 3)
    assert responder(ESTADO_INICIAL, True, True, True, True) == Estado(C, 4)
    assert responder(ESTADO_INICIAL, *[True] * 5) == Estado(M, 5)
    assert responder(ESTADO_INICIAL, *[True] * 9) == Estado(M, 9)


@pytest.mark.parametrize(
    ("antes", "depois"),
    [
        # Erro volta UMA etapa; a contagem vira o valor de entrada da etapa de destino.
        (Estado(M, 7), Estado(C, 3)),
        (Estado(C, 4), Estado(A, 0)),
        # Erro na aprendizagem: continua na aprendizagem e a contagem zera.
        (Estado(A, 2), Estado(A, 0)),
    ],
)
def test_erro_volta_uma_etapa(antes, depois):
    assert responder(antes, False) == depois


def test_depois_de_cair_da_manutencao_dois_acertos_voltam_a_ela():
    # Consequência da regra: a contagem recomeça em 3, então faltam só 2 acertos.
    caiu = responder(Estado(M, 5), False)
    assert caiu == Estado(C, 3)
    assert responder(caiu, True) == Estado(C, 4)
    assert responder(caiu, True, True) == Estado(M, 5)


def test_dois_erros_seguidos_em_itens_diferentes_descem_duas_etapas():
    assert responder(Estado(M, 6), False, False) == Estado(A, 0)


@pytest.mark.parametrize("acertou", [True, False])
@pytest.mark.parametrize("estado", [Estado(A, 2), Estado(C, 4), Estado(M, 6)])
def test_nova_tentativa_no_mesmo_item_nao_muda_nada(estado, acertou):
    assert responder(estado, acertou, primeira=False) == estado


def test_limites_configurados_perfil_c():
    limites = (5, 8)
    assert responder(ESTADO_INICIAL, *[True] * 4, limites=limites) == Estado(A, 4)
    assert responder(ESTADO_INICIAL, *[True] * 5, limites=limites) == Estado(C, 5)
    assert responder(ESTADO_INICIAL, *[True] * 8, limites=limites) == Estado(M, 8)
    assert responder(Estado(M, 8), False, limites=limites) == Estado(C, 5)


def test_muda_no_maximo_uma_etapa_por_resposta():
    # Limites baixados pelo profissional no meio do caminho: sobe uma etapa por vez.
    assert responder(Estado(A, 9), True) == Estado(C, 10)
    assert responder(Estado(C, 10), True) == Estado(M, 11)


def test_cada_mudanca_tem_anuncio_literal_e_sem_mudanca_nao_ha_anuncio():
    assert anuncio_da_mudanca(Estado(A, 2), Estado(C, 3)) == (
        "A partir de agora, a confirmação vai ser mais curta."
    )
    assert "marcador só anda" in anuncio_da_mudanca(Estado(C, 4), Estado(M, 5))
    assert "uma pista" in anuncio_da_mudanca(Estado(M, 5), Estado(C, 3))
    assert "explicação completa" in anuncio_da_mudanca(Estado(C, 4), Estado(A, 0))
    assert anuncio_da_mudanca(Estado(A, 2), Estado(A, 0)) is None
    assert anuncio_da_mudanca(Estado(C, 3), Estado(C, 4)) is None
