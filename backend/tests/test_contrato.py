"""Coerência entre modelos, migrações e o contrato usado pelo frontend."""

import json

from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.runtime.migration import MigrationContext

from app.main import app
from app.modelos import Base
from tests.conftest import RAIZ, config_alembic


def test_migracoes_correspondem_aos_modelos(motor):
    with motor.connect() as conexao:
        contexto = MigrationContext.configure(conexao, opts={"compare_type": True})
        diferencas = compare_metadata(contexto, Base.metadata)
    assert diferencas == [], "Modelo mudou sem migração: rode `alembic revision --autogenerate`."


def test_migracao_desfaz_e_refaz(motor):
    command.downgrade(config_alembic(), "base")
    command.upgrade(config_alembic(), "head")


def test_contrato_openapi_esta_atualizado():
    salvo = json.loads((RAIZ / "openapi.json").read_text("utf-8"))
    atual = json.loads(json.dumps(app.openapi()))
    assert atual == salvo, (
        "A API mudou e o contrato não foi atualizado. Rode, no backend:"
        " `python -m app.cli exportar-openapi openapi.json` e, no frontend: `npm run gerar:tipos`."
    )
