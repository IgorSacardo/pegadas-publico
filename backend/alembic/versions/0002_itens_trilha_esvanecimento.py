"""Alinhamento com a especificação: itens, trilha, esvanecimento e novas preferências.

Revision ID: 0002
Revises: 0001
Create Date: 2026-10-29

O que muda:
- `atividade` (versões de atividade genéricas) dá lugar a `item` (E1 a E8, C1 a C6) e a
  `tipo` (alegria, ..., pedir, com a justificativa funcional usada no resumo);
- `tentativa` passa a registrar a alternativa (1 a 3), se acertou, se foi a primeira
  resposta ao item na sessão e a etapa de retorno em vigor. O resultado "parcial" deixa
  de existir;
- `estado_esvanecimento`: etapa de retorno e contagem por participante e atividade;
- `preferencias_sensoriais` vira `preferencias`, com os valores da especificação, o
  marcador e os limites do esvanecimento. Saem o avanço automático (temporizador, que a
  especificação proíbe) e os campos de "recompensa";
- `sessao` passa a apontar para o item atual e guarda a tela do participante.

DADOS: as tentativas e as atividades da fase 1 eram exemplos provisórios ("[EXEMPLO]") e
são descartadas. As sessões voltam para a tela de escolha do marcador. As preferências
sensoriais de cada participante são convertidas para os novos valores.
O downgrade recria o esquema da fase 1, mas não recupera tentativas nem itens.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

AGORA = sa.text("statement_timestamp()")
ATIVIDADES = ("emocoes", "civilidade")
TIPOS = ("alegria", "tristeza", "raiva", "medo", "cumprimentar", "agradecer", "pedir")
ETAPAS = ("aprendizagem", "consolidacao", "manutencao")


def _enum(nome: str, *valores: str) -> sa.Enum:
    """Texto com CHECK, sem ENUM do PostgreSQL: fica mais fácil de mudar depois."""
    return sa.Enum(*valores, name=nome, native_enum=False, create_constraint=True, length=20)


def upgrade() -> None:
    # ----- Tipos de item, com a justificativa funcional do resumo -----
    op.create_table(
        "tipo",
        sa.Column("codigo", _enum("codigo", *TIPOS), nullable=False),
        sa.Column("atividade", _enum("atividade", *ATIVIDADES), nullable=False),
        sa.Column("rotulo", sa.String(length=40), nullable=False),
        sa.Column("justificativa", sa.String(length=300), nullable=False),
        sa.CheckConstraint(
            "(atividade = 'emocoes' AND codigo IN ('alegria', 'tristeza', 'raiva', 'medo'))"
            " OR (atividade = 'civilidade' AND codigo IN ('cumprimentar', 'agradecer', 'pedir'))",
            name=op.f("ck_tipo_tipo_da_atividade"),
        ),
        sa.PrimaryKeyConstraint("codigo", name=op.f("pk_tipo")),
        sa.UniqueConstraint("codigo", "atividade", name=op.f("uq_tipo_codigo_atividade")),
    )

    # ----- Itens da trilha (cada linha é uma versão imutável) -----
    op.create_table(
        "item",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("codigo", sa.String(length=3), nullable=False),
        sa.Column("versao", sa.Integer(), nullable=False),
        sa.Column("ativo", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("atividade", _enum("atividade", *ATIVIDADES), nullable=False),
        sa.Column("tipo", _enum("tipo", *TIPOS), nullable=False),
        sa.Column("ordem", sa.SmallInteger(), nullable=False),
        sa.Column("imagem", sa.String(length=40), nullable=False),
        sa.Column("enunciado", sa.String(length=200), nullable=False),
        sa.Column("alternativas", postgresql.ARRAY(sa.String(length=200)), nullable=False),
        sa.Column("indice_correto", sa.SmallInteger(), nullable=False),
        sa.Column("explicacao_acerto", sa.String(length=300), nullable=False),
        sa.Column("pista", sa.String(length=200), nullable=False),
        sa.Column("explicacao_erro", sa.String(length=300), nullable=False),
        sa.Column("criado_em", sa.DateTime(timezone=True), server_default=AGORA, nullable=False),
        sa.CheckConstraint(
            "(atividade = 'emocoes' AND codigo ~ '^E[1-9][0-9]?$')"
            " OR (atividade = 'civilidade' AND codigo ~ '^C[1-9][0-9]?$')",
            name=op.f("ck_item_codigo_da_atividade"),
        ),
        sa.CheckConstraint(
            "imagem ~ '^/estimulos/[A-Z][0-9]+[.]png$'", name=op.f("ck_item_imagem_formato")
        ),
        sa.CheckConstraint("cardinality(alternativas) = 3", name=op.f("ck_item_tres_alternativas")),
        sa.CheckConstraint(
            "indice_correto BETWEEN 1 AND 3", name=op.f("ck_item_indice_correto_faixa")
        ),
        sa.CheckConstraint("ordem >= 1", name=op.f("ck_item_ordem_positiva")),
        sa.CheckConstraint("versao >= 1", name=op.f("ck_item_versao_positiva")),
        sa.ForeignKeyConstraint(
            ["tipo", "atividade"],
            ["tipo.codigo", "tipo.atividade"],
            name=op.f("fk_item_tipo_atividade_tipo"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_item")),
        sa.UniqueConstraint("codigo", "versao", name=op.f("uq_item_codigo_versao")),
    )
    # Índices únicos PARCIAIS: uma versão ativa por código, um item ativo por posição.
    op.create_index(
        "uq_item_codigo_ativo", "item", ["codigo"], unique=True, postgresql_where=sa.text("ativo")
    )
    op.create_index(
        "uq_item_posicao_ativa",
        "item",
        ["atividade", "ordem"],
        unique=True,
        postgresql_where=sa.text("ativo"),
    )

    # ----- Esvanecimento do retorno: estado por participante e atividade -----
    op.create_table(
        "estado_esvanecimento",
        sa.Column("participante_id", sa.Uuid(), nullable=False),
        sa.Column("atividade", _enum("atividade", *ATIVIDADES), nullable=False),
        sa.Column("etapa", _enum("etapa", *ETAPAS), server_default="aprendizagem", nullable=False),
        sa.Column("contagem", sa.SmallInteger(), server_default=sa.text("0"), nullable=False),
        sa.Column(
            "atualizado_em", sa.DateTime(timezone=True), server_default=AGORA, nullable=False
        ),
        sa.CheckConstraint("contagem >= 0", name=op.f("ck_estado_esvanecimento_contagem_positiva")),
        sa.ForeignKeyConstraint(
            ["participante_id"],
            ["participante.id"],
            name=op.f("fk_estado_esvanecimento_participante_id_participante"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint(
            "participante_id", "atividade", name=op.f("pk_estado_esvanecimento")
        ),
    )

    # ----- Preferências do participante -----
    op.create_table(
        "preferencias",
        sa.Column("participante_id", sa.Uuid(), nullable=False),
        sa.Column(
            "intensidade",
            _enum("intensidade", "baixa", "media"),
            server_default="baixa",
            nullable=False,
        ),
        sa.Column(
            "animacoes",
            _enum("animacoes", "desligadas", "reduzidas"),
            server_default="desligadas",
            nullable=False,
        ),
        sa.Column("alto_contraste", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column(
            "tamanho_texto",
            _enum("tamanho_texto", "padrao", "grande", "muito_grande"),
            server_default="padrao",
            nullable=False,
        ),
        sa.Column("som_ativo", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("volume", sa.SmallInteger(), server_default=sa.text("40"), nullable=False),
        sa.Column(
            "marcador",
            _enum("marcador", "pegada", "folha", "pedrinha"),
            server_default="pegada",
            nullable=False,
        ),
        sa.Column(
            "limite_consolidacao", sa.SmallInteger(), server_default=sa.text("3"), nullable=False
        ),
        sa.Column(
            "limite_manutencao", sa.SmallInteger(), server_default=sa.text("5"), nullable=False
        ),
        sa.Column(
            "atualizado_em", sa.DateTime(timezone=True), server_default=AGORA, nullable=False
        ),
        sa.CheckConstraint(
            "limite_consolidacao >= 1 AND limite_consolidacao < limite_manutencao"
            " AND limite_manutencao <= 30",
            name=op.f("ck_preferencias_limites_coerentes"),
        ),
        sa.CheckConstraint("volume BETWEEN 0 AND 100", name=op.f("ck_preferencias_volume_faixa")),
        sa.ForeignKeyConstraint(
            ["participante_id"],
            ["participante.id"],
            name=op.f("fk_preferencias_participante_id_participante"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("participante_id", name=op.f("pk_preferencias")),
    )
    # Conversão: "alta" vira "media"; movimento "nenhum" vira animações desligadas,
    # qualquer outro vira reduzidas; contraste alto vira o recurso de alto contraste.
    op.execute(
        """
        INSERT INTO preferencias
            (participante_id, intensidade, animacoes, alto_contraste, tamanho_texto,
             som_ativo, volume)
        SELECT participante_id,
               CASE intensidade_visual WHEN 'alta' THEN 'media' ELSE intensidade_visual END,
               CASE movimento WHEN 'nenhum' THEN 'desligadas' ELSE 'reduzidas' END,
               contraste = 'alto',
               tamanho_texto,
               som_ativo,
               volume
        FROM preferencias_sensoriais
        """
    )
    op.drop_table("preferencias_sensoriais")

    # ----- Tentativas: as da fase 1 eram de atividades de exemplo e são descartadas -----
    op.drop_index("ix_tentativa_participante_atividade", table_name="tentativa")
    op.drop_index("ix_tentativa_participante_criado_em", table_name="tentativa")
    op.drop_table("tentativa")

    # ----- Sessão: aponta para o item atual e guarda a tela do participante -----
    op.drop_constraint("fk_sessao_atividade_atual_id_atividade", "sessao", type_="foreignkey")
    op.drop_column("sessao", "atividade_atual_id")
    op.add_column("sessao", sa.Column("item_atual_id", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        op.f("fk_sessao_item_atual_id_item"),
        "sessao",
        "item",
        ["item_atual_id"],
        ["id"],
        ondelete="RESTRICT",
    )
    op.add_column(
        "sessao",
        sa.Column("concluida", sa.Boolean(), server_default=sa.text("false"), nullable=False),
    )
    op.create_check_constraint(
        op.f("ck_sessao_conclusao_encerra"), "sessao", "NOT concluida OR status = 'encerrada'"
    )
    op.execute("""UPDATE sessao SET ponto_parada = '{"tela": "marcador"}'::jsonb""")
    op.alter_column(
        "sessao",
        "ponto_parada",
        nullable=False,
        server_default=sa.text("""'{"tela": "marcador"}'::jsonb"""),
    )

    op.create_table(
        "tentativa",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("sessao_id", sa.Uuid(), nullable=False),
        sa.Column("participante_id", sa.Uuid(), nullable=False),
        sa.Column("item_id", sa.Uuid(), nullable=False),
        sa.Column("resposta", sa.SmallInteger(), nullable=False),
        sa.Column("acertou", sa.Boolean(), nullable=False),
        sa.Column("primeira_resposta", sa.Boolean(), nullable=False),
        sa.Column("etapa_retorno", _enum("etapa_retorno", *ETAPAS), nullable=False),
        sa.Column("criado_em", sa.DateTime(timezone=True), server_default=AGORA, nullable=False),
        sa.CheckConstraint("resposta BETWEEN 1 AND 3", name=op.f("ck_tentativa_resposta_faixa")),
        sa.ForeignKeyConstraint(
            ["item_id"],
            ["item.id"],
            name=op.f("fk_tentativa_item_id_item"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["sessao_id", "participante_id"],
            ["sessao.id", "sessao.participante_id"],
            name=op.f("fk_tentativa_sessao_id_participante_id_sessao"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_tentativa")),
    )
    op.create_index(
        "ix_tentativa_participante_criado_em", "tentativa", ["participante_id", "criado_em"]
    )
    op.create_index("ix_tentativa_sessao_criado_em", "tentativa", ["sessao_id", "criado_em"])

    op.drop_table("atividade")


def downgrade() -> None:
    # ----- Recria o catálogo de atividades da fase 1 (vazio) -----
    op.create_table(
        "atividade",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("codigo", sa.String(length=60), nullable=False),
        sa.Column("versao", sa.Integer(), nullable=False),
        sa.Column(
            "classe_habilidade", _enum("classe_habilidade", "emocao", "civilidade"), nullable=False
        ),
        sa.Column(
            "habilidade",
            _enum(
                "habilidade", "identificar_emocao", "cumprimentar", "agradecer", "formular_pedido"
            ),
            nullable=False,
        ),
        sa.Column("formato", _enum("formato", "escolha_unica"), nullable=False),
        sa.Column("titulo", sa.String(length=120), nullable=False),
        sa.Column("conteudo", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("resposta_esperada", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("retornos", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("ativa", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("criado_em", sa.DateTime(timezone=True), server_default=AGORA, nullable=False),
        sa.CheckConstraint(
            "(classe_habilidade = 'emocao' AND habilidade = 'identificar_emocao')"
            " OR (classe_habilidade = 'civilidade'"
            " AND habilidade IN ('cumprimentar', 'agradecer', 'formular_pedido'))",
            name=op.f("ck_atividade_habilidade_da_classe"),
        ),
        sa.CheckConstraint("versao >= 1", name=op.f("ck_atividade_versao_positiva")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_atividade")),
        sa.UniqueConstraint("codigo", "versao", name=op.f("uq_atividade_codigo_versao")),
    )

    # ----- Tentativas no formato da fase 1 (vazias) -----
    op.drop_index("ix_tentativa_sessao_criado_em", table_name="tentativa")
    op.drop_index("ix_tentativa_participante_criado_em", table_name="tentativa")
    op.drop_table("tentativa")
    op.create_table(
        "tentativa",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("sessao_id", sa.Uuid(), nullable=False),
        sa.Column("participante_id", sa.Uuid(), nullable=False),
        sa.Column("atividade_id", sa.Uuid(), nullable=False),
        sa.Column("resposta_dada", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "resultado", _enum("resultado", "correta", "parcial", "incorreta"), nullable=False
        ),
        sa.Column("criado_em", sa.DateTime(timezone=True), server_default=AGORA, nullable=False),
        sa.ForeignKeyConstraint(
            ["atividade_id"],
            ["atividade.id"],
            name=op.f("fk_tentativa_atividade_id_atividade"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["sessao_id", "participante_id"],
            ["sessao.id", "sessao.participante_id"],
            name=op.f("fk_tentativa_sessao_id_participante_id_sessao"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_tentativa")),
    )
    op.create_index(
        "ix_tentativa_participante_atividade", "tentativa", ["participante_id", "atividade_id"]
    )
    op.create_index(
        "ix_tentativa_participante_criado_em", "tentativa", ["participante_id", "criado_em"]
    )

    # ----- Sessão no formato da fase 1 -----
    op.alter_column("sessao", "ponto_parada", nullable=True, server_default=None)
    op.drop_constraint(op.f("ck_sessao_conclusao_encerra"), "sessao", type_="check")
    op.drop_column("sessao", "concluida")
    op.drop_constraint(op.f("fk_sessao_item_atual_id_item"), "sessao", type_="foreignkey")
    op.drop_column("sessao", "item_atual_id")
    op.add_column("sessao", sa.Column("atividade_atual_id", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        op.f("fk_sessao_atividade_atual_id_atividade"),
        "sessao",
        "atividade",
        ["atividade_atual_id"],
        ["id"],
        ondelete="RESTRICT",
    )
    op.execute("UPDATE sessao SET ponto_parada = NULL")

    # ----- Preferências sensoriais da fase 1 (conversão inversa) -----
    op.create_table(
        "preferencias_sensoriais",
        sa.Column("participante_id", sa.Uuid(), nullable=False),
        sa.Column(
            "intensidade_visual",
            _enum("intensidade_visual", "baixa", "media", "alta"),
            server_default="baixa",
            nullable=False,
        ),
        sa.Column(
            "contraste",
            _enum("contraste", "padrao", "alto"),
            server_default="padrao",
            nullable=False,
        ),
        sa.Column(
            "movimento",
            _enum("movimento", "nenhum", "reduzido", "padrao"),
            server_default="reduzido",
            nullable=False,
        ),
        sa.Column(
            "tamanho_texto",
            _enum("tamanho_texto", "padrao", "grande", "muito_grande"),
            server_default="padrao",
            nullable=False,
        ),
        sa.Column("som_ativo", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("volume", sa.SmallInteger(), server_default=sa.text("40"), nullable=False),
        sa.Column(
            "avanco",
            _enum("avanco", "manual", "automatico"),
            server_default="manual",
            nullable=False,
        ),
        sa.Column(
            "pausa_avanco_segundos", sa.SmallInteger(), server_default=sa.text("5"), nullable=False
        ),
        sa.Column(
            "recompensa_visual",
            _enum("recompensa_visual", "barra", "trilha", "nenhuma"),
            server_default="barra",
            nullable=False,
        ),
        sa.Column(
            "recompensa_sonora", sa.Boolean(), server_default=sa.text("false"), nullable=False
        ),
        sa.Column(
            "atualizado_em", sa.DateTime(timezone=True), server_default=AGORA, nullable=False
        ),
        sa.CheckConstraint(
            "pausa_avanco_segundos BETWEEN 2 AND 60",
            name=op.f("ck_preferencias_sensoriais_pausa_faixa"),
        ),
        sa.CheckConstraint(
            "volume BETWEEN 0 AND 100", name=op.f("ck_preferencias_sensoriais_volume_faixa")
        ),
        sa.ForeignKeyConstraint(
            ["participante_id"],
            ["participante.id"],
            name=op.f("fk_preferencias_sensoriais_participante_id_participante"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("participante_id", name=op.f("pk_preferencias_sensoriais")),
    )
    op.execute(
        """
        INSERT INTO preferencias_sensoriais
            (participante_id, intensidade_visual, contraste, movimento, tamanho_texto,
             som_ativo, volume)
        SELECT participante_id,
               intensidade,
               CASE WHEN alto_contraste THEN 'alto' ELSE 'padrao' END,
               CASE animacoes WHEN 'desligadas' THEN 'nenhum' ELSE 'reduzido' END,
               tamanho_texto,
               som_ativo,
               volume
        FROM preferencias
        """
    )
    op.drop_table("preferencias")

    op.drop_table("estado_esvanecimento")
    op.drop_index("uq_item_posicao_ativa", table_name="item", postgresql_where=sa.text("ativo"))
    op.drop_index("uq_item_codigo_ativo", table_name="item", postgresql_where=sa.text("ativo"))
    op.drop_table("item")
    op.drop_table("tipo")
