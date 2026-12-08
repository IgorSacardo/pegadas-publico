"""Preferências do participante: estímulos, ritmo, marcador, limites e leitura em voz alta."""

import pytest
from sqlalchemy.exc import IntegrityError

from app.modelos import Preferencias

PADROES = {
    "intensidade": "baixa",
    "animacoes": "desligadas",
    "alto_contraste": False,
    "tamanho_texto": "padrao",
    "som_ativo": False,
    "volume": 40,
    "ritmo": "direto",
    "leitura_voz": False,
    "marcador": "pegada",
    "limite_consolidacao": 3,
    "limite_manutencao": 5,
}


def url(participante: dict) -> str:
    return f"/api/participantes/{participante['id']}/preferencias"


def test_padroes_sao_conservadores(cliente_a, participante):
    # Pouco estímulo, nenhuma animação, nenhum som; limites 3 e 5 da especificação.
    assert cliente_a.get(url(participante)).json() == PADROES


def test_gravar_e_ler(cliente_a, participante):
    novas = PADROES | {
        "intensidade": "media",
        "animacoes": "reduzidas",
        "alto_contraste": True,
        "tamanho_texto": "ampliado",
        "som_ativo": True,
        "volume": 20,
        "ritmo": "com_mapa",
        "leitura_voz": True,
        "marcador": "folha",
        "limite_consolidacao": 5,
        "limite_manutencao": 8,
    }
    assert cliente_a.put(url(participante), json=novas).json() == novas
    assert cliente_a.get(url(participante)).json() == novas


@pytest.mark.parametrize(
    "alteracao",
    [
        {"volume": 101},
        {"volume": -1},
        {"intensidade": "alta"},  # a especificação só tem baixa e média
        {"animacoes": "padrao"},  # a especificação só tem desligadas e reduzidas
        {"marcador": "estrela"},
        {"tamanho_texto": "grande"},  # só padrão e ampliado (+20%)
        {"limite_consolidacao": 0},
        {"limite_consolidacao": 5, "limite_manutencao": 5},
        {"limite_manutencao": 31},
        # Nada que dependa de tempo existe, nem como opção.
        {"avanco": "automatico"},
        {"ritmo": "automatico"},  # o ritmo não tem tempo: só direto ou com mapa
        {"leitura_voz": "talvez"},
        {"limite_tempo_resposta": 30},
        # Recompensa fixa não existe.
        {"recompensa_sonora": True},
    ],
)
def test_valores_invalidos_sao_recusados(cliente_a, participante, alteracao):
    assert cliente_a.put(url(participante), json=PADROES | alteracao).status_code == 422


def test_put_exige_todos_os_campos(cliente_a, participante):
    incompleto = {k: v for k, v in PADROES.items() if k != "marcador"}
    assert cliente_a.put(url(participante), json=incompleto).status_code == 422


def test_banco_recusa_limites_incoerentes(bd, cliente_a, participante):
    preferencias = bd.get(Preferencias, participante["id"])
    with pytest.raises(IntegrityError), bd.begin_nested():
        preferencias.limite_manutencao = 2
        bd.flush()
