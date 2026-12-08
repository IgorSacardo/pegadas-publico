"""Tarefas de administração, usadas pelo CLI e pelos testes.

Não tem cadastro aberto de profissional, de propósito: numa plataforma com dados de
crianças e adolescentes, conta nova só quem administra o sistema cria.
"""

from collections import defaultdict
from typing import Literal

from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from app.dominio import ORDEM_ATIVIDADES, Atividade, EtapaRetorno
from app.esquemas import DefinicaoItem, DefinicaoTipo
from app.esvanecimento import Estado, gravar_estado
from app.modelos import Item, Participante, Preferencias, Profissional, TipoItem, TokenAcesso
from app.seguranca import TAMANHO_MINIMO_SENHA, gerar_hash_senha

# Campos que definem o conteúdo de um item (o que o participante vê e o retorno).
CAMPOS_ITEM = (
    "atividade",
    "tipo",
    "ordem",
    "imagem",
    "enunciado",
    "alternativas",
    "indice_correto",
    "explicacao_acerto",
    "pista",
    "explicacao_erro",
)


class ErroAdministracao(ValueError):
    pass


class ErroConteudo(ValueError):
    """Arquivo de conteúdo inválido (erro de quem escreveu o JSON)."""


def criar_profissional(bd: Session, nome: str, email: str, senha: str) -> Profissional:
    email = email.strip().lower()
    if len(senha) < TAMANHO_MINIMO_SENHA:
        raise ErroAdministracao(f"A senha precisa de pelo menos {TAMANHO_MINIMO_SENHA} caracteres.")
    if bd.scalar(select(Profissional).where(Profissional.email == email)):
        raise ErroAdministracao(f"Já existe profissional com o e-mail {email}.")
    profissional = Profissional(nome=nome.strip(), email=email, senha_hash=gerar_hash_senha(senha))
    bd.add(profissional)
    bd.flush()
    return profissional


def redefinir_senha(bd: Session, email: str, senha: str) -> Profissional:
    """Troca a senha e derruba todos os logins abertos do profissional.
    É o "Esqueci a senha": a plataforma não manda e-mail (não usa nenhum serviço de fora
    além do banco), então quem administra roda o comando."""
    email = email.strip().lower()
    if len(senha) < TAMANHO_MINIMO_SENHA:
        raise ErroAdministracao(f"A senha precisa de pelo menos {TAMANHO_MINIMO_SENHA} caracteres.")
    profissional = bd.scalar(select(Profissional).where(Profissional.email == email))
    if profissional is None:
        raise ErroAdministracao(f"Não existe profissional com o e-mail {email}.")
    profissional.senha_hash = gerar_hash_senha(senha)
    bd.execute(delete(TokenAcesso).where(TokenAcesso.profissional_id == profissional.id))
    bd.flush()
    return profissional


def carregar_tipo(
    bd: Session, definicao: DefinicaoTipo
) -> Literal["criado", "atualizado", "inalterado"]:
    """O tipo guarda o rótulo e a justificativa do resumo. Dá para atualizar direto, porque
    o resumo é calculado na hora e nenhuma tentativa aponta para o texto do tipo."""
    existente = bd.get(TipoItem, definicao.codigo)
    if existente is None:
        bd.add(TipoItem(**definicao.model_dump()))
        bd.flush()
        return "criado"
    novos = definicao.model_dump()
    if all(getattr(existente, campo) == valor for campo, valor in novos.items()):
        return "inalterado"
    if existente.atividade != definicao.atividade:
        raise ErroConteudo(f"O tipo '{definicao.codigo}' não pode mudar de atividade.")
    existente.rotulo = definicao.rotulo
    existente.justificativa = definicao.justificativa
    bd.flush()
    return "atualizado"


def carregar_item(bd: Session, definicao: DefinicaoItem) -> Literal["criado", "inalterado"]:
    """Grava uma versão de item. Versão publicada não muda mais.

    - (codigo, versao) novo: grava, e as versões anteriores ficam inativas.
    - (codigo, versao) já existe com o mesmo conteúdo: nada muda.
    - (codigo, versao) já existe com conteúdo diferente: dá erro, crie a versao + 1.
      Editar direto faria tentativas antigas apontarem para um texto que o participante
      nunca viu, e o dado perderia o valor.
    """
    existente = bd.scalar(
        select(Item).where(Item.codigo == definicao.codigo, Item.versao == definicao.versao)
    )
    novos = definicao.model_dump(mode="json")
    if existente is not None:
        atuais = {campo: getattr(existente, campo) for campo in CAMPOS_ITEM}
        if atuais == {campo: novos[campo] for campo in CAMPOS_ITEM}:
            return "inalterado"
        raise ErroConteudo(
            f"O conteúdo de {definicao.codigo} v{definicao.versao} mudou, mas versões publicadas"
            f" são imutáveis. Salve como versão {definicao.versao + 1}."
        )

    versao_maior_existe = bd.scalar(
        select(Item.id).where(Item.codigo == definicao.codigo, Item.versao > definicao.versao)
    )
    bd.execute(
        update(Item)
        .where(Item.codigo == definicao.codigo, Item.versao < definicao.versao)
        .values(ativo=False)
    )
    bd.flush()
    bd.add(Item(**definicao.model_dump(), ativo=versao_maior_existe is None))
    bd.flush()
    return "criado"


def conferir_trilha(bd: Session) -> None:
    """A trilha não pode ter buraco: em cada atividade, os itens ativos ocupam as posições
    1, 2, ..., n. É isso que garante a ordem fixa das etapas."""
    posicoes: dict[str, list[int]] = defaultdict(list)
    for item in bd.scalars(select(Item).where(Item.ativo.is_(True))):
        posicoes[item.atividade].append(item.ordem)
    for atividade in ORDEM_ATIVIDADES:
        ordens = sorted(posicoes.get(atividade, []))
        if not ordens:
            raise ErroConteudo(f"A atividade '{atividade}' não tem nenhum item ativo.")
        if ordens != list(range(1, len(ordens) + 1)):
            raise ErroConteudo(
                f"As posições dos itens de '{atividade}' precisam ser 1 a {len(ordens)},"
                f" sem buraco. Encontradas: {ordens}."
            )


# ----- Dados de demonstração (seed) -----
# Três participantes de mentira, com configurações diferentes, para mostrar a plataforma
# em perfis distintos. Os códigos são fixos e fáceis de ler (DEM-AAA = Perfil A).

PERFIS_DEMONSTRACAO: dict[str, dict] = {
    "DEM-AAA": {
        "descricao": "Perfil A: intensidade média, animações reduzidas, som ligado",
        "preferencias": {"intensidade": "media", "animacoes": "reduzidas", "som_ativo": True},
        "etapas": {},
    },
    "DEM-BBB": {
        "descricao": "Perfil B: intensidade baixa, sem animações, sem som,"
        " Consolidação em emoções e Manutenção em civilidade",
        "preferencias": {"intensidade": "baixa", "animacoes": "desligadas", "som_ativo": False},
        "etapas": {"emocoes": "consolidacao", "civilidade": "manutencao"},
    },
    "DEM-CCC": {
        "descricao": "Perfil C: intensidade baixa, sem animações, sem som, limites 5 e 8,"
        " mapa entre as perguntas",
        "preferencias": {
            "intensidade": "baixa",
            "animacoes": "desligadas",
            "som_ativo": False,
            "ritmo": "com_mapa",
            "limite_consolidacao": 5,
            "limite_manutencao": 8,
        },
        "etapas": {},
    },
}


def semear_demonstracao(
    bd: Session, email_profissional: str, redefinir: bool = False
) -> list[tuple[str, str]]:
    """Cria os participantes DEM-AAA, DEM-BBB e DEM-CCC para o profissional informado.

    Quem já existe fica como está, a não ser que `redefinir` seja True: aí o participante
    de demonstração é apagado (com sessões e respostas) e criado de novo.
    A contagem inicial de cada etapa é o valor de entrada dela (0, limite da consolidação
    ou limite da manutenção), o mesmo de quando um erro faz o participante voltar.
    """
    profissional = bd.scalar(
        select(Profissional).where(Profissional.email == email_profissional.strip().lower())
    )
    if profissional is None:
        raise ErroAdministracao(
            f"Não existe profissional com o e-mail {email_profissional}."
            " Crie antes com o comando criar-profissional."
        )

    resultado = []
    for codigo, perfil in PERFIS_DEMONSTRACAO.items():
        existente = bd.scalar(select(Participante).where(Participante.codigo == codigo))
        if existente is not None and existente.profissional_id != profissional.id:
            raise ErroAdministracao(f"O código {codigo} já pertence a outro profissional.")
        if existente is not None and not redefinir:
            resultado.append((codigo, "já existia"))
            continue
        if existente is not None:
            bd.delete(existente)
            bd.flush()

        preferencias = Preferencias(**perfil["preferencias"])
        participante = Participante(
            profissional_id=profissional.id, codigo=codigo, preferencias=preferencias
        )
        bd.add(participante)
        bd.flush()
        entrada = {
            EtapaRetorno.APRENDIZAGEM: 0,
            EtapaRetorno.CONSOLIDACAO: preferencias.limite_consolidacao,
            EtapaRetorno.MANUTENCAO: preferencias.limite_manutencao,
        }
        for atividade, etapa in perfil["etapas"].items():
            etapa = EtapaRetorno(etapa)
            gravar_estado(bd, participante.id, Atividade(atividade), Estado(etapa, entrada[etapa]))
        resultado.append((codigo, "recriado" if existente is not None else "criado"))
    return resultado
