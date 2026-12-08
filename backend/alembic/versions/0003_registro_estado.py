"""Registro de como o participante está no começo da sessão.

Revision ID: 0003
Revises: 0002
Create Date: 2026-10-31

O que muda:
- nova tabela `registro_estado`: uma linha por sessão, com a resposta do participante a
  "Como você está se sentindo agora?", a observação do profissional (as mesmas seis
  opções) e a data e hora do registro;
- sessões NOVAS começam na tela do estado (antes, na escolha do marcador).

DADOS: nada é apagado. Sessões já abertas continuam na tela em que estão; as antigas
ficam sem registro de estado.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

SENTIMENTOS = ("alegre", "triste", "com_raiva", "com_medo", "calmo", "nao_sei")
PONTO_ESTADO = sa.text("""'{"tela": "estado"}'::jsonb""")
PONTO_MARCADOR = sa.text("""'{"tela": "marcador"}'::jsonb""")


def _enum(nome: str) -> sa.Enum:
    """Texto com CHECK, sem ENUM do PostgreSQL: fica mais fácil de mudar depois."""
    return sa.Enum(*SENTIMENTOS, name=nome, native_enum=False, create_constraint=True, length=20)


def upgrade() -> None:
    op.create_table(
        "registro_estado",
        sa.Column("sessao_id", sa.Uuid(), nullable=False),
        sa.Column("resposta_participante", _enum("resposta_participante"), nullable=True),
        sa.Column("observacao_profissional", _enum("observacao_profissional"), nullable=True),
        sa.Column("registrado_em", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "resposta_participante IS NULL OR registrado_em IS NOT NULL",
            name=op.f("ck_registro_estado_resposta_com_data"),
        ),
        sa.ForeignKeyConstraint(
            ["sessao_id"],
            ["sessao.id"],
            name=op.f("fk_registro_estado_sessao_id_sessao"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("sessao_id", name=op.f("pk_registro_estado")),
    )
    op.alter_column("sessao", "ponto_parada", server_default=PONTO_ESTADO)


def downgrade() -> None:
    # Sessões paradas na tela do estado voltam para a escolha do marcador.
    op.execute(
        """UPDATE sessao SET ponto_parada = '{"tela": "marcador"}'::jsonb"""
        """ WHERE ponto_parada->>'tela' = 'estado'"""
    )
    op.alter_column("sessao", "ponto_parada", server_default=PONTO_MARCADOR)
    op.drop_table("registro_estado")
