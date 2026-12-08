"""Conteúdo: tipos e itens da trilha, validados e imutáveis depois de publicados."""

import pytest
from pydantic import ValidationError
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.administracao import (
    ErroAdministracao,
    ErroConteudo,
    carregar_item,
    carregar_tipo,
    conferir_trilha,
    criar_profissional,
)
from app.dominio import TIPOS_POR_ATIVIDADE, Atividade
from app.esquemas import DefinicaoItem, DefinicaoTipo
from app.modelos import Item, TipoItem
from tests.conftest import SENHA, ler_conteudo

TIPOS, ITENS = ler_conteudo()
E1 = next(i for i in ITENS if i["codigo"] == "E1")


def test_conteudo_real_tem_os_14_itens_da_especificacao(conteudo):
    assert sorted(conteudo, key=lambda c: (c[0] != "E", int(c[1:]))) == [
        *(f"E{n}" for n in range(1, 9)),
        *(f"C{n}" for n in range(1, 7)),
    ]
    for codigo, item in conteudo.items():
        assert item.imagem == f"/estimulos/{codigo}.png"
        assert len(item.alternativas) == 3
        assert item.tipo in TIPOS_POR_ATIVIDADE[item.atividade]


def test_textos_iguais_para_os_itens_do_mesmo_tipo(conteudo):
    # Os textos de retorno são por tipo: iguais para os dois itens do mesmo tipo.
    por_tipo: dict[str, set] = {}
    for item in conteudo.values():
        textos = (item.explicacao_acerto, item.pista, item.explicacao_erro)
        por_tipo.setdefault(item.tipo, set()).add(textos)
    assert all(len(textos) == 1 for textos in por_tipo.values())


def test_gabarito_da_especificacao(conteudo):
    corretas = {c: i.alternativas[i.indice_correto - 1] for c, i in conteudo.items()}
    assert corretas["E1"] == "Alegria" and corretas["E3"] == "Tristeza"
    assert corretas["E6"] == "Raiva" and corretas["E8"] == "Medo"
    assert corretas["C2"] == "Dizer “Oi!”" and corretas["C3"] == "Dizer “Obrigado!”"
    assert corretas["C6"] == "Dizer “Você pode pegar aquele livro para mim?”"


def test_tipos_tem_justificativa(bd, conteudo):
    tipos = {t.codigo: t for t in bd.scalars(select(TipoItem))}
    assert len(tipos) == 7
    assert tipos["pedir"].justificativa.startswith("Pedir avisa a pessoa")


def test_recarregar_o_mesmo_conteudo_nao_muda_nada(bd, conteudo):
    assert carregar_item(bd, DefinicaoItem.model_validate(E1)) == "inalterado"
    assert carregar_tipo(bd, DefinicaoTipo.model_validate(TIPOS[0])) == "inalterado"


def test_versao_publicada_e_imutavel(bd, conteudo):
    alterado = DefinicaoItem.model_validate(E1 | {"pista": "Outra pista."})
    with pytest.raises(ErroConteudo, match=f"versão {E1['versao'] + 1}"):
        carregar_item(bd, alterado)


def test_nova_versao_tira_a_anterior_da_trilha(bd, conteudo):
    seguinte = E1["versao"] + 1
    nova = DefinicaoItem.model_validate(E1 | {"versao": seguinte, "pista": "Repare na boca."})
    assert carregar_item(bd, nova) == "criado"
    ativos = list(bd.scalars(select(Item).where(Item.codigo == "E1", Item.ativo.is_(True))))
    assert [i.versao for i in ativos] == [seguinte]
    assert bd.scalar(select(func.count()).select_from(Item).where(Item.codigo == "E1")) == 2
    conferir_trilha(bd)


@pytest.mark.parametrize(
    "alteracao",
    [
        {"alternativas": ["Alegria", "Tristeza"]},
        {"alternativas": ["Alegria", "Alegria", "Medo"]},
        {"indice_correto": 4},
        {"codigo": "C1"},  # código de civilidade numa atividade de emoções
        {"tipo": "pedir"},  # tipo de civilidade numa atividade de emoções
        {"imagem": "/estimulos/E2.png"},
        {"imagem": "https://example.com/E1.png"},
        {"enunciado": ""},
        {"nome": "campo a mais"},
    ],
)
def test_definicoes_invalidas_sao_recusadas(alteracao):
    with pytest.raises(ValidationError):
        DefinicaoItem.model_validate(E1 | alteracao)


def test_tipo_precisa_ser_da_atividade():
    with pytest.raises(ValidationError):
        DefinicaoTipo.model_validate(TIPOS[0] | {"atividade": "civilidade"})


def test_trilha_com_buraco_e_recusada(bd, conteudo):
    item = bd.scalar(select(Item).where(Item.codigo == "C6"))
    item.ativo = False
    bd.flush()
    conferir_trilha(bd)  # C1 a C5 continua sem buraco
    bd.scalar(select(Item).where(Item.codigo == "C3")).ativo = False
    bd.flush()
    with pytest.raises(ErroConteudo, match="sem buraco"):
        conferir_trilha(bd)


def _item_bruto(**mudancas) -> Item:
    campos = DefinicaoItem.model_validate(E1).model_dump() | {"versao": 9, "ativo": False}
    return Item(**(campos | mudancas))


@pytest.mark.parametrize(
    "mudancas",
    [
        {"tipo": "pedir"},  # chave estrangeira composta: tipo de outra atividade
        {"alternativas": ["A", "B"]},
        {"indice_correto": 0},
        {"codigo": "C9"},
        {"imagem": "E1.png"},
    ],
)
def test_banco_tambem_recusa_item_invalido(bd, conteudo, mudancas):
    with pytest.raises(IntegrityError), bd.begin_nested():
        bd.add(_item_bruto(**mudancas))


def test_banco_impede_duas_versoes_ativas_do_mesmo_codigo(bd, conteudo):
    with pytest.raises(IntegrityError), bd.begin_nested():
        bd.add(_item_bruto(ativo=True))


def test_criar_profissional_valida_senha_e_email_repetido(bd):
    with pytest.raises(ErroAdministracao):
        criar_profissional(bd, "X", "novo@example.com", "curta")
    criar_profissional(bd, "X", "NOVO@Example.com", SENHA)
    with pytest.raises(ErroAdministracao):
        criar_profissional(bd, "Y", "novo@example.com", SENHA)


def test_atividades_na_ordem_da_trilha():
    assert [a.value for a in Atividade] == ["emocoes", "civilidade"]
