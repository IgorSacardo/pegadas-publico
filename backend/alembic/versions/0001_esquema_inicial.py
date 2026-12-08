"""Esquema inicial (fase 1).

Revision ID: 0001
Revises: —
Create Date: 2026-10-25

Regras que o próprio banco garante, sem depender do código da API:
- participante.codigo: formato XXX-XXX gerado pelo sistema, não cabe nome nem texto livre;
- uq_sessao_aberta_por_participante: no máximo uma sessão aberta por participante;
- fk composta tentativa(sessao_id, participante_id): a tentativa é do mesmo participante
  da sessão;
- ck_atividade_habilidade_da_classe: habilidade compatível com a classe;
- uq_atividade_codigo_versao: cada versão de atividade é única e imutável.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

AGORA = sa.text("statement_timestamp()")


def _enum(nome: str, *valores: str) -> sa.Enum:
    """Texto com CHECK, sem ENUM do PostgreSQL: fica mais fácil de mudar depois."""
    return sa.Enum(*valores, name=nome, native_enum=False, create_constraint=True, length=20)


def upgrade() -> None:
    # ----- Catálogo de atividades (cada linha é uma versão imutável) -----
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

    # ----- Profissional (único usuário com login) -----
    op.create_table(
        "profissional",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("nome", sa.String(length=120), nullable=False),
        sa.Column("email", sa.String(length=254), nullable=False),
        sa.Column("senha_hash", sa.String(length=255), nullable=False),
        sa.Column("ativo", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("criado_em", sa.DateTime(timezone=True), server_default=AGORA, nullable=False),
        sa.CheckConstraint("email = lower(email)", name=op.f("ck_profissional_email_minusculo")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_profissional")),
        sa.UniqueConstraint("email", name=op.f("uq_profissional_email")),
    )

    # ----- Participante: SEM dado pessoal identificável -----
    op.create_table(
        "participante",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("profissional_id", sa.Uuid(), nullable=False),
        sa.Column("codigo", sa.String(length=7), nullable=False),
        sa.Column("ativo", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("criado_em", sa.DateTime(timezone=True), server_default=AGORA, nullable=False),
        sa.CheckConstraint(
            "codigo ~ '^[2-9A-HJKMNP-Z]{3}-[2-9A-HJKMNP-Z]{3}$'",
            name=op.f("ck_participante_codigo_formato"),
        ),
        sa.ForeignKeyConstraint(
            ["profissional_id"],
            ["profissional.id"],
            name=op.f("fk_participante_profissional_id_profissional"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_participante")),
        sa.UniqueConstraint("codigo", name=op.f("uq_participante_codigo")),
    )
    op.create_index(op.f("ix_participante_profissional_id"), "participante", ["profissional_id"])

    # ----- Login do profissional: só o hash do token -----
    op.create_table(
        "token_acesso",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("profissional_id", sa.Uuid(), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("criado_em", sa.DateTime(timezone=True), server_default=AGORA, nullable=False),
        sa.Column("expira_em", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["profissional_id"],
            ["profissional.id"],
            name=op.f("fk_token_acesso_profissional_id_profissional"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_token_acesso")),
        sa.UniqueConstraint("token_hash", name=op.f("uq_token_acesso_token_hash")),
    )
    op.create_index(op.f("ix_token_acesso_profissional_id"), "token_acesso", ["profissional_id"])

    # ----- Preferências sensoriais de cada participante -----
    # Os padrões vão para o lado mais calmo: pouco estímulo, sem som, avanço manual.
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

    # ----- Sessão de atendimento (com o ponto onde parou) -----
    op.create_table(
        "sessao",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("participante_id", sa.Uuid(), nullable=False),
        sa.Column(
            "status",
            _enum("status", "em_andamento", "pausada", "encerrada"),
            server_default="em_andamento",
            nullable=False,
        ),
        sa.Column("iniciada_em", sa.DateTime(timezone=True), server_default=AGORA, nullable=False),
        sa.Column(
            "atualizada_em", sa.DateTime(timezone=True), server_default=AGORA, nullable=False
        ),
        sa.Column("encerrada_em", sa.DateTime(timezone=True), nullable=True),
        sa.Column("atividade_atual_id", sa.Uuid(), nullable=True),
        sa.Column("ponto_parada", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.CheckConstraint(
            "(status = 'encerrada') = (encerrada_em IS NOT NULL)",
            name=op.f("ck_sessao_encerramento_coerente"),
        ),
        sa.ForeignKeyConstraint(
            ["atividade_atual_id"],
            ["atividade.id"],
            name=op.f("fk_sessao_atividade_atual_id_atividade"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["participante_id"],
            ["participante.id"],
            name=op.f("fk_sessao_participante_id_participante"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_sessao")),
        # Usado pela FK composta da tentativa.
        sa.UniqueConstraint("id", "participante_id", name=op.f("uq_sessao_id_participante_id")),
    )
    op.create_index(
        "ix_sessao_participante_iniciada_em", "sessao", ["participante_id", "iniciada_em"]
    )
    # Índice único PARCIAL: só vale para sessões não encerradas.
    op.create_index(
        "uq_sessao_aberta_por_participante",
        "sessao",
        ["participante_id"],
        unique=True,
        postgresql_where=sa.text("status <> 'encerrada'"),
    )

    # ----- Tentativa: resposta corrigida pelo servidor -----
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


def downgrade() -> None:
    op.drop_index("ix_tentativa_participante_criado_em", table_name="tentativa")
    op.drop_index("ix_tentativa_participante_atividade", table_name="tentativa")
    op.drop_table("tentativa")
    op.drop_index("uq_sessao_aberta_por_participante", table_name="sessao")
    op.drop_index("ix_sessao_participante_iniciada_em", table_name="sessao")
    op.drop_table("sessao")
    op.drop_table("preferencias_sensoriais")
    op.drop_index(op.f("ix_token_acesso_profissional_id"), table_name="token_acesso")
    op.drop_table("token_acesso")
    op.drop_index(op.f("ix_participante_profissional_id"), table_name="participante")
    op.drop_table("participante")
    op.drop_table("profissional")
    op.drop_table("atividade")
