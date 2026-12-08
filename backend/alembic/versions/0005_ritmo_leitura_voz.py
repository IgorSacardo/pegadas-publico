"""Ritmo da apresentação e leitura em voz alta.

Revision ID: 0005
Revises: 0004
Create Date: 2026-11-05

O que muda em `preferencias`:
- `ritmo`: "direto" (padrão; entre perguntas da mesma etapa, Continuar leva à seguinte) ou
  "com_mapa" (o mapa da trilha depois de cada pergunta). Nenhum dos dois tem tempo;
- `leitura_voz`: leitura em voz alta por toque, desligada por padrão.

DADOS: todos os participantes existentes ficam com "direto" e leitura desligada, que é o
comportamento de antes.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0005"
down_revision: str | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "preferencias",
        sa.Column("ritmo", sa.String(length=20), server_default="direto", nullable=False),
    )
    op.create_check_constraint(
        op.f("ck_preferencias_ritmo"), "preferencias", "ritmo IN ('direto', 'com_mapa')"
    )
    op.add_column(
        "preferencias",
        sa.Column("leitura_voz", sa.Boolean(), server_default=sa.text("false"), nullable=False),
    )


def downgrade() -> None:
    op.drop_column("preferencias", "leitura_voz")
    op.drop_constraint(op.f("ck_preferencias_ritmo"), "preferencias", type_="check")
    op.drop_column("preferencias", "ritmo")
