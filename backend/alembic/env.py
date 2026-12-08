"""Ambiente do Alembic: liga as migrações aos modelos e à URL do banco."""

from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, pool

from app.config import obter_configuracoes
from app.modelos import Base

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Os modelos são a referência para o --autogenerate.
target_metadata = Base.metadata


def _url_banco() -> str:
    # Os testes podem passar a URL direto. Se não passarem, ela vem do ambiente.
    return config.get_main_option("sqlalchemy.url") or obter_configuracoes().url_banco


def run_migrations_offline() -> None:
    """Gera o SQL sem conectar (alembic upgrade head --sql)."""
    context.configure(
        url=_url_banco(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    motor = create_engine(_url_banco(), poolclass=pool.NullPool)
    with motor.connect() as conexao:
        context.configure(connection=conexao, target_metadata=target_metadata, compare_type=True)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
