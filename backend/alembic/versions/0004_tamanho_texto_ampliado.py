"""Tamanho do texto em dois níveis: padrão e ampliado (+20%).

Revision ID: 0004
Revises: 0003
Create Date: 2026-11-02

O sistema de design define dois tamanhos: padrão e ampliado (+20% em toda a escala, sem
mudar o leiaute de lugar). "grande" e "muito_grande" viram "ampliado".
O downgrade volta "ampliado" para "grande" (o "muito_grande" original não é recuperado).
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

RESTRICAO = "ck_preferencias_tamanho_texto"


def upgrade() -> None:
    op.drop_constraint(op.f(RESTRICAO), "preferencias", type_="check")
    op.execute(
        "UPDATE preferencias SET tamanho_texto = 'ampliado'"
        " WHERE tamanho_texto IN ('grande', 'muito_grande')"
    )
    op.create_check_constraint(
        op.f(RESTRICAO), "preferencias", "tamanho_texto IN ('padrao', 'ampliado')"
    )


def downgrade() -> None:
    op.drop_constraint(op.f(RESTRICAO), "preferencias", type_="check")
    op.execute("UPDATE preferencias SET tamanho_texto = 'grande' WHERE tamanho_texto = 'ampliado'")
    op.create_check_constraint(
        op.f(RESTRICAO), "preferencias", "tamanho_texto IN ('padrao', 'grande', 'muito_grande')"
    )
