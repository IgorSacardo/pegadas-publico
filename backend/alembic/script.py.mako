"""${message}

Revision ID: ${up_revision}
Revises: ${down_revision | comma,n}
Create Date: ${create_date}

REVISE antes de aplicar: o --autogenerate não detecta tudo (ex.: mudança em CHECK).
Depois rode `pytest`: test_migracoes_correspondem_aos_modelos confere modelo × migração.
"""

from collections.abc import Sequence

import sqlalchemy as sa  # noqa: F401  (sem uso em migração vazia)
from alembic import op  # noqa: F401
${imports if imports else ""}

revision: str = ${repr(up_revision)}
down_revision: str | Sequence[str] | None = ${repr(down_revision)}
branch_labels: str | Sequence[str] | None = ${repr(branch_labels)}
depends_on: str | Sequence[str] | None = ${repr(depends_on)}


def upgrade() -> None:
    ${upgrades if upgrades else "pass"}


def downgrade() -> None:
    ${downgrades if downgrades else "pass"}
