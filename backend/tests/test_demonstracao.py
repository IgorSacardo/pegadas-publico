"""Dados de demonstração: os perfis A, B e C da especificação."""

import pytest
from sqlalchemy import select

from app.administracao import ErroAdministracao, semear_demonstracao
from app.modelos import Participante


def _por_codigo(cliente) -> dict[str, dict]:
    return {p["codigo"]: p for p in cliente.get("/api/participantes").json()}


def test_cria_os_tres_perfis_com_as_configuracoes_da_especificacao(bd, cliente_a, profissional):
    assert semear_demonstracao(bd, profissional.email) == [
        ("DEM-AAA", "criado"),
        ("DEM-BBB", "criado"),
        ("DEM-CCC", "criado"),
    ]
    bd.commit()
    participantes = _por_codigo(cliente_a)
    assert sorted(participantes) == ["DEM-AAA", "DEM-BBB", "DEM-CCC"]

    def ler(codigo, recurso):
        return cliente_a.get(f"/api/participantes/{participantes[codigo]['id']}/{recurso}").json()

    a, b, c = (ler(codigo, "preferencias") for codigo in ("DEM-AAA", "DEM-BBB", "DEM-CCC"))
    assert (a["intensidade"], a["animacoes"], a["som_ativo"]) == ("media", "reduzidas", True)
    assert (b["intensidade"], b["animacoes"], b["som_ativo"]) == ("baixa", "desligadas", False)
    assert (c["limite_consolidacao"], c["limite_manutencao"], c["som_ativo"]) == (5, 8, False)
    assert (a["ritmo"], b["ritmo"], c["ritmo"]) == ("direto", "direto", "com_mapa")
    assert not (a["leitura_voz"] or b["leitura_voz"] or c["leitura_voz"])

    etapas = {
        codigo: [(e["etapa"], e["contagem"]) for e in ler(codigo, "progresso")["esvanecimento"]]
        for codigo in participantes
    }
    assert etapas == {
        "DEM-AAA": [("aprendizagem", 0), ("aprendizagem", 0)],
        "DEM-BBB": [("consolidacao", 3), ("manutencao", 5)],
        "DEM-CCC": [("aprendizagem", 0), ("aprendizagem", 0)],
    }


def test_rodar_de_novo_nao_duplica_e_redefinir_recria(bd, profissional):
    semear_demonstracao(bd, profissional.email)
    primeiro = bd.scalar(select(Participante.id).where(Participante.codigo == "DEM-AAA"))
    assert {s for _, s in semear_demonstracao(bd, profissional.email)} == {"já existia"}
    assert {s for _, s in semear_demonstracao(bd, profissional.email, redefinir=True)} == {
        "recriado"
    }
    novo = bd.scalar(select(Participante.id).where(Participante.codigo == "DEM-AAA"))
    assert novo != primeiro


def test_exige_profissional_existente_e_nao_toma_codigo_de_outro(
    bd, profissional, outro_profissional
):
    with pytest.raises(ErroAdministracao, match="Não existe profissional"):
        semear_demonstracao(bd, "ninguem@example.com")
    semear_demonstracao(bd, profissional.email)
    with pytest.raises(ErroAdministracao, match="outro profissional"):
        semear_demonstracao(bd, outro_profissional.email)
