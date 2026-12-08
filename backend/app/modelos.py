"""Tabelas do banco (SQLAlchemy 2).

Algumas regras quem garante é o próprio banco, não o código da API:
- o participante não tem dado pessoal: só um código gerado, num formato em que não cabe
  nome nem texto livre;
- cada participante é de um profissional só;
- cada participante tem no máximo uma sessão aberta;
- a tentativa é sempre do mesmo participante da sessão;
- o tipo do item combina com a atividade do item;
- todo item tem 3 alternativas e a certa é a 1, a 2 ou a 3;
- conteúdo publicado não muda: mudou o texto, vira uma versão nova, e as tentativas
  antigas continuam apontando para o que a pessoa viu de verdade;
- os limites do esvanecimento fazem sentido (consolidação antes da manutenção).

Os enums ficam gravados como texto com CHECK, não como ENUM do PostgreSQL. Assim fica
fácil mudar numa migração.
"""

import enum
import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    MetaData,
    SmallInteger,
    String,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from app.dominio import (
    LIMITE_CONSOLIDACAO_PADRAO,
    LIMITE_MANUTENCAO_PADRAO,
    LIMITE_MAXIMO,
    TIPOS_POR_ATIVIDADE,
    Animacoes,
    Atividade,
    EtapaRetorno,
    Intensidade,
    Marcador,
    Ritmo,
    Sentimento,
    StatusSessao,
    TamanhoTexto,
    Tipo,
)

# Nomes fixos para as constraints, para as migrações do Alembic não mudarem à toa.
CONVENCAO_NOMES = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_N_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

# Letras e números do código do participante. Sem 0, O, 1, I e L, que confundem na leitura.
ALFABETO_CODIGO = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"
REGEX_CODIGO = "^[2-9A-HJKMNP-Z]{3}-[2-9A-HJKMNP-Z]{3}$"


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=CONVENCAO_NOMES)


def coluna_enum(tipo: type[enum.StrEnum], nome: str) -> Enum:
    """Grava o valor do enum ("emocoes"), não o nome ("EMOCOES")."""
    return Enum(
        tipo,
        name=nome,
        native_enum=False,
        create_constraint=True,
        length=20,
        values_callable=lambda t: [m.value for m in t],
        validate_strings=True,
    )


# statement_timestamp() e não now(): o now() fica parado no início da transação, aí
# vários registros da mesma transação teriam o mesmo horário e a ordem se perderia.
AGORA = func.statement_timestamp


def coluna_criado_em() -> Mapped[datetime]:
    return mapped_column(DateTime(timezone=True), server_default=AGORA())


class Profissional(Base):
    """Psicólogo, terapeuta ocupacional ou fonoaudiólogo. É o único que faz login."""

    __tablename__ = "profissional"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    nome: Mapped[str] = mapped_column(String(120))
    # Sempre em minúsculas. A API converte e o banco confere.
    email: Mapped[str] = mapped_column(String(254), unique=True)
    senha_hash: Mapped[str] = mapped_column(String(255))
    ativo: Mapped[bool] = mapped_column(default=True, server_default=text("true"))
    criado_em: Mapped[datetime] = coluna_criado_em()

    __table_args__ = (CheckConstraint("email = lower(email)", name="email_minusculo"),)


class TokenAcesso(Base):
    """Login ativo de um profissional.

    No banco fica só o hash SHA-256 do token. O token mesmo só existe no cookie do
    navegador, então quem vazar o banco não consegue entrar como ninguém.
    Apagar a linha derruba o login na hora, coisa que um JWT não faz.
    """

    __tablename__ = "token_acesso"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    profissional_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("profissional.id", ondelete="CASCADE"), index=True
    )
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    criado_em: Mapped[datetime] = coluna_criado_em()
    expira_em: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    profissional: Mapped[Profissional] = relationship()


class Participante(Base):
    """Pessoa atendida. Não guarda nada que identifique alguém: nada de nome, data de
    nascimento, foto ou texto livre (é pelo texto livre que nome e diagnóstico escapam).

    Só o profissional sabe qual código é de quem, e isso fica fora da plataforma. Então é
    pseudonimização, não anonimização: para a LGPD isso continua sendo dado pessoal.
    """

    __tablename__ = "participante"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    profissional_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("profissional.id", ondelete="RESTRICT"), index=True
    )
    # Gerado pelo sistema, tipo "K7M-4QZ". Não cabe nome nem texto livre.
    codigo: Mapped[str] = mapped_column(String(7), unique=True)
    # Arquivar sem perder o histórico. Apagar de vez (consentimento retirado) é DELETE.
    ativo: Mapped[bool] = mapped_column(default=True, server_default=text("true"))
    criado_em: Mapped[datetime] = coluna_criado_em()

    preferencias: Mapped["Preferencias"] = relationship(
        back_populates="participante",
        cascade="all, delete-orphan",
        passive_deletes=True,
        uselist=False,
    )

    __table_args__ = (CheckConstraint(f"codigo ~ '{REGEX_CODIGO}'", name="codigo_formato"),)


class Preferencias(Base):
    """Configuração de cada participante: estímulos, marcador e limites do esvanecimento.

    O frontend transforma os campos de estímulo em tokens de design (cor, contraste,
    animação, tamanho do texto, volume) que todos os componentes usam.
    """

    __tablename__ = "preferencias"

    participante_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("participante.id", ondelete="CASCADE"), primary_key=True
    )

    # Intensidade dos estímulos
    intensidade: Mapped[Intensidade] = mapped_column(
        coluna_enum(Intensidade, "intensidade"),
        default=Intensidade.BAIXA,
        server_default=Intensidade.BAIXA.value,
    )
    animacoes: Mapped[Animacoes] = mapped_column(
        coluna_enum(Animacoes, "animacoes"),
        default=Animacoes.DESLIGADAS,
        server_default=Animacoes.DESLIGADAS.value,
    )
    # Acessibilidade extra, que já vem desligada.
    alto_contraste: Mapped[bool] = mapped_column(default=False, server_default=text("false"))
    tamanho_texto: Mapped[TamanhoTexto] = mapped_column(
        coluna_enum(TamanhoTexto, "tamanho_texto"),
        default=TamanhoTexto.PADRAO,
        server_default=TamanhoTexto.PADRAO.value,
    )
    som_ativo: Mapped[bool] = mapped_column(default=False, server_default=text("false"))
    volume: Mapped[int] = mapped_column(SmallInteger, default=40, server_default=text("40"))

    # Ritmo da apresentação (nada aqui depende de tempo)
    ritmo: Mapped[Ritmo] = mapped_column(
        coluna_enum(Ritmo, "ritmo"), default=Ritmo.DIRETO, server_default=Ritmo.DIRETO.value
    )
    # Leitura em voz alta: só lê quando tocam no botão, e não depende do som ligado
    leitura_voz: Mapped[bool] = mapped_column(default=False, server_default=text("false"))

    # Último marcador que o participante escolheu
    marcador: Mapped[Marcador] = mapped_column(
        coluna_enum(Marcador, "marcador"),
        default=Marcador.PEGADA,
        server_default=Marcador.PEGADA.value,
    )

    # Quantos acertos para entrar em cada etapa de retorno
    limite_consolidacao: Mapped[int] = mapped_column(
        SmallInteger,
        default=LIMITE_CONSOLIDACAO_PADRAO,
        server_default=text(str(LIMITE_CONSOLIDACAO_PADRAO)),
    )
    limite_manutencao: Mapped[int] = mapped_column(
        SmallInteger,
        default=LIMITE_MANUTENCAO_PADRAO,
        server_default=text(str(LIMITE_MANUTENCAO_PADRAO)),
    )

    atualizado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=AGORA(), onupdate=AGORA()
    )

    participante: Mapped[Participante] = relationship(back_populates="preferencias")

    __table_args__ = (
        CheckConstraint("volume BETWEEN 0 AND 100", name="volume_faixa"),
        CheckConstraint(
            f"limite_consolidacao >= 1 AND limite_consolidacao < limite_manutencao"
            f" AND limite_manutencao <= {LIMITE_MAXIMO}",
            name="limites_coerentes",
        ),
    )


# Ex.: (atividade = 'emocoes' AND codigo IN ('alegria', ...)) OR (atividade = 'civilidade' ...)
_CHECK_TIPO_DA_ATIVIDADE = " OR ".join(
    f"(atividade = '{atividade.value}' AND codigo IN ({', '.join(repr(t.value) for t in tipos)}))"
    for atividade, tipos in TIPOS_POR_ATIVIDADE.items()
)


class TipoItem(Base):
    """Tipo de item (alegria, cumprimentar...) com a justificativa que aparece no resumo
    de cada etapa. Vem de conteudo/tipos.json."""

    __tablename__ = "tipo"

    codigo: Mapped[Tipo] = mapped_column(coluna_enum(Tipo, "codigo"), primary_key=True)
    atividade: Mapped[Atividade] = mapped_column(coluna_enum(Atividade, "atividade"))
    # Nome que aparece na tela, tipo "Alegria" ou "Cumprimentar".
    rotulo: Mapped[str] = mapped_column(String(40))
    justificativa: Mapped[str] = mapped_column(String(300))

    __table_args__ = (
        # Usado pela chave estrangeira do item, que garante tipo e atividade combinando.
        UniqueConstraint("codigo", "atividade"),
        CheckConstraint(_CHECK_TIPO_DA_ATIVIDADE, name="tipo_da_atividade"),
    )


class Item(Base):
    """Uma versão de um item da trilha (cena de emoção ou de civilidade).

    O navegador recebe a imagem, a pergunta e as alternativas. A resposta certa e os textos
    de retorno só saem do servidor depois que a pessoa responde: quem corrige é o servidor.
    """

    __tablename__ = "item"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    # Igual em todas as versões: E1 a E8 e C1 a C6.
    codigo: Mapped[str] = mapped_column(String(3))
    versao: Mapped[int] = mapped_column(default=1)
    # Versão antiga fica inativa, mas continua no banco porque tentativas apontam para ela.
    ativo: Mapped[bool] = mapped_column(default=True, server_default=text("true"))
    atividade: Mapped[Atividade] = mapped_column(coluna_enum(Atividade, "atividade"))
    tipo: Mapped[Tipo] = mapped_column(coluna_enum(Tipo, "tipo"))
    # Posição na etapa: 1 a 8 na A e 1 a 6 na B.
    ordem: Mapped[int] = mapped_column(SmallInteger)
    # Caminho da imagem no frontend, tipo /estimulos/E1.png
    imagem: Mapped[str] = mapped_column(String(40))
    enunciado: Mapped[str] = mapped_column(String(200))
    alternativas: Mapped[list[str]] = mapped_column(ARRAY(String(200)))
    # Posição da alternativa certa: 1, 2 ou 3.
    indice_correto: Mapped[int] = mapped_column(SmallInteger)
    explicacao_acerto: Mapped[str] = mapped_column(String(300))
    pista: Mapped[str] = mapped_column(String(200))
    explicacao_erro: Mapped[str] = mapped_column(String(300))
    criado_em: Mapped[datetime] = coluna_criado_em()

    tipo_item: Mapped[TipoItem] = relationship(viewonly=True)

    __table_args__ = (
        UniqueConstraint("codigo", "versao"),
        ForeignKeyConstraint(
            ["tipo", "atividade"], ["tipo.codigo", "tipo.atividade"], ondelete="RESTRICT"
        ),
        # Só uma versão ativa por código e só um item ativo por posição da trilha.
        Index("uq_item_codigo_ativo", "codigo", unique=True, postgresql_where=text("ativo")),
        Index(
            "uq_item_posicao_ativa",
            "atividade",
            "ordem",
            unique=True,
            postgresql_where=text("ativo"),
        ),
        CheckConstraint("versao >= 1", name="versao_positiva"),
        CheckConstraint(
            "(atividade = 'emocoes' AND codigo ~ '^E[1-9][0-9]?$')"
            " OR (atividade = 'civilidade' AND codigo ~ '^C[1-9][0-9]?$')",
            name="codigo_da_atividade",
        ),
        CheckConstraint("ordem >= 1", name="ordem_positiva"),
        CheckConstraint("imagem ~ '^/estimulos/[A-Z][0-9]+[.]png$'", name="imagem_formato"),
        CheckConstraint("cardinality(alternativas) = 3", name="tres_alternativas"),
        CheckConstraint("indice_correto BETWEEN 1 AND 3", name="indice_correto_faixa"),
    )


class EstadoEsvanecimento(Base):
    """Etapa de retorno e contagem de acertos de um participante numa atividade.

    Vale entre sessões. A `contagem` decide a próxima troca de etapa: soma os acertos de
    primeira e, num erro, volta para o valor de entrada da etapa de destino (a regra está em
    app/esvanecimento.py). Então não é só um contador de acertos seguidos.
    """

    __tablename__ = "estado_esvanecimento"

    participante_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("participante.id", ondelete="CASCADE"), primary_key=True
    )
    atividade: Mapped[Atividade] = mapped_column(
        coluna_enum(Atividade, "atividade"), primary_key=True
    )
    etapa: Mapped[EtapaRetorno] = mapped_column(
        coluna_enum(EtapaRetorno, "etapa"),
        default=EtapaRetorno.APRENDIZAGEM,
        server_default=EtapaRetorno.APRENDIZAGEM.value,
    )
    contagem: Mapped[int] = mapped_column(SmallInteger, default=0, server_default=text("0"))
    atualizado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=AGORA(), onupdate=AGORA()
    )

    __table_args__ = (CheckConstraint("contagem >= 0", name="contagem_positiva"),)


# Toda sessão começa no "como você está" e depois vai para a escolha do marcador.
PONTO_INICIAL = {"tela": "estado"}
PONTO_INICIAL_SQL = """'{"tela": "estado"}'::jsonb"""


class Sessao(Base):
    """Sessão de atendimento. O profissional abre para um participante, que não faz login.

    Uma sessão percorre a trilha uma vez: "como você está", escolha do marcador, os 14 itens
    com os resumos das etapas A e B e a conclusão, que fecha a sessão. `ponto_parada` guarda
    a tela onde o participante está (só o servidor escreve ali), para voltar exatamente nela.
    """

    __tablename__ = "sessao"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    participante_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("participante.id", ondelete="CASCADE")
    )
    status: Mapped[StatusSessao] = mapped_column(
        coluna_enum(StatusSessao, "status"),
        default=StatusSessao.EM_ANDAMENTO,
        server_default=StatusSessao.EM_ANDAMENTO.value,
    )
    # True quando a trilha chegou ao fim e a própria conclusão fechou a sessão.
    concluida: Mapped[bool] = mapped_column(default=False, server_default=text("false"))
    iniciada_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=AGORA())
    # Última coisa que aconteceu na sessão: tentativa, troca de tela ou de status.
    atualizada_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=AGORA(), onupdate=AGORA()
    )
    encerrada_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Onde a sessão parou: item atual e tela do participante.
    item_atual_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("item.id", ondelete="RESTRICT")
    )
    ponto_parada: Mapped[dict[str, Any]] = mapped_column(
        JSONB, default=lambda: dict(PONTO_INICIAL), server_default=text(PONTO_INICIAL_SQL)
    )

    participante: Mapped[Participante] = relationship()
    item_atual: Mapped[Item | None] = relationship()
    registro_estado: Mapped["RegistroEstado | None"] = relationship(
        back_populates="sessao", uselist=False, passive_deletes=True
    )

    @property
    def item_atual_codigo(self) -> str | None:
        """Código do item atual (tipo "E5"), para o painel mostrar onde a sessão parou."""
        return self.item_atual.codigo if self.item_atual is not None else None

    __table_args__ = (
        # Usado pela chave estrangeira da tentativa, que garante o mesmo participante.
        UniqueConstraint("id", "participante_id"),
        # No máximo uma sessão aberta por participante, garantido aqui no banco.
        Index(
            "uq_sessao_aberta_por_participante",
            "participante_id",
            unique=True,
            postgresql_where=text("status <> 'encerrada'"),
        ),
        Index("ix_sessao_participante_iniciada_em", "participante_id", "iniciada_em"),
        CheckConstraint(
            "(status = 'encerrada') = (encerrada_em IS NOT NULL)", name="encerramento_coerente"
        ),
        CheckConstraint("NOT concluida OR status = 'encerrada'", name="conclusao_encerra"),
    )


class RegistroEstado(Base):
    """O "Como você está se sentindo agora?" do começo da sessão.

    Uma linha por sessão, com a resposta do participante e a observação do profissional
    (as mesmas seis opções). Não tem certo nem errado e não muda nada sozinha: nem a
    configuração, nem a trilha, nem o esvanecimento.

    Como ler as colunas:
    - `registrado_em` e `resposta_participante` preenchidos: respondeu;
    - `registrado_em` preenchido e `resposta_participante` vazia: a tela foi pulada;
    - `registrado_em` vazio: o participante não passou pela tela (a linha só existe por
      causa da observação do profissional).
    """

    __tablename__ = "registro_estado"

    sessao_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("sessao.id", ondelete="CASCADE"), primary_key=True
    )
    resposta_participante: Mapped[Sentimento | None] = mapped_column(
        coluna_enum(Sentimento, "resposta_participante")
    )
    observacao_profissional: Mapped[Sentimento | None] = mapped_column(
        coluna_enum(Sentimento, "observacao_profissional")
    )
    # Quando o participante respondeu ou quando a tela foi pulada.
    registrado_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    sessao: Mapped[Sessao] = relationship(back_populates="registro_estado")

    __table_args__ = (
        CheckConstraint(
            "resposta_participante IS NULL OR registrado_em IS NOT NULL",
            name="resposta_com_data",
        ),
    )


class Tentativa(Base):
    """Uma resposta do participante a um item, já corrigida pelo servidor."""

    __tablename__ = "tentativa"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    sessao_id: Mapped[uuid.UUID] = mapped_column()
    participante_id: Mapped[uuid.UUID] = mapped_column()
    item_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("item.id", ondelete="RESTRICT"))
    # Alternativa escolhida: 1, 2 ou 3.
    resposta: Mapped[int] = mapped_column(SmallInteger)
    acertou: Mapped[bool] = mapped_column()
    # True só na primeira resposta ao item nesta sessão. Novas tentativas depois de um erro
    # não mexem no esvanecimento nem entram no resumo.
    primeira_resposta: Mapped[bool] = mapped_column()
    # Etapa de retorno que valia quando o participante respondeu.
    etapa_retorno: Mapped[EtapaRetorno] = mapped_column(coluna_enum(EtapaRetorno, "etapa_retorno"))
    criado_em: Mapped[datetime] = coluna_criado_em()

    item: Mapped[Item] = relationship()

    __table_args__ = (
        ForeignKeyConstraint(
            ["sessao_id", "participante_id"],
            ["sessao.id", "sessao.participante_id"],
            ondelete="CASCADE",
        ),
        CheckConstraint("resposta BETWEEN 1 AND 3", name="resposta_faixa"),
        Index("ix_tentativa_participante_criado_em", "participante_id", "criado_em"),
        Index("ix_tentativa_sessao_criado_em", "sessao_id", "criado_em"),
    )
